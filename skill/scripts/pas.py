"""r3d pas: setel parameter bentuk sampai garis luarnya pas dengan "garis" di foto acuan, sambil menjaga ukuran resmi -> param.json.

Bentuknya milik proyek, di bentuk.py (mm, sumbu seperti alat.md):
  PARAM = {"lebar": (70, 50, 90), "stasiun": ([10, 12, 9], 5, 20)}      nama: (awal, paling kecil, paling besar)
  def sdf(p, x, y, z): ...     jarak bertanda, negatif di dalam; atau
  def jala(p): ...             trimesh.Trimesh, untuk bentuk kotak atau hasil Sculta
Boleh juga: argumen terakhir pose (file "model" foto itu), syarat(p) = daftar selisih mm yang harus nol, dan
LEWATI = ["kaki"] (awalan bagian garis atau nama ukuran yang belum ada di bentuk ini).
Permukaan sdf dijaga halus sendiri: gelombang yang tidak diminta garis foto diratakan, lekuk tajam dibiarkan.
Foto ujian tidak pernah dibaca di sini."""
import importlib.util, inspect, json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R
import cek_foto as cf

G = {}  # isi tiap proses pekerja: modul bentuk, data foto, ukuran


def muat_bentuk(f):
    sys.path.insert(0, str(Path(f).resolve().parent)); s = importlib.util.spec_from_file_location("bentuk_proyek", f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def urai(v): return {k: (v[i] if bentuk == () else v[i:i + n].reshape(bentuk)) for k, i, n, bentuk in G["letak"]}


def panggil(f, p, *a, pose): return f(p, *a, pose) if G["pose"] else f(p, *a)


def siapkan(f, data, ukuran, letak, ruang):
    m = muat_bentuk(f); fn = getattr(m, "sdf", None) or m.jala
    G.update(m=m, sdf=hasattr(m, "sdf"), pose="pose" in inspect.signature(fn).parameters, data=data, ukuran=ukuran, letak=letak, ruang=ruang)  # ruang: titik tengah dan ukuran terbesar tiap model


# ---------- SDF ----------
def sisa_sdf(f, D):
    """Sinar lewat garis luar harus tepat menyinggung permukaan. Positif = model gemuk. D = semua foto satu model, dihitung sekali panggil karena sdf proyek mahal di awal."""
    pusat, L = G["ruang"][D[0]["pose"]]; A, O = [], []
    for d in D: c = d["kamera"]; r = R.from_rotvec(c[1:4]).inv(); a = np.c_[(d["uv"] - d["tengah"]) / np.exp(c[0]), np.ones(len(d["uv"]))]; A.append(r.apply(a / np.linalg.norm(a, axis=1)[:, None])); O.append(np.broadcast_to(-r.apply(c[4:7]), A[-1].shape))
    a, o = np.vstack(A), np.vstack(O); t = ((pusat - o) * a).sum(1); h = 2.2 * L / 80; i = np.arange(len(a)); t = t[:, None] + np.linspace(-1.1, 1.1, 81) * L
    for _ in range(3):  # makin rapat di sekitar titik terdekat
        X = o[:, None] + a[:, None] * t[..., None]; t0 = t[i, f(X[..., 0], X[..., 1], X[..., 2]).argmin(1)]; t = t0[:, None] + np.linspace(-h, h, 13); h /= 6
    X = o + a * t0[:, None]; e = L * 2e-4; q = np.vstack([np.zeros(3), np.eye(3) * e, -np.eye(3) * e]); F = f(*np.moveaxis(X + q[:, None], -1, 0)); g = (F[1:4] - F[4:]) / (2 * e)
    return np.split(-F[0] / np.clip(np.linalg.norm(g, axis=0), .35, 2), np.cumsum([len(x) for x in A])[:-1])  # SDF gabungan sering tidak bergradien 1


def kisi(f, ruang):
    s = np.linspace(-.9, .9, 40) * ruang[1]; X = np.stack(np.meshgrid(*(q + s for q in ruang[0]), indexing="ij"), -1); return X, f(X[..., 0], X[..., 1], X[..., 2])


def ujung(f, a, K):
    """Letak permukaan terluar SDF di satu sumbu, sisi minus dan plus: titik terluar dicari di kisi kasar, lalu kotak kecil di sekitarnya dirapatkan."""
    X, F = K; w = 1.4 * (X[1, 0, 0, 0] - X[0, 0, 0, 0]); lain = [i for i in range(3) if i != a]; maju = X[..., a]; C = np.arange(4)
    if not (F < 0).any(): return 0., 0.
    # calon tiap arah: titik kisi terluar di dalam benda, dan titik di dekat permukaan yang mungkin mewakili tonjolan lebih kecil dari kisi
    arah = np.array([-1, -1, 1, 1]); q = np.array([X[np.unravel_index(np.where(F < b, z * maju - c * F, -np.inf).argmax(), F.shape)] for z in (-1, 1) for b, c in ((0, 0), (w / 2, 1))]); t = np.full(4, -np.inf); hidup = np.ones(4, bool)
    for _ in range(4):  # keempat calon dihitung sekali panggil
        r = q[..., None] + np.linspace(-w, w, 11) * np.where(np.arange(3) == a, arah[:, None], 1)[..., None]; w /= 3
        x, y, z = (r[:, i].reshape([4] + [11 if i == n else 1 for n in range(3)]) for i in range(3)); V = np.moveaxis(f(*np.broadcast_arrays(x, y, z)), a + 1, 1); d = V < 0; hidup &= d.any((1, 2, 3))
        k = np.where(d.any(1), 10 - d[:, ::-1].argmax(1), -1); b = k.clip(0, 9); v0, v1 = (np.take_along_axis(V, (b + n)[:, None], 1)[:, 0] for n in (0, 1)); x = r[:, a] * arah[:, None]  # sel terluar yang masih di dalam, lalu titik nolnya
        T = np.where(k < 0, -np.inf, np.take_along_axis(x, b.reshape(4, -1), 1).reshape(b.shape) + (x[:, 1] - x[:, 0])[:, None, None] * np.clip(v0 / np.where(v0 == v1, -1, v0 - v1), 0, 1)).reshape(4, -1); m = T.argmax(1)
        t = np.where(hidup, T[C, m], t); q[hidup, a] = (arah * t)[hidup]
        for i, n in zip(lain, np.unravel_index(m, (11, 11))): q[hidup, i] = r[C, i, n][hidup]
    return -max(t[:2]), max(t[2:])


def gelombang(f, K):
    """Perubahan lengkung permukaan (mm) antar titik kisi, dilihat dari enam arah. Nol di bidang datar dan lengkung rata; besar di permukaan yang bergelombang."""
    X, F = K; w = X[1, 0, 0, 0] - X[0, 0, 0, 0]; O = []
    for a in range(3):
        V = np.moveaxis(F, a, 0); Q = np.moveaxis(X, a, 0)
        for V, Q in ((V, Q), (V[::-1], Q[::-1])):
            d = V < 0; ada = d.any(0) & ~d[0]; k = d.argmax(0).clip(1)[None]; v0, v1 = (np.take_along_axis(V, k - n, 0)[0] for n in (1, 0)); q = np.take_along_axis(Q, k[..., None] - 1, 0)[0].copy(); arah = Q[1, 0, 0, a] - Q[0, 0, 0, a]
            t0, t1 = np.zeros_like(v0), np.ones_like(v0); H = np.full(v0.shape, np.nan)
            for n in range(3):  # titik nol di sel itu, dirapatkan dua kali
                t = t0 + (t1 - t0) * (v0 / np.where(v0 == v1, 1, v0 - v1)).clip(0, 1)
                if n == 2: break
                p = q[ada]; p[:, a] += arah * t[ada]; v = np.ones_like(v0); v[ada] = f(*p.T); luar = v >= 0; t0, v0, t1, v1 = np.where(luar, t, t0), np.where(luar, v, v0), np.where(luar, t1, t), np.where(luar, v1, v)
            H[ada] = t[ada] * w + k[0][ada] * w
            for s in (0, 1):
                D = np.moveaxis(H, s, 0); c = abs(np.diff(D, axis=0)) / w; c = np.maximum(np.maximum(c[:-2], c[1:-1]), c[2:]); O.append(np.nan_to_num(np.diff(D, 3, axis=0) / (1 + c ** 4)).ravel())  # lereng curam dinilai dari arah lain
    return np.concatenate(O)


# ---------- jala ----------
def silang(a, b): return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]


