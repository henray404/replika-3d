"""Alat proyek replika, semua membaca proyek.json di folder kerja (format: alat.md).
r3d baru <folder> "<judul>" [hemat|cepat]   siapkan proyek dari template
r3d unduh                        ambil foto di "sumber", pindah URL kalau macet, lalu buat ref/lembar.jpg
r3d kisi <foto> x0 y0 x1 y1 [skala] [gamma]   potongan berkisi piksel asli untuk menjiplak -> ref/kisi.jpg
r3d jiplak <foto> [radius px] [bagian...]     titik "kasar" di proyek.json dirapatkan ke tepi foto -> "garis" dan ref/jiplak.jpg
r3d kamera                       kalibrasi kamera dari titik ciri -> kamera.json dan titik.json
r3d lembar <gambar>              lembar desain tiga tampak -> foto, kamera, dan garis luar; pengganti kamera untuk karakter fiksi
r3d ukur                         ukuran resmi dan garis luar ke foto; keluar 1 kalau belum lulus
r3d pas [foto...]                setel parameter bentuk.py sampai garis luarnya pas ke foto acuan, ukuran resmi dijaga -> param.json
r3d cek [--zebra] [foto...]      render cepat dari kamera foto, disandingkan -> render/banding.jpg atau render/zebra.jpg
r3d lihat [--zebra] [az,el[,zoom]...] [model]   render cepat dari sudut bebas -> render/lihat.jpg atau render/lihat_zebra.jpg
r3d warna [foto...]              render kecil dengan bahan dan cahaya "akhir" -> render/warna.jpg, dan beda warna di daerah "warna"
r3d akhir [foto...]              render akhir di latar belakang -> render/akhir_*.png, preview.png, render/akhir.log
r3d coba                         jalankan semua percobaan coba.json di panel, Chrome terpisah tanpa jendela -> render/coba/
r3d makhluk <skrip.py> [...]     jalankan skrip proyek dengan alat makhluk (from makhluk import kulit, organ, foto, panggang); lihat makhluk.md
r3d potret [nama,...] [persen] [sampel] [adegan.json]   render makhluk dari adegan.json -> render/p_<nama>.png, dan render/sanding.jpg kalau fotonya punya "acuan"
r3d tahap <nama>|selesai         referensi, kamera, bentuk, detail, akhir; "selesai" menutup dan merangkum waktu.jsonl"""
import json, os, shutil, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2
import numpy as np
from sistem import ANTRE, blender, gpu, LEPAS, SAYA

SINI = Path(__file__).resolve().parent
TAHAP = ["referensi", "kamera", "bentuk", "detail", "akhir"]
OTOMATIS = {"unduh": "referensi", "kamera": "kamera", "lembar": "kamera", "pas": "bentuk", "ukur": "bentuk", "akhir": "akhir", "makhluk": "bentuk"}  # tahap hanya maju
WAKTU = Path("waktu.jsonl")


# ---------- catatan waktu ----------
def jam(t): return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t))


def catat(**d):
    with WAKTU.open("a") as f: f.write(json.dumps(d, ensure_ascii=False) + "\n")


def catatan(): return [json.loads(b) for b in WAKTU.read_text().splitlines()] if WAKTU.exists() else []


def tahap(nama, otomatis=False):
    if nama not in TAHAP + ["selesai"]: sys.exit(f"tahap harus salah satu dari: {', '.join(TAHAP)}, selesai")
    L = catatan(); t = time.time(); T = [x for x in L if "tahap" in x]; kini = T[-1] if T and "selesai" not in T[-1] else None
    if kini and (kini["tahap"] == nama or otomatis and TAHAP.index(nama) <= TAHAP.index(kini["tahap"])): return
    if otomatis and T and not kini: return  # proyek sudah ditutup
    if kini: catat(tahap=kini["tahap"], mulai=kini["mulai"], selesai=jam(t), detik=round(t - kini["t"], 1), t=kini["t"])
    if nama != "selesai": catat(tahap=nama, mulai=jam(t), t=round(t, 1)); return
    L = catatan(); T = [x for x in L if "tahap" in x and "detik" in x]; A = [x for x in L if "alat" in x]
    for n in TAHAP:
        d = sum(x["detik"] for x in T if x["tahap"] == n); a = [x for x in A if any(y["tahap"] == n and y["t"] <= x["t"] < y["t"] + y["detik"] for y in T)]
        if d: print(f"{n:10s} {d/60:6.1f} menit, alat r3d {sum(x['detik'] for x in a)/60:.1f} menit ({len(a)} kali)")
    print(f"total      {sum(x['detik'] for x in T)/60:6.1f} menit. Sisa di luar alat r3d: AI menulis, build, dan jeda.")


