"""Ukur selisih garis luar model dengan foto asli, dalam satuan model (mm).

uv run -q --with numpy --with scipy --with trimesh --with opencv-python-headless \
    python cek_foto.py titik.json model.stl folder_hasil

titik.json: {"nama": {"file": "referensi/atas.jpg", "titik": [[X, Y, Z, u, v], ...],
                      "garis": {"gagang kiri": [[u, v], ...]}}}
titik = patokan: posisi X, Y, Z di model dan piksel u, v di foto. Minimal 6 per foto, di luar bagian
        yang sedang diuji (kalau tidak, kesalahan bentuk ikut terserap ke posisi kamera).
garis = jiplakan garis luar benda di foto, per bagian. Skrip menggesernya ke tepi kontras terdekat.
Hasil: <nama>.png (hijau = foto, oranye = model) dan angka per bagian; + artinya model kegemukan."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import cv2
import numpy as np
import trimesh
from scipy.ndimage import gaussian_filter1d, map_coordinates, median_filter
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R


def proyeksi(c, P, tengah):
    q = R.from_rotvec(c[1:4]).apply(P) + c[4:7]
    return q[:, :2] / q[:, 2:] * np.exp(c[0]) + tengah, q[:, 2]


def kamera(T, tengah, ukuran, awal=None):
    """Cari fokus, arah, dan posisi kamera yang membuat patokan jatuh di pikselnya. awal = kamera dari r3d kamera, untuk menolak pose terbalik."""
    P, uv = T[:, :3], T[:, 3:]
    skala = np.ptp(uv, 0).max() / np.ptp(P, 0).max()
    f = 1.3 * ukuran; best = None
    def sisa(c):
        p, z = proyeksi(c, P, tengah)
        return np.r_[(p - uv).ravel(), 8 * (c[0] - np.log(f)), 1e3 * np.minimum(z - 1, 0)]
    for rot in R.create_group("O"):  # 24 arah awal, supaya tidak terjebak pose terbalik
        r = (R.from_euler("x", 25, degrees=True) * rot).as_rotvec()
        c = np.r_[np.log(f), r, 0, 0, f / skala]
        c[4:6] = ((uv - tengah).mean(0) / skala) - (R.from_rotvec(r).apply(P)).mean(0)[:2]
        try: h = least_squares(sisa, c, loss="soft_l1", f_scale=8, max_nfev=200)
        except ValueError: continue
        if awal is not None and pandang(h.x) @ pandang(awal) < .5: continue  # lebih dari 60 derajat: terbalik
        if best is None or h.cost < best.cost: best = h
    if best is None: best = least_squares(sisa, awal, loss="soft_l1", f_scale=8, max_nfev=200)
    p, z = proyeksi(best.x, P, tengah)
    return best.x, np.linalg.norm(p - uv, axis=1), np.exp(best.x[0]) / z.mean()


def skala(pr, model, besar):
    """Ukuran acuan batas p95 untuk satu model: ukuran terbesar model itu sendiri, tidak pernah lebih longgar dari ukuran terbesar proyek."""
    r = lambda p: [u["resmi"] for u in pr["ukuran"] if u["resmi"] and p(u)]; return min(max(r(lambda u: True)), max([float(besar), *r(lambda u: u.get("model", pr["model"]) == model)]))


def pandang(c): return R.from_rotvec(c[1:4]).as_matrix()[2]


def siluet(m, c, tengah, bentuk):
    S = np.zeros(bentuk, np.uint8); q = np.round(proyeksi(c, m.vertices, tengah)[0] * 8).astype(np.int32)
    for t in q[m.faces]: cv2.fillConvexPoly(S, t, 1, shift=3)
    return S


def lekatkan(abu, G, r=8):
    """Rapatkan jiplakan ke tepi kontras terkuat dalam jarak r piksel, tegak lurus garis."""
    G = np.array(G, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=1))]
    t = np.arange(0, s[-1], 6.); p = np.c_[np.interp(t, s, G[:, 0]), np.interp(t, s, G[:, 1])]
    p = np.c_[gaussian_filter1d(p[:, 0], 3, mode="nearest"), gaussian_filter1d(p[:, 1], 3, mode="nearest")]
    n = np.gradient(p, axis=0)[:, ::-1] * [1, -1]; n /= np.linalg.norm(n, axis=1)[:, None]
    o = np.arange(-r, r + 1); q = p[:, None] + n[:, None] * o[None, :, None]
    v = map_coordinates(abu, [q[..., 1], q[..., 0]], order=1, mode="nearest")
    g = abs(np.gradient(v, axis=1)) * np.exp(-(o / r) ** 2)
    return p + n * gaussian_filter1d(median_filter(o[g.argmax(1)].astype(float), 9), 2)[:, None]


def siap(d, dasar):
    """(foto, tengah, patokan, kamera, galat patokan px, piksel per mm, garis yang sudah dirapatkan). Dipakai juga oleh pas.py."""
    img = cv2.imread(str(dasar / d["file"])); h, w = img.shape[:2]; tengah = np.array([w / 2, h / 2])
    T = np.array(d["titik"], float)
    if "kamera" in d: c = np.array(d["kamera"]); q, z = proyeksi(c, T[:, :3], tengah); e, k = np.linalg.norm(q - T[:, 3:], axis=1), np.exp(c[0]) / z.mean()  # dari r3d lembar atau fokus bersama, sudah pasti
    else: c, e, k = kamera(T, tengah, max(h, w), d.get("awal"))
    abu = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (0, 0), 1.5).astype(float)
    abu = 255 * (abu / 255) ** .45  # cerahkan, supaya tepi gelap di dalam bayangan terbaca
    return img, tengah, T, c, e, k, {n: lekatkan(abu, g) for n, g in d["garis"].items()}


def nilai(nama, d, dasar, model, out):
    m = trimesh.load(model, force="mesh"); img, tengah, T, c, e, k, garis = siap(d, dasar); h, w = img.shape[:2]
    S = siluet(m, c, tengah, (h, w))
    K = np.vstack([q[:, 0] for q in cv2.findContours(S, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]]); pohon = cKDTree(K)
    hasil = [f"{nama}: patokan meleset {np.median(e)/k:.1f} (maks {e.max()/k:.1f}, titik ke-{e.argmax()})"]
    t = max(2, w // 500); J = {}
    img[S > 0] = (img[S > 0] * .8 + np.array([40, 120, 255]) * .2).astype(np.uint8)
    for x, y in K: cv2.circle(img, (int(x), int(y)), t // 2, (0, 130, 255), -1)
    for n, g in garis.items():
        i = np.clip(g.round().astype(int), 0, [w - 1, h - 1])
        j = pohon.query(g)[0] / k * np.where(S[i[:, 1], i[:, 0]] > 0, 1, -1)
        J[n] = j
        hasil.append(f"  {n}: rata2 {j.mean():+.2f}, |p95| {np.percentile(abs(j), 95):.2f}, tergemuk {j.max():+.1f} di {tuple(i[j.argmax()].tolist())}"
                     f", terkurus {j.min():+.1f} di {tuple(i[j.argmin()].tolist())}")
        cv2.polylines(img, [i.reshape(-1, 1, 2)], False, (90, 255, 60), t)
    np.savez(out / f"{nama}.npz", kamera=c, tengah=tengah, skala=k, **{"garis_" + n: g for n, g in garis.items()}, **{"selisih_" + n: j for n, j in J.items()})
    for (x, y), r in zip(proyeksi(c, T[:, :3], tengah)[0], T):
        cv2.circle(img, (int(r[3]), int(r[4])), 3 * t, (90, 255, 60), t); cv2.circle(img, (int(x), int(y)), t, (0, 0, 255), -1)
    cv2.imwrite(str(out / f"{nama}.png"), img)
    return "\n".join(hasil)


def main(js, model, out, lain={}):
    """lain = {nama foto: file model} untuk foto yang posenya beda."""
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    if out.resolve() in {(Path(js).parent / d["file"]).resolve().parent for d in json.loads(Path(js).read_text()).values()}:
        sys.exit("folder hasil sama dengan folder foto: foto asli bisa tertimpa")
    with ProcessPoolExecutor(4) as p:
        for h in [p.submit(nilai, n, d, Path(js).parent, lain.get(n, model), out) for n, d in json.loads(Path(js).read_text()).items()]:
            print(h.result())


if __name__ == "__main__": main(*sys.argv[1:4])