def sisa_jala(m, d):
    """Jarak bertanda garis foto ke tepi siluet jala, dihitung ke ruas tepinya supaya mulus. Positif = model gemuk."""
    c = d["kamera"]; q = cf.proyeksi(c, m.vertices, d["tengah"])[0]; t = q[m.faces]; depan = silang(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) < 0
    A = m.face_adjacency; e = m.face_adjacency_edges; y = depan[A[:, 0]] != depan[A[:, 1]]; e, muka = e[y], np.where(depan[A[y, 0]], A[y, 0], A[y, 1])
    s = min(1., 1400 / np.ptp(np.r_[q, d["uv"]], 0).max()); lo = np.r_[q, d["uv"]].min(0) - 4 / s; wh = ((np.r_[q, d["uv"]].max(0) - lo) * s + 5).astype(int); S = np.zeros((wh[1], wh[0]), np.uint8)
    for x in np.round((t[depan] - lo) * s * 8).astype(np.int32): cv2.fillConvexPoly(S, x, 1, shift=3)
    I = cv2.erode(S, np.ones((5, 5), np.uint8)); a, b = q[e[:, 0]], q[e[:, 1]]; n = max(2, int(np.linalg.norm(b - a, axis=1).max() * s / 8)); w = (np.arange(n) + .5) / n; P = a[:, None] + (b - a)[:, None] * w[None, :, None]
    i = ((P - lo) * s).astype(int); luar = I[i[..., 1], i[..., 0]] == 0; ru = (b - a)[:, None] / n / 2; a, b, k = (P - ru)[luar], (P + ru)[luar], np.repeat(muka, n).reshape(-1, n)[luar]  # potongan tepi di dalam siluet dibuang
    ab = b - a; pj = np.maximum((ab ** 2).sum(1), 1e-12); g = d["uv"]; u = np.clip(((g[:, None] - a) * ab).sum(2) / pj, 0, 1); J = np.linalg.norm(g[:, None] - a - u[..., None] * ab, axis=2); z = J.argmin(1); J = J[np.arange(len(g)), z]
    sisi = lambda p: silang(ab[z], p - a[z]); dekat = np.sign(sisi(g)) == np.sign(sisi(t[k[z]].mean(1))); i = ((g - lo) * s).astype(int)  # piksel siluet kasar di dekat tepi, jadi di sana dipakai sisi ruasnya
    return np.where(np.where(J * s < 1.5, dekat, S[i[:, 1], i[:, 0]] > 0), J, -J) / d["skala"]


