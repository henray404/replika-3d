"""Alat fitting: seberapa jauh permukaan model dari garis luar di foto.

Sinar kamera lewat garis luar benda harus tepat menyinggung permukaannya, jadi jarak bertanda (SDF)
terkecil di sepanjang sinar itu harus nol. Negatif = model kegemukan, positif = kekurusan (satuan model).
Pakai <nama>.npz buatan cek_foto.py, lalu serahkan sisa_foto ke scipy.optimize.least_squares."""
import numpy as np
from scipy.spatial.transform import Rotation as R


def sinar(npz, pusat, jauh=60, n=81):
    """Titik sampel (garis luar x n x 3) di sekitar pusat(p) = titik bagian terdekat dari sinar."""
    d = np.load(npz); c = d["kamera"]; r = R.from_rotvec(c[1:4]).inv()
    uv = np.vstack([d[k][::3] for k in d.files if k.startswith("garis_")])
    a = np.c_[(uv - d["tengah"]) / np.exp(c[0]), np.ones(len(uv))]
    a = r.apply(a / np.linalg.norm(a, axis=1)[:, None]); o = -r.apply(c[4:7])
    # pilih pusat yang paling dekat dengan sinar (misalnya gagang kiri atau kanan)
    P = np.atleast_2d(np.array(pusat, float)); w = P[None] - o; t = np.einsum("pkj,pj->pk", w.repeat(len(a), 0), a)
    jarak = np.linalg.norm(o + t[..., None] * a[:, None] - P[None], axis=2)
    t0 = np.take_along_axis(t, jarak.argmin(1)[:, None], 1)
    return o + (t0 + np.linspace(-jauh, jauh, n))[..., None] * a[:, None]


def sisa_foto(sdf, T):
    return sdf(T[..., 0], T[..., 1], T[..., 2]).min(1)
