"""Bodi dan pelatuk stick PS4 sebagai medan jarak (SDF), ukuran dari referensi/dimensi.svg.
X = kanan, Y = depan (arah TV), Z = atas; Z = 0 di muka atas. Satuan mm.
Jalankan: uv run --with numpy --with scikit-image python bentuk.py"""
import numpy as np


def poli(px, py, P):  # jarak bertanda ke poligon 2D
    d = np.full(np.broadcast(px, py).shape, 1e9); s = np.ones_like(d)
    for (ax, ay), (bx, by) in zip(P, P[-1:] + P[:-1]):
        ex, ey, wx, wy = bx - ax, by - ay, px - ax, py - ay
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        a, b, c = py >= ay, py < by, ex * wy > ey * wx
        s = np.where((a & b & c) | (~a & ~b & ~c), -s, s)
    return s * np.sqrt(d)


def gab(a, b, k):  # gabung halus
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


def iris(a, b, k): return -gab(-a, -b, k)


def tabung(x, y, z, cx, cy, prof, r):  # benda putar, prof = [(radius, z)]
    return poli(np.hypot(x - cx, y - cy), z, prof) - r


DEK = [(36.5, -1), (40.5, -7), (42, -13), (40.5, -20), (33, -30.5), (24, -36), (12, -32), (-6, -22), (-10.8, -13), (-11.3, -3), (-9.5, -1)]
TELUR = [(0, -12.6), (5, -12.9), (8.6, -14.3), (10.8, -17), (11.4, -20), (11.2, -22.5), (10.4, -26), (8.6, -30), (6.2, -33.8), (3.4, -36.2), (0, -37)]
TELUR = TELUR + [(-x, z) for x, z in TELUR[-2:0:-1]]
L1 = [(43.8, -12.2), (47.2, -13.2), (47.9, -16.6), (46.6, -20.8), (45, -22), (28, -22), (28, -12.2)]
L2 = [(44.2, -22.7), (45.5, -24.4), (45.4, -26), (43.4, -29), (42.2, -33), (41.9, -37.2), (39.6, -37.2), (39.2, -34.6), (35, -33.4), (28, -30), (28, -22.7)]
XP = 46.6


def lengkung(P, n=3):  # haluskan sudut poligon (Chaikin)
    for _ in range(n):
        P = [q for (a, b), (c, d) in zip(P, P[1:] + P[:1]) for q in ((.75*a+.25*c, .75*b+.25*d), (.25*a+.75*c, .25*b+.75*d))]
    return P


# Bagian depan, difit ke foto (cocokkan.py): geser muka depan (y, z); bahu: geser y, z, x, tambah setengah lebar, tinggi, bulatan;
# pelatuk: skala lebar, tinggi atas, panjang bawah, penyempitan ujung, geser L1, geser L2, miring L2, geser x
DEPAN = np.array([4.128, -0.48, 4.145, 3.531, 1.679, -0.823, 5.785, -2.717, 0.888, 2.007, 1.202, 0.6, 1.846, 3.995, 1.5, 1.417])


def depan(q, n=0):  # titik awal dari gambar teknik + setelan q -> profil akhir
    dek = [(y + q[0] * (y > 30), z + q[1] * (y > 30)) for y, z in DEK]
    f = lambda z: np.clip((-20 - z) / 17, 0, 1)
    telur = [(x * q[8], -20 + (z + 20) * (q[9] if z > -20 else q[10])) for x, z in TELUR]
    l1 = [(y + q[12] * (y > 30), z if z < -20 else -20 + (z + 20) * q[9] + (z > -14)) for y, z in L1]
    l2 = [(y + (q[13] + q[14] * f(z)) * (y > 30), -20 + (z + 20) * (q[10] if z < -24 else 1)) for y, z in L2]
    # L2 dilihat dari depan: lidah tumpul yang menyempit ke bawah
    t = np.r_[0, .25, .5, .7, .82, .91, .97, 1]; w = 11.4 * q[8] * (1 - q[11] * t) * (1 - t ** 8) ** .5; bawah_l2 = -20 - 17 * q[10]
    sisi = [(a, -18 + (bawah_l2 + 18) * c) for a, c in zip(w, t)]
    lidah = lengkung([(-a, c) for a, c in sisi[::-1]] + [(sisi[0][0], -8), (-sisi[0][0], -8)][::-1] + sisi[:-1], 1)
    return lengkung(dek, 3 - n), lengkung(telur, 2 - n), lengkung(l1, 2 - n), lengkung(l2, 2 - n), XP + q[15], lidah