def semua(v):
    """(selisih mm per titik garis, selisih mm tiap ukuran resmi, syarat proyek, gelombang permukaan dibagi ukuran model)"""
    p = urai(v); m = G["m"]; M = {}
    def buat(pose):
        if pose not in M: M[pose] = (lambda x, y, z: panggil(m.sdf, p, x, y, z, pose=pose)) if G["sdf"] else panggil(m.jala, p, pose=pose)
        return M[pose]
    if G["sdf"]:
        foto = [None] * len(G["data"])
        for q in {d["pose"] for d in G["data"]}:
            I = [i for i, d in enumerate(G["data"]) if d["pose"] == q]
            for i, x in zip(I, sisa_sdf(buat(q), [G["data"][i] for i in I])): foto[i] = x
    else: foto = [sisa_jala(buat(d["pose"]), d) for d in G["data"]]
    K = {q: kisi(buat(q), r) for q, r in G["ruang"].items()} if G["sdf"] else {}
    uk = [(np.ptp(ujung(buat(u["pose"]), u["a"], K[u["pose"]])) if G["sdf"] else np.ptp(buat(u["pose"]).vertices[:, u["a"]])) - u["resmi"] for u in G["ukuran"]]
    return np.concatenate(foto), np.array(uk), np.ravel(m.syarat(p)) if hasattr(m, "syarat") else np.zeros(0), np.concatenate([gelombang(buat(q), k) / G["ruang"][q][1] for q, k in K.items()] or [np.zeros(0)])


def kotak(v, pose):
    """Batas kotak luar bentuk ini, dari SDF atau jalanya."""
    p = urai(v); m = G["m"]
    if not G["sdf"]: return panggil(m.jala, p, pose=pose).bounds
    f = lambda x, y, z: panggil(m.sdf, p, x, y, z, pose=pose); K = kisi(f, G["ruang"][pose]); return np.array([ujung(f, a, K) for a in range(3)]).T


