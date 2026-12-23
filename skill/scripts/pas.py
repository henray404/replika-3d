"""r3d pas: setel parameter bentuk sampai garis luarnya pas dengan "garis" di foto acuan, sambil menjaga ukuran resmi -> param.json.

Bentuknya milik proyek, di bentuk.py (mm, sumbu seperti alat.md):
  PARAM = {"lebar": (70, 50, 90), "stasiun": ([10, 12, 9], 5, 20)}      nama: (awal, paling kecil, paling besar)
  def sdf(p, x, y, z): ...     jarak bertanda, negatif di dalam; atau
  def jala(p): ...             trimesh.Trimesh, untuk bentuk kotak atau hasil Sculta
Boleh juga: argumen terakhir pose (file "model" foto itu), syarat(p) = daftar selisih mm yang harus nol, dan
LEWATI = ["kaki"] (awalan bagian garis atau nama ukuran yang belum ada di bentuk ini).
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


def siapkan(f, data, ukuran, letak, pusat, L):
    m = muat_bentuk(f); fn = getattr(m, "sdf", None) or m.jala
    G.update(m=m, sdf=hasattr(m, "sdf"), pose="pose" in inspect.signature(fn).parameters, data=data, ukuran=ukuran, letak=letak, pusat=pusat, L=L)


# ---------- SDF ----------
def sisa_sdf(f, d):
    """Sinar lewat garis luar harus tepat menyinggung permukaan. Positif = model gemuk."""
    c = d["kamera"]; r = R.from_rotvec(c[1:4]).inv(); a = np.c_[(d["uv"] - d["tengah"]) / np.exp(c[0]), np.ones(len(d["uv"]))]; a = r.apply(a / np.linalg.norm(a, axis=1)[:, None]); o = -r.apply(c[4:7])
    t = (G["pusat"] - o) @ a.T; h = 2.2 * G["L"] / 80; i = np.arange(len(a)); t = t[:, None] + np.linspace(-1.1, 1.1, 81) * G["L"]
    for _ in range(3):  # makin rapat di sekitar titik terdekat
        X = o + a[:, None] * t[..., None]; t0 = t[i, f(X[..., 0], X[..., 1], X[..., 2]).argmin(1)]; t = t0[:, None] + np.linspace(-h, h, 13); h /= 6
    X = o + a * t0[:, None]; e = G["L"] * 2e-4; g = np.stack([f(*(X + q).T) - f(*(X - q).T) for q in np.eye(3) * e], 1) / (2 * e)
    return -f(*X.T) / np.clip(np.linalg.norm(g, axis=1), .35, 2)  # SDF gabungan sering tidak bergradien 1


def kisi(f):
    s = np.linspace(-.9, .9, 40) * G["L"]; X = np.stack(np.meshgrid(*(q + s for q in G["pusat"]), indexing="ij"), -1); return X, f(X[..., 0], X[..., 1], X[..., 2])


def rentang(f, a, K=None):
    """Ukuran luar SDF di satu sumbu: titik terluar dicari di kisi kasar, lalu kotak kecil di sekitarnya dirapatkan."""
    X, F = K or kisi(f); w0 = 1.8 / 39 * G["L"]; lain = [i for i in range(3) if i != a]; U = []
    if not (F < 0).any(): return 0.
    for arah in (-1, 1):
        # calon: titik kisi terluar di dalam benda, dan titik di dekat permukaan yang mungkin mewakili tonjolan lebih kecil dari kisi
        maju = X[..., a] * arah; calon = [np.where(F < 0, maju, -np.inf), np.where(F < .7 * w0, maju - F, -np.inf)]; ujung = []
        for q in (X[np.unravel_index(k.argmax(), F.shape)].copy() for k in calon):
            w = 1.4 * w0; t = -np.inf
            for _ in range(4):
                r = [q[i] + np.linspace(-w, w, 11) * (arah if i == a else 1) for i in range(3)]; V = np.moveaxis(f(*np.meshgrid(*r, indexing="ij")), a, 0); w /= 3
                if not (V < 0).any(): break
                k = np.where((V < 0).any(0), 10 - (V < 0)[::-1].argmax(0), -1); b = k.clip(0, 9); v0, v1 = (np.take_along_axis(V, (b + n)[None], 0)[0] for n in (0, 1))  # sel terluar yang masih di dalam, lalu titik nolnya
                x = r[a] * arah; T = np.where(k < 0, -np.inf, x[b] + (x[1] - x[0]) * np.clip(v0 / np.where(v0 == v1, -1, v0 - v1), 0, 1)); m = np.unravel_index(T.argmax(), T.shape); t = T[m]; q[a] = arah * t; q[lain[0]], q[lain[1]] = r[lain[0]][m[0]], r[lain[1]][m[1]]
            ujung.append(t)
        U.append(max(ujung))
    return sum(U)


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
    """(selisih mm per titik garis, selisih mm tiap ukuran resmi, syarat proyek)"""
    p = urai(v); m = G["m"]; M = {}
    def buat(pose):
        if pose not in M: M[pose] = (lambda x, y, z: panggil(m.sdf, p, x, y, z, pose=pose)) if G["sdf"] else panggil(m.jala, p, pose=pose)
        return M[pose]
    foto = [(sisa_sdf if G["sdf"] else sisa_jala)(buat(d["pose"]), d) for d in G["data"]]
    K = {q: kisi(buat(q)) for q in {u["pose"] for u in G["ukuran"]}} if G["sdf"] else {}
    uk = [(rentang(buat(u["pose"]), u["a"], K[u["pose"]]) if G["sdf"] else np.ptp(buat(u["pose"]).vertices[:, u["a"]])) - u["resmi"] for u in G["ukuran"]]
    return np.concatenate(foto), np.array(uk), np.ravel(m.syarat(p)) if hasattr(m, "syarat") else np.zeros(0)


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
    data = []; bagian = []
    for n in pilih or acuan:
        d = dict(T[n], garis={b: g for b, g in T[n]["garis"].items() if not b.startswith(lewat or ("\0",))})
        if not d["garis"]: continue
        _, tengah, _, c, _, k, garis = cf.siap(d, Path(".")); uv = []  # kamera dan garis sama persis dengan yang dipakai r3d ukur
        for b, g in garis.items():
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=1))]; j = np.interp(np.linspace(0, s[-1], max(8, int(s[-1] / k / L * 60))), s, np.arange(len(g))); uv.append(np.c_[np.interp(j, np.arange(len(g)), g[:, 0]), np.interp(j, np.arange(len(g)), g[:, 1])]); bagian += [f"{n}/{b}"] * len(j)
        data.append(dict(uv=np.vstack(uv), kamera=np.array(c), tengah=tengah, skala=k, pose=pr["foto"][n].get("model", pr["model"])))
    if not data: sys.exit("tidak ada garis acuan yang bisa dipakai")
    P = {k: tuple(np.asarray(x, float) for x in v) for k, v in m.PARAM.items()}; v0, lo, hi = (np.concatenate([np.broadcast_to(x[i], x[0].shape).ravel() for x in P.values()]) for i in range(3)); letak = []; i = 0
    for k, x in P.items(): letak.append((k, i, x[0].size, x[0].shape)); i += x[0].size
    if (x := [k for k, i, n, _ in letak if not (lo[i:i + n] < hi[i:i + n]).all()]): sys.exit(f"batas PARAM terbalik atau sama: {', '.join(x)}")
    q = Path("param.json"); lama = json.loads(q.read_text()) if q.exists() else {}
    for k, i, n, bt in letak:
        if k in lama and np.shape(lama[k]) == bt: v0[i:i + n] = np.ravel(lama[k])
    sk = hi - lo; v0 = np.clip(v0, lo + 1e-4 * sk, hi - 1e-4 * sk); X = np.vstack([np.array(T[n]["titik"])[:, :3] for n in pilih or acuan]); pusat = (X.min(0) + X.max(0)) / 2; B = np.array(bagian); nama = list(dict.fromkeys(bagian)); N = len(B); lim = L * pr["batas"]["p95_persen"] / 100
    isi = (str(Path(f).resolve()), data, ukuran, letak, pusat, L); siapkan(*isi); h = sk * (1e-3 if G["sdf"] else 4e-3); berat = np.ones(N); longgar = np.array([u["resmi"] for u in ukuran]) * pr["batas"]["ukuran_persen"] / 100 * .6  # di dalam ini foto yang menentukan
    def susun(r, BU):  # BU = bobot ukuran resmi. Foto diredam supaya jiplakan yang salah tidak menarik bentuk
        d, u, s = r; g = lim * .8; d = d * berat; u = np.sign(u) * np.maximum(abs(u) - longgar, 0); return np.r_[d * np.sqrt(2 / (np.sqrt(1 + (d / g) ** 2) + 1)), u * N ** .5 * BU, s * (N / 30) ** .5]
    with ProcessPoolExecutor(max(1, min(8, (os.cpu_count() or 2) - 1)), initializer=siapkan, initargs=isi) as kolam:
        tahan = lambda v: (v - v0) / sk * L * 2e-4 * N ** .5  # parameter yang tidak terlihat di foto tetap di tempatnya
        def jac(v, BU):
            a = np.where(v + h < hi, h, -h); F = list(kolam.map(semua, [v, *(v + np.diag(a))])); d = susun(F[0], BU); return np.vstack([np.stack([(susun(x, BU) - d) / b for x, b in zip(F[1:], a)], 1), np.diag(L * 2e-4 * N ** .5 / sk)])
        p95 = lambda d: {b: float(np.percentile(abs(d[B == b]), 95)) for b in nama}; awal = semua(v0); v = v0
        for BU in (.05, .16, .5):  # foto dulu, lalu ukuran resmi makin mengikat; dibalik berarti cepat tersangkut
            v = least_squares(lambda v: np.r_[susun(semua(v), BU), tahan(v)], v, jac=lambda v: jac(v, BU), bounds=(lo, hi), x_scale=sk, max_nfev=30, ftol=1e-4, xtol=1e-5).x; akhir = semua(v); e = p95(akhir[0])
            if max(e.values()) <= lim and (abs(akhir[1]) <= longgar / .6).all(): break
            berat = berat * np.array([np.clip(e[b] / lim, 1, 2) for b in B])  # bagian yang belum lulus diberi bobot lebih
    a = p95(awal[0]); print(f"batas p95 {lim:.2f} mm; rata + artinya model gemuk")
    for b in nama: print(f"{b:28s} p95 {a[b]:6.2f} -> {e[b]:6.2f} mm, rata {akhir[0][B == b].mean():+.2f}{'' if e[b] <= lim else '   BELUM PAS'}")
    salah = [b for b in nama if e[b] > lim]
    for u, x, y in zip(ukuran, awal[1], akhir[1]): ok = abs(y) <= u["resmi"] * pr["batas"]["ukuran_persen"] / 100; salah += [] if ok else [u["nama"]]; print(f"{u['nama']:28s} {u['resmi'] + x:.1f} -> {u['resmi'] + y:.1f} mm, resmi {u['resmi']}{'' if ok else '   BELUM PAS'}")
    if x := [k for k, i, n, _ in letak if (np.minimum(v - lo, hi - v)[i:i + n] < 5e-3 * sk[i:i + n]).any()]: print("mentok di batas PARAM, periksa batasnya:", ", ".join(x))
    q.write_text(json.dumps(lama | {k: np.round(x, 4).tolist() for k, x in urai(v).items()}, indent=1)); print(f"param.json, {len(v)} parameter, {N} titik garis, {time.time() - t0:.0f} detik. Bangun model dari param.json, lalu r3d ukur (foto ujian baru diperiksa di sana)")
    if salah: print("BELUM PAS:", ", ".join(salah), "- bentuknya mungkin butuh parameter lain, atau jiplakannya salah")
    return bool(salah)