# Gagang: penampang elips membulat yang berubah mulus di sepanjang sumbu miring, difit ke foto (cocokkan.py).
# Tiap baris: geser samping, geser tegak, setengah lebar, setengah tebal, di S mm dari pangkal.
PANGKAL, SUMBU = np.array([51., 20, -15]), np.array([11., -52, -25]); SUMBU = SUMBU / np.linalg.norm(SUMBU)
SISI = np.cross(SUMBU, [0, 0, 1]); SISI = -SISI / np.linalg.norm(SISI); TEGAK = np.cross(SUMBU, SISI); TEGAK = TEGAK * np.sign(TEGAK[2])
S = np.array([0., 19, 38, 57])
GAGANG = np.array([-6.69, 7.41, 21.32, 10.0, -1.04, 3.48, 21.55, 16.82, 1.39, 3.69, 20.09, 17.78, 2.16, 3.21, 17.32, 17.57, 20.88, 2.29, 15.0, 10.0])  # ..., panjang ujung, pangkat penampang, 2 jari-jari pod tombol


HASIL = depan(DEPAN)


def pelatuk(a, y, z, i, D=None):  # i = 2 untuk L1, 3 untuk L2
    D = D or HASIL; return iris(poli(a - D[4], z, D[1 if i == 2 else 5]), poli(y, z, D[i]), 2.6)


def lagrange(t, V):  # kubik lewat 4 titik S
    return sum(V[i] * np.prod([(t - S[j]) / (S[i] - S[j]) for j in range(4) if j != i], axis=0) for i in range(4))


def mulus(t, V):  # sesudah titik terakhir diteruskan lurus, supaya sambungan ke ujung bulat tidak patah
    e = S[-1]; akhir = lagrange(e, V); miring = (akhir - lagrange(e - 1e-3, V)) / 1e-3
    return lagrange(np.minimum(t, e), V) + miring * np.maximum(t - e, 0)


def gagang(x, y, z, g):
    p = [q - o for q, o in zip((x, y, z), PANGKAL)]
    s, u, v = (sum(q * e for q, e in zip(p, E)) for E in (SUMBU, SISI, TEGAK))
    G = np.reshape(g[:16], (4, 4)); t = np.clip(s, 0, S[-1] + 1.2 * g[16]); cu, cv, a, b = (mulus(t, G[:, i]) for i in range(4)); a, b = np.maximum(a, 5), np.maximum(b, 5)
    n = g[17]; u, v = np.abs(u - cu) / a, np.abs(v - cv) / b
    r = (u ** n + v ** n + 1e-9) ** (1 / n)
    ujung = np.where(s > S[-1], (s - S[-1]) / g[16], np.maximum(-s, 0) / 14)
    return (np.sqrt(r * r + ujung ** 2) - 1) * np.minimum(a, b)