def permukaan(pr, model, batas, satu=True):
    """Titik di permukaan bentuk hasil pas untuk model itu. None kalau proyek tidak punya bentuk.py dan param.json yang cocok, atau bentuknya tanpa pose padahal modelnya lebih dari satu."""
    f, q = Path(pr.get("bentuk", "bentuk.py")), Path("param.json")
    if not (f.exists() and q.exists()): return None
    ruang = (np.mean(batas, 0), float(np.ptp(batas, 0).max())); siapkan(str(f.resolve()), [], [], [], {model: ruang}); m = G["m"]
    if not (satu or G["pose"]): return None
    p = {k: np.array(v, float) for k, v in json.loads(q.read_text()).items() if k in m.PARAM}
    if any(np.shape(p.get(k)) != np.shape(v[0]) for k, v in m.PARAM.items()): print("PERINGATAN: param.json tidak cocok dengan bentuk.py, lubang tembus tidak diperiksa"); return None
    if not G["sdf"]: x = panggil(m.jala, p, pose=model); return x.sample(5000, seed=0)
    d = lambda X: panggil(m.sdf, p, *X.T, pose=model); X, F = kisi(lambda x, y, z: panggil(m.sdf, p, x, y, z, pose=model), ruang); w = X[1, 0, 0, 0] - X[0, 0, 0, 0]; X = (X[abs(F) < 1.5 * w][:, None] + np.stack(np.meshgrid(*[(-w / 4, w / 4)] * 3), -1).reshape(-1, 3)).reshape(-1, 3); e = ruang[1] * 2e-4
    for _ in range(4): g = np.stack([d(X + u) - d(X - u) for u in np.eye(3) * e], 1) / (2 * e); X = X - (d(X) / np.maximum((g ** 2).sum(1), .1))[:, None] * g
    return X[abs(d(X)) < .002 * ruang[1]]