# ---------- referensi ----------
def ratakan(f):
    """Foto berlatar transparan diratakan ke latar polos yang kontras dengan tepinya. Aslinya pindah ke ref/asli/."""
    f = Path(f); b = f.open("rb").read(26) if f.exists() else b""
    if not (b[:4] == b"\x89PNG" and b[25] in (4, 6) or b[8:12] == b"WEBP"): return
    im = cv2.imread(str(f), -1)
    if im is None or im.ndim < 3 or im.shape[2] != 4: return
    if im.dtype == np.uint16: im = (im / 257).astype(np.uint8)
    a = im[..., 3:] / 255.
    if a.min() > .98: return
    isi = (a[..., 0] > .5).astype(np.uint8); tepi = (isi > 0) & (cv2.erode(isi, np.ones((9, 9), np.uint8), borderValue=0) == 0)
    latar = 235 if not tepi.any() or np.median(im[tepi][:, :3]) < 128 else 40; asli = f.parent / "asli" / f.name; asli.parent.mkdir(exist_ok=True); shutil.copy2(f, asli)
    cv2.imwrite(str(f), (im[..., :3] * a + latar * (1 - a)).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 101] if b[8:12] == b"WEBP" else []); print(f"{f}: latar transparan diratakan ke abu {latar}, aslinya di {asli}")


def ambil(url, batas=20, maks=40_000_000):
    """Batas waktu untuk seluruh unduhan; timeout urllib sendiri hanya berlaku per paket."""
    if not url.startswith(("https://", "http://")): raise ValueError("hanya http(s)")
    t = time.time(); b = bytearray()
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; ref-fetch/1.0)"}), timeout=8) as r:
        while p := r.read1(65536):
            b += p
            if time.time() - t > batas: raise TimeoutError(f"lewat {batas} detik")
            if len(b) > maks: raise ValueError("terlalu besar")
    im = cv2.imdecode(np.frombuffer(b, np.uint8), 1)
    if im is None or max(im.shape) < 600: raise ValueError("bukan gambar, atau lebih kecil dari 600 px")
    return bytes(b), im


def unduh(pr):
    ref = Path("ref"); ref.mkdir(exist_ok=True); asal = ref / "sumber.json"; S = json.loads(asal.read_text()) if asal.exists() else {}
    def satu(nama):
        if Path(nama).name != nama: return nama, None, ["nama foto tidak boleh berisi folder"]
        if nama in S and Path(S[nama]["file"]).exists(): return nama, S[nama], ["sudah ada"]
        G = []
        for u in pr["sumber"][nama]:
            try: b, im = ambil(u)
            except Exception as e: G.append(f"{type(e).__name__}: {e}"); continue
            f = ref / (nama + (".png" if b[:4] == b"\x89PNG" else ".jpg" if b[:2] == b"\xff\xd8" else ".webp" if b[8:12] == b"WEBP" else ".img")); f.write_bytes(b); ratakan(f)
            return nama, dict(file=str(f), url=u, ukuran=[im.shape[1], im.shape[0]]), G
        return nama, None, G
    with ThreadPoolExecutor(6) as p:
        for n, h, g in p.map(satu, pr["sumber"]):
            print(f"{n}: {h['file'] + ' ' + str(h['ukuran']) if h else 'GAGAL, tambah URL lain'}", *g, sep=" | ")
            if h: S[n] = h
    asal.write_text(json.dumps(S, indent=1)); F = [(n, cv2.imread(h["file"])) for n, h in S.items()]
    if F: tumpuk([kotak(i, 480, 320, n) for n, i in F if i is not None], 4, ref / "lembar.jpg")
    return any(n not in S for n in pr["sumber"])


def kotak(im, w, h, teks=""):
    s = min(w / im.shape[1], h / im.shape[0]); im = cv2.resize(im, (max(1, int(im.shape[1] * s)), max(1, int(im.shape[0] * s))), interpolation=cv2.INTER_AREA)
    o = np.full((h, w, 3), 30, np.uint8); o[:im.shape[0], :im.shape[1]] = im
    cv2.putText(o, teks, (6, h - 8), 0, .6, (0, 0, 0), 4); cv2.putText(o, teks, (6, h - 8), 0, .6, (0, 255, 255), 1); return o


def tumpuk(I, kolom, ke):
    I = I + [np.zeros_like(I[0])] * (-len(I) % kolom); Path(ke).parent.mkdir(exist_ok=True)
    cv2.imwrite(str(ke), np.vstack([np.hstack(I[k:k + kolom]) for k in range(0, len(I), kolom)]), [1, 88]); print(ke)