def bodi(x, y, z, g=None, q=None, D=None):
    g = GAGANG if g is None else g; q = DEPAN if q is None else q; D = D or HASIL
    a = np.sqrt(x * x + 0.01)
    dek = iris(poli(y, z + 0.0045 * np.minimum(a, 36) ** 2 * np.clip((-z - 12) / 20, 0, 1) * -1, D[0]) - 1, a - 40, 9)
    pod = tabung(a, y, z, 48.9, 20.4, [(0, -1.5), (16.9, -1.5), (g[18], -16), (g[19], -25), (9, -29), (0, -29)], 1.5)
    k = [np.abs(a - 47 - q[4]) - 8 - q[5], np.abs(y - 28 - q[2]) - 8.5, np.abs(z + 19 - q[3]) - 3.5 - q[6]]
    bahu = np.sqrt(sum(np.maximum(v, 0) ** 2 for v in k)) + np.minimum(np.maximum(np.maximum(k[0], k[1]), k[2]), 0) - 6.5 - q[7]
    gag = gagang(a, y, z, g)
    d = gab(gab(dek, pod, 5), bahu, 6)
    d = gab(d, gag, 13)
    d = iris(d, z, 1.4)  # muka atas rata
    rumah = tabung(a, y, z, 25.4, -1.2, [(0, 1.4), (11.6, 1.4), (14, -1.2), (16, -11), (13, -19), (0, -22)], 0.7)
    d = gab(d, rumah, 0.8)
    for i in (2, 3): d = iris(d, 0.35 - pelatuk(a, y, z, i, D), 0.8)
    return d


# garis sambungan cangkang, poligon (Y, Z) milik cangkang atas
SEKAT = lengkung([(60, -21.7), (60, 20), (-60, 20), (-60, 8), (-42, -13), (-37, -21.8), (-31, -31), (-27.5, -35.2), (-24, -36.8), (-19, -36.4), (-14, -34), (3, -27), (23, -23), (42, -21.7)], 2)
def kulit_atas(x, y, z): return iris(bodi(x, y, z), poli(y, z, SEKAT) + 0.12, 0.7)
def kulit_bawah(x, y, z): return iris(bodi(x, y, z), 0.12 - poli(y, z, SEKAT), 0.7)


def jala(f, lo, hi, h, nama):
    from skimage.measure import marching_cubes
    ax = [np.arange(l, u + h, h) for l, u in zip(lo, hi)]
    V = f(*np.meshgrid(*ax, indexing="ij", sparse=True)) + 1e-5
    v, t, _, _ = marching_cubes(V, 0.0, spacing=(h,) * 3)
    v += np.array(lo)
    # skimage: normal ke arah nilai turun, jadi balik supaya keluar
    A, B, C = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    if np.einsum("ij,ij->", A, np.cross(B, C)) < 0: t = t[:, ::-1]
    with open(nama, "w") as o:
        o.writelines("v %.4f %.4f %.4f\n" % tuple(p) for p in v)
        o.writelines("f %d %d %d\n" % tuple(p) for p in t + 1)
    print(nama, len(v), "titik", len(t), "segitiga", (v.max(0) - v.min(0)).round(1), v.min(0).round(1))


def atas(x, y):  # tinggi permukaan di (x, y)
    z = np.linspace(-45, 4, 9801)
    d = bodi(np.array([float(x)]), np.array([float(y)]), z)
    return float(z[np.where(d < 0)[0].max()])


def bawah(x, y):
    z = np.linspace(-62, 0, 12401)
    d = bodi(np.array([float(x)]), np.array([float(y)]), z)
    return float(z[np.where(d < 0)[0].min()])


def muka_l1(z):  # tepi depan tombol L1 di ketinggian z
    y = np.linspace(40, 60, 4001)
    return float(y[np.where(pelatuk(np.array([HASIL[4]]), y, np.array([float(z)]), 2) < 0)[0].max()])


def l1(x, y, z): return pelatuk(x, y, z, 2)
def l2(x, y, z): return pelatuk(x, y, z, 3)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    A, B = (-84.03, -54.03), (84, 54)
    tugas = [(bodi, (*A, -60.03), (*B, 3), 0.8, "bodi.obj"),  # batas Sculta: 200 ribu segitiga per file
             (kulit_atas, (*A, -42.03), (*B, 3), 0.62, "kulit_atas.obj"),
             (kulit_bawah, (*A, -60.03), (*B, -8), 0.62, "kulit_bawah.obj"),
             (l1, (30.03, 24.03, -54.03), (65, 56, -4), 0.45, "l1.obj"),
             (l2, (30.03, 24.03, -54.03), (65, 56, -4), 0.45, "l2.obj")]
    with ProcessPoolExecutor(3) as p:
        for h in [p.submit(jala, *t) for t in tugas]: h.result()