def main(pr, pilih):
    f = pr.get("bentuk", "bentuk.py"); t0 = time.time()
    if not Path(f).exists(): sys.exit(f"{f} belum ada. Isinya:\n{__doc__}")
    if not Path("titik.json").exists(): sys.exit("jalankan r3d kamera (atau lembar) dulu")
    T = json.loads(Path("titik.json").read_text()); ujian = {n for n, x in pr["foto"].items() if x.get("peran") == "ujian"}; acuan = [n for n in T if n not in ujian and pr["foto"].get(n)]
    if x := [n for n in pilih if n not in acuan]: sys.exit(f"bukan foto acuan yang punya garis: {', '.join(x)}. Foto ujian tidak boleh dipakai menyetel. Pilihannya: {', '.join(acuan)}")
    if x := [n for n in acuan if pr["foto"][n].get("garis") != T[n]["garis"]]: sys.exit(f"garis berubah sesudah kamera, jalankan r3d kamera dulu: {', '.join(x)}")
    m = muat_bentuk(f); lewat = tuple(getattr(m, "LEWATI", [])); L = max([u["resmi"] for u in pr["ukuran"] if u["resmi"]], default=0)
    if not L: sys.exit('isi "resmi" di proyek.json dulu')
    ukuran = [dict(nama=u["nama"], a="XYZ".index(u["sumbu"]), resmi=u["resmi"], pose=u.get("model", pr["model"])) for u in pr["ukuran"] if u["resmi"] and not u["nama"].startswith(lewat or ("\0",))]
    model = lambda n: pr["foto"][n].get("model", pr["model"])
    if "pose" not in inspect.signature(getattr(m, "sdf", None) or m.jala).parameters and (x := [u for u in ukuran if u["pose"] not in {model(n) for n in pilih or acuan}]):  # ukuran model lain, bukan milik bentuk ini
        print("dilewati, ukuran model lain:", ", ".join(u["nama"] for u in x)); ukuran = [u for u in ukuran if u not in x]
    P = {k: tuple(np.asarray(x, float) for x in v) for k, v in m.PARAM.items()}; v0, lo, hi = (np.concatenate([np.broadcast_to(x[i], x[0].shape).ravel() for x in P.values()]) for i in range(3)); letak = []; i = 0
    for k, x in P.items(): letak.append((k, i, x[0].size, x[0].shape)); i += x[0].size
    if (x := [k for k, i, n, _ in letak if not (lo[i:i + n] < hi[i:i + n]).all()]): sys.exit(f"batas PARAM terbalik atau sama: {', '.join(x)}")
    q = Path("param.json"); lama = json.loads(q.read_text()) if q.exists() else {}
    for k, i, n, bt in letak:
        if k in lama and np.shape(lama[k]) == bt: v0[i:i + n] = np.ravel(lama[k])
    sk = hi - lo; v0 = np.clip(v0, lo + 1e-4 * sk, hi - 1e-4 * sk); X = np.vstack([np.array(T[n]["titik"])[:, :3] for n in pilih or acuan])
    ruang = {q: ((X.min(0) + X.max(0)) / 2, L) for q in dict.fromkeys([*map(model, pilih or acuan), *(u["pose"] for u in ukuran)])}; siapkan(str(Path(f).resolve()), [], ukuran, letak, ruang)
    for _ in range(2):  # benda kecil di proyek besar perlu kisi dan batas seukuran dirinya
        for n in ruang: x = kotak(v0, n); ruang[n] = (x.mean(0), cf.skala(pr, n, np.ptp(x, 0).max())) if np.ptp(x, 0).all() else ruang[n]
    batas = lambda n: ruang[model(n)][1] * pr["batas"]["p95_persen"] / 100; data = []; bagian = []
    for n in pilih or acuan:
        d = dict(T[n], garis={b: g for b, g in T[n]["garis"].items() if not b.startswith(lewat or ("\0",))})
        if not d["garis"]: continue
        _, tengah, _, c, _, k, garis = cf.siap(d, Path(".")); uv = []  # kamera dan garis sama persis dengan yang dipakai r3d ukur
        for b, g in garis.items():
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=1))]; j = np.interp(np.linspace(0, s[-1], max(8, int(s[-1] / k / ruang[model(n)][1] * 60))), s, np.arange(len(g))); uv.append(np.c_[np.interp(j, np.arange(len(g)), g[:, 0]), np.interp(j, np.arange(len(g)), g[:, 1])]); bagian += [f"{n}/{b}"] * len(j)
        data.append(dict(uv=np.vstack(uv), kamera=np.array(c), tengah=tengah, skala=k, pose=model(n)))
    if not data: sys.exit("tidak ada garis acuan yang bisa dipakai")
    B = np.array(bagian); nama = list(dict.fromkeys(bagian)); N = len(B); lim = {b: batas(b.rsplit("/", 1)[0]) for b in nama}; Li = np.array([lim[b] for b in bagian]); Lr = Li.mean() / pr["batas"]["p95_persen"] * 100
    isi = (str(Path(f).resolve()), data, ukuran, letak, ruang); siapkan(*isi); h = sk * (1e-3 if G["sdf"] else 4e-3); berat = np.ones(N); longgar = np.array([u["resmi"] for u in ukuran]) * pr["batas"]["ukuran_persen"] / 100 * .6  # di dalam ini foto yang menentukan
    awal = semua(v0); Ns = max(1, np.count_nonzero(awal[3])); redam = lambda s: s / np.sqrt(1 + (s / .01) ** 2)  # lekuk tajam yang disengaja tidak ikut ditarik
    def susun(r, BU, BH):  # BU = bobot ukuran resmi, BH = bobot kehalusan. Foto diredam supaya jiplakan yang salah tidak menarik bentuk
        d, u, s, w = r; g = Li * .8; d = d * berat; u = np.sign(u) * np.maximum(abs(u) - longgar, 0); return np.r_[d * np.sqrt(2 / (np.sqrt(1 + (d / g) ** 2) + 1)), u * N ** .5 * BU, s * (N / 30) ** .5, redam(w) * Lr * BH * (N / Ns) ** .5]
    p95 = lambda d: {b: float(np.percentile(abs(d[B == b]), 95)) for b in nama}; sisa = lambda e: max(e[b] / lim[b] for b in nama)
    with ProcessPoolExecutor(max(1, min(8, (os.cpu_count() or 2) - 1)), initializer=siapkan, initargs=isi) as kolam:
        tahan = lambda v: (v - v0) / sk * Lr * 2e-4 * N ** .5  # parameter yang tidak terlihat di foto tetap di tempatnya
        def jac(v, BU, BH):
            nonlocal langkah, kabar
            a = np.where(v + h < hi, h, -h); F = list(kolam.map(semua, [v, *(v + np.diag(a))])); w = F[0][3]; d = susun(F[0], BU, BH); langkah += 1; t = time.time()
            if t - kabar > 5: kabar = t; e = p95(F[0][0]); b = max(nama, key=lambda b: e[b] / lim[b]); print(f"jalur {jalur}, putaran {putaran}/3 langkah {langkah}: terburuk {b} p95 {e[b]:.2f} dari batas {lim[b]:.2f} mm, {t - t0:.0f} detik, jalur ini selesai paling lama {(t - t1) / langkah * (30 - langkah + 30 * (3 - putaran)):.0f} detik lagi", flush=True)
            F = [(*x[:3], np.where(abs(x[3] - w) < .003, x[3], w)) for x in F[1:]]  # titik kisi yang pindah ke permukaan lain tidak punya turunan
            return np.vstack([np.stack([(susun(x, BU, BH) - d) / b for x, b in zip(F, a)], 1), np.diag(Lr * 2e-4 * N ** .5 / sk)])
        v = v0; kabar = 0; meleset = lambda x: max([sisa(p95(x[0])), *(abs(x[1]) / longgar * .6)]); calon = [(meleset(awal), v0, awal)]  # 1 = tepat di batas
        print(f"{len(v)} parameter, {N} titik garis, batas p95 " + ", ".join(f"{x:.2f}" for x in dict.fromkeys(lim.values())) + " mm", flush=True)
        def cocok(v, BU, BH): v = least_squares(lambda v: np.r_[susun(semua(v), BU, BH), tahan(v)], v, jac=lambda v: jac(v, BU, BH), bounds=(lo, hi), x_scale=sk, max_nfev=30, ftol=3e-4, xtol=1e-5).x; x = semua(v); return meleset(x), v, x
        for jalur, BH in ((("halus", 1.), ("foto", .05)) if G["sdf"] else (("foto", 0.),)):  # jalur halus ditinggalkan begitu ada garis foto di luar batas, lalu diulang dari awal dengan foto sebagai penentu
            v = v0; berat = np.ones(N)
            for putaran, BU in enumerate((.05, .16, .5), 1):  # foto dulu, lalu ukuran resmi makin mengikat; dibalik berarti cepat tersangkut
                langkah = 0; t1 = time.time(); calon.append(cocok(v, BU, BH)); v, akhir = calon[-1][1:]; e = p95(akhir[0])
                if calon[-1][0] <= 1 or jalur == "halus" and sisa(e) > 1: break
                berat = berat * np.array([np.clip(e[b] / lim[b], 1, 2) for b in B])  # bagian yang belum lulus diberi bobot lebih
            if calon[-1][0] <= 1: break
    if calon[-1][0] > 1: _, v, akhir = min(calon, key=lambda x: x[0]); e = p95(akhir[0])  # tidak ada yang lulus: jangan sampai lebih buruk dari titik awalnya
    a = p95(awal[0]); print("rata + artinya model gemuk")
    for b in nama: print(f"{b:28s} p95 {a[b]:6.2f} -> {e[b]:6.2f} mm, batas {lim[b]:.2f}, rata {akhir[0][B == b].mean():+.2f}{'' if e[b] <= lim[b] else '   BELUM PAS'}")
    salah = [b for b in nama if e[b] > lim[b]]
    for u, x, y in zip(ukuran, awal[1], akhir[1]): ok = abs(y) <= u["resmi"] * pr["batas"]["ukuran_persen"] / 100; salah += [] if ok else [u["nama"]]; print(f"{u['nama']:28s} {u['resmi'] + x:.1f} -> {u['resmi'] + y:.1f} mm, resmi {u['resmi']}{'' if ok else '   BELUM PAS'}")
    if G["sdf"]: print("gelombang permukaan {:.3f} -> {:.3f} mm (makin kecil makin halus; periksa dengan r3d lihat --zebra)".format(*(np.sqrt((redam(x[3]) ** 2).sum() / Ns) * Lr for x in (awal, akhir))))
    else: print("kehalusan tidak dijaga untuk jala, periksa dengan r3d lihat --zebra")
    if x := [k for k, i, n, _ in letak if (np.minimum(v - lo, hi - v)[i:i + n] < 5e-3 * sk[i:i + n]).any()]: print("mentok di batas PARAM, periksa batasnya:", ", ".join(x))
    q.write_text(json.dumps(lama | {k: np.round(x, 4).tolist() for k, x in urai(v).items()}, indent=1)); print(f"param.json, {time.time() - t0:.0f} detik. Bangun model dari param.json, lalu r3d ukur (foto ujian baru diperiksa di sana)")
    if salah: print("BELUM PAS:", ", ".join(salah), "- bentuknya mungkin butuh parameter lain, atau jiplakannya salah")
    return bool(salah)