def kisi(f, x0, y0, x1, y1, skala=2, gamma=1.6):
    x0, y0, x1, y1 = map(int, (x0, y0, x1, y1)); s = float(skala); im = cv2.imread(f)[y0:y1, x0:x1]
    im = (255 * (cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC) / 255.) ** (1 / float(gamma))).astype(np.uint8); st = next(k for k in (10, 20, 50, 100, 200, 500, 1000) if k * s >= 60)
    for x in range(-(-x0 // st) * st, x1, st): cv2.line(im, (int((x - x0) * s), 0), (int((x - x0) * s), im.shape[0]), (0, 220, 220), 1); cv2.putText(im, str(x), (int((x - x0) * s) + 2, 12), 0, .42, (0, 255, 255), 1)
    for y in range(-(-y0 // st) * st, y1, st): cv2.line(im, (0, int((y - y0) * s)), (im.shape[1], int((y - y0) * s)), (220, 220, 0), 1); cv2.putText(im, str(y), (0, int((y - y0) * s) - 2), 0, .42, (255, 255, 0), 1)
    cv2.imwrite("ref/kisi.jpg", im, [1, 90]); print("ref/kisi.jpg")


def rapat(abu, P, r, langkah):
    """Titik kasar -> garis mulus di tepi kontras terkuat dalam jarak r piksel; putaran kedua mempersempit pencarian."""
    from scipy.interpolate import PchipInterpolator
    from scipy.ndimage import gaussian_filter1d, map_coordinates, median_filter
    P = np.array(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; p = PchipInterpolator(s, P)(np.linspace(0, s[-1], max(8, int(s[-1] / langkah))))
    for k in (1, .45):
        N = np.gradient(p, axis=0)[:, ::-1] * [1, -1]; N /= np.linalg.norm(N, axis=1)[:, None]; o = np.linspace(-r * k, r * k, 61); Q = p[:, None] + N[:, None] * o[None, :, None]
        G = abs(np.gradient(map_coordinates(abu, [Q[..., 1], Q[..., 0]], order=1, mode="nearest"), axis=1)) * np.exp(-(o / (r * k)) ** 2 * .7); p = p + N * gaussian_filter1d(median_filter(o[G.argmax(1)], 7), 1.5)[:, None]
    return p


def jiplak(pr, n, r=None, *bagian):
    f = pr["foto"][n]; im = cv2.imread(f["file"]); L = max(im.shape); r = float(r or L / 150); K = f.get("kasar", {})
    if x := [b for b in bagian or [""] if b not in K and (b or not K)]: sys.exit(f'"kasar" foto {n} belum berisi: {", ".join(x) or "apa pun"}')
    abu = 255 * (cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (0, 0), max(1, L / 1300)) / 255.) ** .5
    for b in bagian or K: f.setdefault("garis", {})[b] = rapat(abu, K[b], r, L / 190).round(1).tolist()
    for b, G in f["garis"].items(): cv2.polylines(im, [np.round(G).astype(np.int32)], False, (0, 0, 255), max(1, L // 1200)); cv2.putText(im, b, tuple(int(v) for v in G[len(G) // 2]), 0, L / 2600, (0, 160, 0), max(1, L // 1300))
    U = np.vstack(list(f["garis"].values())); a, z = np.maximum(U.min(0) - L / 40, 0).astype(int), (U.max(0) + L / 40).astype(int); cv2.imwrite("ref/jiplak.jpg", im[a[1]:z[1], a[0]:z[0]], [1, 90])
    Path("proyek.json").write_text(json.dumps(pr, indent=1, ensure_ascii=False)); print(f"ref/jiplak.jpg, radius {r:.0f} px. Lihat dulu; bagian yang menempel ke tepi salah diulang dengan radius lebih kecil. Lalu r3d kamera dan ukur")


# ---------- ukur ----------
def muat(pr):
    """Part model dalam mm, Z ke atas. GLB: meter, Y ke atas (depan +Z menjadi -Y). STL: sudah mm, Z ke atas."""
    import trimesh
    m = trimesh.load(pr["model"])
    if not isinstance(m, trimesh.Scene): return {"model": m}
    O = {}
    for n in m.graph.nodes_geometry:
        T, g = m.graph[n]; q = m.geometry[g].copy(); q.apply_transform(T); q.vertices = np.c_[q.vertices[:, 0], -q.vertices[:, 2], q.vertices[:, 1]] * 1000; O[n] = q
    return O


def lolos(o, arah, S):
    """Sinar dari o ke arah tidak mengenai satu pun segitiga S (n, 3, 3)."""
    a, u, v = S[:, 0], S[:, 1] - S[:, 0], S[:, 2] - S[:, 0]; h = np.cross(arah, v); det = (u * h).sum(1); det = np.where(abs(det) < 1e-12, np.inf, det); w = o - a; p = (w * h).sum(1) / det; q = np.cross(w, u); r = q @ arah / det
    return not ((p >= 0) & (r >= 0) & (p + r <= 1) & ((v * q).sum(1) / det > .01)).any()


def lubang(m, kecil, S):
    """Tepi terbuka lebih lebar dari `kecil` mm yang terlihat dari luar: [(lebar, titik tengah)]. S = segitiga semua part.
    Dilewati: lembaran tipis seperti stiker, dan sisi terbuka yang tertutup part lain, misalnya bawah tombol di dalam casing."""
    import trimesh
    m = trimesh.Trimesh(m.vertices, m.faces, process=False); m.merge_vertices(merge_tex=True, merge_norm=True, digits_vertex=4); m.update_faces(m.nondegenerate_faces()); K = np.sort(m.edges, 1); tepi, n = np.unique(K, axis=0, return_counts=True); tepi = tepi[n == 1]; O = []
    if not len(tepi): return O
    def tegak(g): g = g - g.mean(0); return np.linalg.svd(g.T @ g)[2][2]  # arah tegak lurus bidang tepi
    def terlihat(g, pusat): c = g.mean(0); d = tegak(g); d = d if d @ (c - pusat) > 0 else -d; return any(lolos(o, d, S) for o in np.r_[[c], c + (g[::max(1, len(g) // 8)] - c) * .5])
    badan = trimesh.graph.connected_component_labels(m.edges, len(m.vertices)); putus = trimesh.graph.connected_component_labels(tepi, len(m.vertices))
    for b in np.unique(badan[tepi[:, 0]]):
        T = tepi[badan[tepi[:, 0]] == b]; G = [m.vertices[np.unique(T[putus[T[:, 0]] == p])] for p in np.unique(putus[T[:, 0]])]; w = [float(np.linalg.norm(np.ptp(g, 0))) for g in G]; g = G[int(np.argmax(w))]
        tebal = np.ptp((m.vertices[badan == b] - g.mean(0)) @ tegak(g))
        if tebal > .25 * max(w): O += [(x, y.mean(0)) for x, y in zip(w, G) if x > kecil and terlihat(y, m.vertices[badan == b].mean(0))]
    return O


def bolong(M, pr, model, kecil, satu):
    """Permukaan bentuk.py (hasil r3d pas) yang tidak ada di model: potongan yang tembus tidak terlihat dari garis luar maupun dari tepi jala."""
    import pas, trimesh
    from scipy.spatial import cKDTree
    m = trimesh.util.concatenate(M); X = pas.permukaan(pr, model, m.bounds, satu)
    if X is None: return None
    d = cKDTree(trimesh.sample.sample_surface(m, 200000, seed=0)[0]).query(X)[0]; return (float(d.max()), X[d.argmax()]) if d.max() > 2.5 * kecil else None


def lembar_utuh(pr, T):
    """Titik lembar yang dibuang atau digeser, dan batas yang dilonggarkan, selalu dicetak. Tanpa penjelasan di "alasan" pada proyek.json: gagal."""
    f = Path("ref/garis-lembar.json"); gagal = []
    if not f.exists(): return gagal  # lembar dibaca sebelum pemeriksaan ini ada
    A = json.loads(f.read_text()); alasan = pr.get("alasan", {}); titik = lambda G: {tuple(p) for g in G.values() for p in g}; X = {}
    for n, G in A["garis"].items():
        a = titik(G); h = len(a - titik(T.get(n, {}).get("garis", {})))
        if h: X[n] = f"{h} dari {len(a)} titik lembar dibuang atau digeser ({h / len(a):.1%})"
    if pr["batas"]["p95_persen"] > A["p95_persen"]: X["batas"] = f"p95_persen {pr['batas']['p95_persen']}, dari lembar {A['p95_persen']}"
    for n, x in X.items(): print(f"LEMBAR DIUBAH, wajib dilaporkan ke user: {n}: {x}. " + (f"Alasan: {alasan[n]}" if alasan.get(n) else f'BELUM LULUS: tulis "alasan": {{"{n}": "..."}} di proyek.json')); gagal += [] if alasan.get(n) else [f"lembar {n}"]
    return gagal


def ukur(pr):
    import cek_foto, trimesh
    B = {}; gagal = []; H = {"ukuran": {}, "foto": {}}; R = [u["resmi"] for u in pr["ukuran"] if u["resmi"]]
    if not R: sys.exit('isi "resmi" di proyek.json dulu: ukuran resmi adalah syarat lulus')
    def bagian(f):
        if f not in B: B[f] = muat({"model": f})
        return B[f]
    for u in pr["ukuran"]:
        P = bagian(u.get("model", pr["model"])); a = "XYZ".index(u["sumbu"]); V = [q.vertices[:, a] for n, q in P.items() if not n.startswith(tuple(u["tanpa"]))]; x = float(max(v.max() for v in V) - min(v.min() for v in V))
        if not u["resmi"]: print(f"{u['nama']:12s} {x:8.1f} mm, tanpa ukuran resmi"); continue
        e = x - u["resmi"]; ok = abs(e) <= u["resmi"] * pr["batas"]["ukuran_persen"] / 100; H["ukuran"][u["nama"]] = [round(x, 1), u["resmi"]]
        print(f"{u['nama']:12s} {x:8.1f} mm, resmi {u['resmi']}, selisih {e:+.1f} mm {'lulus' if ok else 'BELUM LULUS'}"); gagal += [] if ok else [u["nama"]]
    if not Path("titik.json").exists(): print("Belum bisa diukur ke foto: jalankan r3d kamera dulu"); return 1
    T = json.loads(Path("titik.json").read_text()); D = Path("render/cek"); D.mkdir(parents=True, exist_ok=True); M = {n: pr["foto"].get(n, {}).get("model", pr["model"]) for n in T}; stl = {}
    for i, f in enumerate(dict.fromkeys(M.values())): stl[f] = str(D / f"model{i or ''}.stl"); trimesh.util.concatenate(list(bagian(f).values())).export(stl[f])
    if x := [n for n, f in pr["foto"].items() if f.get("garis") and f["garis"] != T.get(n, {}).get("garis")]: print("PERINGATAN: garis di proyek.json berubah sesudah kamera, jalankan r3d kamera lagi:", ", ".join(x))
    if pr.get("asal") == "desain": gagal += lembar_utuh(pr, T)
    cek_foto.main("titik.json", None, str(D), {n: stl[f] for n, f in M.items()}); lim = {f: cek_foto.skala(pr, f, max(np.ptp(np.vstack([q.vertices for q in bagian(f).values()]), 0))) * pr["batas"]["p95_persen"] / 100 for f in stl}; print("\nbatas p95 per bagian " + (f"{x[0]:.1f} mm" if len(x := list(dict.fromkeys(round(v, 1) for v in lim.values()))) == 1 else ", ".join(f"{f} {v:.2f} mm" for f, v in lim.items())))
    for f in stl:
        S = np.vstack([q.triangles for q in bagian(f).values()])
        for n, q in bagian(f).items():
            if not n.startswith(tuple(pr.get("terbuka", [])) or ("\0",)) and (x := lubang(q, 2 * lim[f], S)): gagal.append(f"lubang {n}"); print(f"BERLUBANG: {n} di {f}, {len(x)} lubang, terbesar {max(x, key=lambda y: y[0])[0]:.1f} mm di sekitar {np.round(max(x, key=lambda y: y[0])[1]).astype(int).tolist()}")
        if "bentuk" not in pr.get("terbuka", []) and (x := bolong(list(bagian(f).values()), pr, f, lim[f], len(stl) == 1)): gagal.append(f"tembus {f}"); print(f"BERLUBANG: permukaan bentuk.py di sekitar {np.round(x[1]).astype(int).tolist()} tidak ada di {f}, model terdekat {x[0]:.1f} mm dari situ")
    for n in T:
        d = np.load(D / f"{n}.npz"); J = {k[8:]: np.abs(d[k]) for k in d.files if k.startswith("selisih_")}; a = np.concatenate(list(J.values())); buruk = [k for k, v in J.items() if np.percentile(v, 95) > lim[M[n]]]; per = pr["foto"].get(n, {}).get("peran", "acuan")
        H["foto"][n] = dict(peran=per, median=round(float(np.median(a)), 2), p95=round(float(np.percentile(a, 95)), 2), maks=round(float(a.max()), 2)); h = H["foto"][n]
        print(f"{n:14s} {per:6s} median {h['median']:6.2f}  p95 {h['p95']:6.2f}  maks {h['maks']:6.2f} mm  {'BELUM LULUS: ' + ', '.join(buruk) if buruk else 'lulus'}"); gagal += [n] if buruk else []
    if pr.get("asal") == "desain": print("Acuannya lembar desain: ini bukti sesuai desain, bukan bukti mirip benda nyata")
    elif not any(h["peran"] == "ujian" for h in H["foto"].values()): print('PERINGATAN: belum ada foto berperan "ujian"')
    pokok = lambda p: {b.replace("_", " ").split()[0] for n in T if H["foto"][n]["peran"] == p for b in T[n]["garis"]}
    if pokok("ujian") and (x := pokok("acuan") - pokok("ujian")): print("PERINGATAN: bagian yang tidak dikenai foto ujian:", ", ".join(sorted(x)))
    H["gagal"] = gagal; (D / "ringkas.json").write_text(json.dumps(H, indent=1)); return bool(gagal)


# ---------- render ----------
def jalankan_blender(skrip, j):
    r = subprocess.run([blender(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(SINI / skrip), "--", str(Path(j).resolve())], capture_output=True, text=True, errors="replace")
    if r.returncode: sys.exit("Blender gagal:\n" + (r.stdout + r.stderr)[-2500:])


def jalankan(M, mode, lebar, awalan, tunggu):
    """M = {file model: {nama: kamera dan file keluaran}}"""
    j = Path(f"render/.{awalan}.json")
    with gpu(tunggu) as w:
        t = time.time()
        for f, F in M.items():  # satu Blender per pose, bergantian
            j.write_text(json.dumps(dict(model=str(Path(f).resolve()), mode=mode, lebar=lebar, foto=F)))
            jalankan_blender("render.py", j)
    print(f"render {sum(map(len, M.values()))} gambar {time.time() - t:.1f} detik, menunggu GPU {w} detik", flush=True)


def render(pr, foto, mode, lebar, awalan, tunggu):
    K = json.loads(Path("kamera.json").read_text())["kamera"]; foto = foto or [n for n in K if K[n]["peran"] != "ujian"]
    if x := [n for n in foto if n not in K]: sys.exit(f"tidak ada di kamera.json: {x}. Yang ada: {list(K)}")
    Path("render").mkdir(exist_ok=True); M = {}
    for n in foto: M.setdefault(pr["foto"].get(n, {}).get("model", pr["model"]), {})[n] = dict(K[n], keluar=str(Path(f"render/{awalan}_{n}.png").resolve()))
    jalankan(M, mode, lebar, awalan, tunggu); return foto, K


def cek(pr, foto, zebra):
    foto, K = render(pr, foto, "zebra" if zebra else "cek", 1600, "zebra" if zebra else "cek", 120); I = []
    for n in foto:
        r = cv2.imread(f"render/{'zebra' if zebra else 'cek'}_{n}.png"); f = cv2.imread(K[n]["file"]); H, W = f.shape[:2]; U = np.array(list(pr["foto"][n]["titik"].values()) + [q for g in pr["foto"][n].get("garis", {}).values() for q in g], float)
        lo, hi = U.min(0), U.max(0); m = (hi - lo).max() * .15; x0, y0 = np.maximum(lo - m, 0).astype(int); x1, y1 = np.minimum(hi + m, [W, H]).astype(int); s = r.shape[1] / W
        a, b = f[y0:y1, x0:x1], r[int(y0 * s):int(y1 * s), int(x0 * s):int(x1 * s)]; h = int(950 * (y1 - y0) / (x1 - x0)); I.append(np.hstack([kotak(a, 950, h, n), kotak(cv2.resize(b, (a.shape[1], a.shape[0])), 950, h)]))
    o = "render/zebra.jpg" if zebra else "render/banding.jpg"; cv2.imwrite(o, np.vstack(I), [1, 88]); print(o)


def lihat(pr, a):
    zebra = "--zebra" in a; model = next((x for x in a if x.lower().endswith((".glb", ".stl"))), pr["model"]); S = [x for x in a if x not in ("--zebra", model)] or ["30,25", "-150,25", "0,89", "30,-35"]; F = {}
    try: F = {f"{i}": dict(sudut=[*map(float, s.split(",")), 1.][:3], keluar=str(Path(f"render/lihat_{i}.png").resolve())) for i, s in enumerate(S)}; assert all(len(s.split(",")) in (2, 3) and f["sudut"][2] > 0 for s, f in zip(S, F.values()))
    except (ValueError, AssertionError): sys.exit("sudut ditulis az,el atau az,el,zoom. az 0 = depan, 90 = sisi kanan (+X), 180 = belakang; el 90 = atas, -90 = bawah")
    Path("render").mkdir(exist_ok=True); jalankan({model: F}, "zebra" if zebra else "cek", 900, "lihat", 120); I = []
    for s, f in zip(S, F.values()): I.append(kotak(cv2.imread(f["keluar"]), 900, 675, s)); Path(f["keluar"]).unlink()
    tumpuk(I, min(2, len(I)), "render/lihat_zebra.jpg" if zebra else "render/lihat.jpg")


def warna(pr, foto):
    foto, K = render(pr, foto, "akhir", 480, "warna", 120); I = []
    for n in foto:
        f, r = cv2.imread(K[n]["file"]), cv2.imread(f"render/warna_{n}.png"); s = r.shape[1] / f.shape[1]
        for b, (x0, y0, x1, y1) in pr["foto"].get(n, {}).get("warna", {}).items():  # kamera sama, jadi kotak yang sama berlaku di render
            a, z = (np.median(g.reshape(-1, 3), 0) for g in (f[y0:y1, x0:x1], r[int(y0 * s):int(y1 * s) + 1, int(x0 * s):int(x1 * s) + 1])); La, Lz = (cv2.cvtColor(np.float32([[v / 255]]), cv2.COLOR_BGR2LAB)[0, 0] for v in (a, z)); d = Lz - La
            print(f"{n} {b}: foto #{''.join(f'{int(v):02x}' for v in a[::-1])}, render #{''.join(f'{int(v):02x}' for v in z[::-1])}, terang {d[0]:+.0f}, rona {np.hypot(d[1], d[2]):.0f} (merah {d[1]:+.0f}, kuning {d[2]:+.0f})")
            cv2.rectangle(f, (x0, y0), (x1, y1), (0, 0, 255), max(2, f.shape[1] // 400)); cv2.rectangle(r, (int(x0 * s), int(y0 * s)), (int(x1 * s), int(y1 * s)), (0, 0, 255), 1)
        h = 480 * r.shape[0] // r.shape[1]; I.append(np.hstack([kotak(f, 480, h, n), kotak(r, 480, h)]))
    cv2.imwrite("render/warna.jpg", np.vstack(I), [1, 90]); print("render/warna.jpg. Angka terang ikut dipengaruhi cahaya foto; pakai rona dan perbandingan antarbahan")


# ---------- makhluk ----------
PAKET_MAKHLUK = ["numpy", "scipy", "scikit-image", "pillow", "trimesh", "networkx", "xatlas", "fast-simplification"]


def makhluk(a):
    if not a or not Path(a[0]).is_file(): sys.exit("pakai: r3d makhluk <skrip.py> [argumen]. Cara menulis skripnya ada di makhluk.md")
    e = os.environ | {"PYTHONPATH": str(SINI), "PYTHONUTF8": "1"}; uv = ["uv", "run", "-q", "--no-project"]
    r = subprocess.run([*uv, "--with", "pyflakes", "python", "-m", "pyflakes", a[0]], env=e, capture_output=True, text=True, errors="replace")
    if x := [b for b in r.stdout.splitlines() if "undefined name" in b or "syntax" in b.lower()]: sys.exit("\n".join(x))  # salah ketik ketahuan sekarang, sebelum jala dihitung bermenit-menit
    return subprocess.run([*uv, *(x for p in PAKET_MAKHLUK for x in ("--with", p)), "python", *a], env=e).returncode


def potret(a):
    f = next((x for x in a if x.endswith(".json")), "render/adegan.json"); a = [x for x in a if x != f]; ang = [int(x) for x in a if x.isdigit()]; pilih = [n for x in a if not x.isdigit() for n in x.split(",")]
    if not Path(f).is_file(): sys.exit(f"{f} tidak ada. Tulis dulu dengan makhluk.foto.adegan()")
    J = json.loads(Path(f).read_text(encoding="utf-8")); F = J["foto"]
    if x := [n for n in pilih if n not in F]: sys.exit(f"tidak ada di {f}: {x}. Yang ada: {list(F)}")
    Path("render").mkdir(exist_ok=True); J["foto"] = {n: dict(F[n], keluar=str(Path(f"render/p_{n}.png").resolve())) for n in pilih or F}; J["persen"], J["sampel"] = (ang + [40, 48][len(ang):])[:2]; j = Path("render/.potret.json"); j.write_text(json.dumps(J), encoding="utf-8")
    with gpu(600) as w: t = time.time(); jalankan_blender("makhluk/adegan.py", j)
    print(f"render/p_*.png: {', '.join(J['foto'])}, {time.time() - t:.0f} detik, menunggu GPU {w} detik"); I = []
    for n, k in F.items():  # semua foto yang pernah dirender, supaya satu foto tidak menimpa sandingan yang lain
        if not k.get("acuan") or not Path(f"render/p_{n}.png").is_file(): continue
        r, q = cv2.imread(f"render/p_{n}.png"), cv2.imread(k["acuan"])
        if q is None: sys.exit(f"foto acuan tidak terbaca: {k['acuan']}")
        h = 900 * r.shape[0] // r.shape[1]; I.append(np.hstack([kotak(r, 900, h, n if n in J["foto"] else n + " (render lama)"), kotak(q, 900, h, Path(k["acuan"]).name)]))
    if I: cv2.imwrite("render/sanding.jpg", np.vstack(I), [1, 90]); print("render/sanding.jpg")


def akhir(pr, foto):
    foto, _ = render(pr, foto, "akhir", 1600, "akhir", 600); shutil.copy(f"render/akhir_{foto[0]}.png", "preview.png"); print("SELESAI", jam(time.time()), flush=True)


# ---------- pintu masuk ----------
def baru(folder, judul="", mode="hemat"):
    if mode not in ("hemat", "cepat"): sys.exit("mode harus hemat atau cepat")
    d = Path(folder); f = d / "proyek.json"
    if f.exists(): sys.exit(f"{f} sudah ada, tidak ditimpa")
    (d / "ref").mkdir(parents=True, exist_ok=True); (d / "render").mkdir(exist_ok=True); j = json.loads((SINI.parent / "template/proyek.json").read_text()); j["judul"] = judul or d.name; j["mode"] = mode
    f.write_text(json.dumps(j, indent=1, ensure_ascii=False)); global WAKTU; WAKTU = d / "waktu.jsonl"; tahap("referensi"); print(f"{f} siap, mode {mode}. Isi ukuran resmi dulu, lalu sumber foto.")


def main(a):
    if not a or a[0] not in ("baru", "unduh", "kisi", "jiplak", "kamera", "lembar", "ukur", "pas", "cek", "lihat", "warna", "akhir", "akhir-kerja", "coba", "tahap", "makhluk", "potret"): sys.exit(__doc__)
    p, a = a[0], a[1:]
    if p == "baru": return baru(*a)
    if p == "tahap": return tahap(*a)
    if not Path("proyek.json").exists(): sys.exit("proyek.json tidak ada. Pindah ke folder proyek, atau: r3d baru <folder>")
    pr = json.loads(Path("proyek.json").read_text())
    if p in OTOMATIS: tahap(OTOMATIS[p], True)
    if p == "akhir":  # proses terpisah, supaya AI bisa menulis laporan sambil menunggu
        Path("render").mkdir(exist_ok=True)
        with open("render/akhir.log", "w") as log: subprocess.Popen([*SAYA, "akhir-kerja", *a], stdout=log, stderr=log, stdin=subprocess.DEVNULL, **LEPAS)
        print("render akhir berjalan di latar belakang. Selesai kalau render/akhir.log berisi SELESAI"); return
    t = time.time(); kode = 1
    try:
        if p in ("kisi", "jiplak", "kamera"):  # proyek lama yang kameranya sudah jadi tidak disentuh
            K = Path("kamera.json"); lama = [k["file"] for k in json.loads(K.read_text())["kamera"].values()] if K.exists() else []
            for f in {x["file"] for x in pr["foto"].values()} | set(a[:1] if p == "kisi" else []): f in lama or ratakan(f)
        if p == "kamera": import kamera; kode = kamera.main(pr)
        elif p == "pas": import pas; kode = pas.main(pr, a)
        elif p == "makhluk": kode = makhluk(a)
        elif p == "potret": kode = potret(a)
        elif p == "lembar": import lembar; kode = lembar.main(pr, *a)
        else: kode = {"unduh": lambda: unduh(pr), "kisi": lambda: kisi(*a), "jiplak": lambda: jiplak(pr, *a), "coba": lambda: subprocess.run(["uv", "run", "-q", "--no-project", "--with", "playwright", "python", str(SINI / "uji_coba.py")]).returncode, "ukur": lambda: ukur(pr), "cek": lambda: cek(pr, [x for x in a if x != "--zebra"], "--zebra" in a), "lihat": lambda: lihat(pr, a), "warna": lambda: warna(pr, a), "akhir-kerja": lambda: akhir(pr, a)}[p]()
    finally: catat(alat=p.split("-")[0], mulai=jam(t), selesai=jam(time.time()), detik=round(time.time() - t, 1), antre_gpu=sum(ANTRE), t=round(t, 1), kode=int(bool(kode)))
    return int(bool(kode))


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
