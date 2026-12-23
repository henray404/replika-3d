"""Fit gagang ke garis luar di foto (render/cek_v7/*.npz) dan ukuran resmi 161 x 57 x 100 mm. Mencetak GAGANG baru."""
import sys, time
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
import bentuk as b
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from pas_foto import sinar, sisa_foto

ACUAN = "render/cek_v9/"
P = [(s * x, y, z) for s in (-1, 1) for x, y, z in ((57, 5, -20), (60, -15, -30), (63, -33, -40), (47, 36, -18), (47, 40, -32))] + [(0, 40, -8)]
T = {n: sinar(f"{ACUAN}{n}.npz", P, n=51)[::3] for n in ("atas", "miring", "samping")}
r = np.arange(-60, 45, 3.)
Y, Z = np.meshgrid(r, np.arange(-58, 0, 3.)); X2, Z2 = np.meshgrid(np.arange(40, 84, 3.), np.arange(-58, 0, 3.)); X3, Y3 = np.meshgrid(np.arange(40, 84, 3.), r)
NG = len(b.GAGANG); awal = np.r_[b.GAGANG, b.DEPAN]; awal[NG + 11] = .3
def sisa(v, rinci=False):
    g, q = v[:NG], v[NG:]; D = b.depan(q, 1)
    def f(x, y, z):
        a = np.abs(x); return np.minimum(np.minimum(b.bodi(x, y, z, g, q, D), b.pelatuk(a, y, z, 2, D)), b.pelatuk(a, y, z, 3, D))
    foto = {n: sisa_foto(f, t) for n, t in T.items()}
    ukur = [f(np.full(Y.shape, 80.5), Y, Z).min(), f(X2, np.full(X2.shape, -51.), Z2).min(), f(X3, Y3, np.full(X3.shape, -57.)).min(), f(X2, np.full(X2.shape, 49.), Z2).min()]
    if rinci: return foto, ukur
    halus = np.diff(g[:16].reshape(4, 4), 2, axis=0).ravel() * .15
    return np.r_[np.concatenate([np.clip(w, -9, 9) / len(w) ** .5 * 6 for w in foto.values()]), np.array(ukur) * 1.5, halus, (v - awal) * TAHAN, (g[17] - 2.2) * 2]
lo = np.r_[np.tile([-9, -12, 11, 10], 4), 9, 1.7, 15, 10, -3, -3, -5, -6, -5, -5, -3, -3, .8, .7, .8, 0, -4, -4, -6, -4]
hi = np.r_[np.tile([9, 12, 24, 24], 4), 28, 2.9, 20, 19, 6, 6, 6, 8, 5, 6, 6, 3, 1.3, 2.2, 2.2, .6, 5, 5, 1.5, 4]
SK = np.r_[np.ones(16), 2, .2, 1, 1, np.ones(8), .1, .2, .2, .2, 1, 1, 1, 1]; TAHAN = .06 / SK
def jalan(mulai):
    return least_squares(sisa, np.clip(mulai, lo + 1e-3, hi - 1e-3), bounds=(lo, hi), x_scale=SK, loss="soft_l1", f_scale=1.0, diff_step=1e-3, max_nfev=45)
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); A = [awal.copy() for _ in range(3)]  # titik awal berbeda; kalau hasilnya sama, jawabannya stabil
    A[1][NG + 1] = 1; A[1][NG + 10] = 1.45; A[1][NG + 11] = .1; A[2][NG + 13] = 2; A[2][NG + 11] = .5; A[2][NG + 10] = 1
    with ProcessPoolExecutor(3) as p: H = sorted(p.map(jalan, A), key=lambda h: h.cost)
    print("cost", [round(h.cost, 2) for h in H], f"{time.time()-t0:.0f} s")
    for g, n in ((awal, "awal"), (H[0].x, "hasil")):
        foto, ukur = sisa(g, True)
        print(n, {k: f"rata2 {v.mean():+.2f} |p95| {np.percentile(abs(v), 95):.2f}" for k, v in foto.items()}, "ukuran", np.round(ukur, 2))
    for h in H[:2]: print("GAGANG =", np.round(h.x[:NG], 2).tolist(), "\nDEPAN =", np.round(h.x[NG:], 3).tolist())
