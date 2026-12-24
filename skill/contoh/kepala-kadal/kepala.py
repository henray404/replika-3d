"""Contoh kecil jalur makhluk: kepala kadal 60 mm, moncong ke -Y, tanpa badan. Ini contoh memakai alatnya, jangan dipakai sebagai bentuk awal hewan lain.
r3d makhluk kepala.py <lingkungan.hdr> [api|es|tanpa] [kasar] [panel]     lalu: r3d potret [samping|mata|dekat] 60 64
kasar = jala jarang untuk tes. panel = jala rapat merata lalu model.glb bertekstur; jalankan terpisah, sesudah rendernya lulus."""
import sys, time
import numpy as np
from scipy.interpolate import PchipInterpolator
from makhluk import foto as F, kulit as K, organ as O

HDRI = sys.argv[1]; ELEMEN = next((x for x in ("api", "es") if x in sys.argv), None); KASAR = "kasar" in sys.argv; T0 = time.time(); KEPALA = 60.; B = "bagian/"
def catat(*a): print(f"{time.time() - T0:5.1f}s", *a, flush=True)


# ---------- bentuk ----------
Y = [-30.5, -29.5, -27, -20, -10, 0, 12, 24, 40, 75]
ATAS, BAWAH, LEBAR = (PchipInterpolator(Y, v) for v in ([-1.5, 1.2, 4., 7.2, 10.4, 13.6, 15.2, 14.6, 14.2, 15], [-2.5, -5., -7., -8.8, -10.2, -11.6, -13., -13.4, -12.6, -14], [.8, 3.2, 5.6, 7.6, 9.4, 11.6, 13.4, 12.8, 12.2, 14]))
MATA, RM = np.array([9.4, -4.5, 7.4]), 4.3; KE = K.sat(np.array([[-.22, -1, -.10], [-.30, 0, 1.]])); KE = np.array([KE[0], K.sat(KE[1] - (KE[1] @ KE[0]) * KE[0]), [0, 0, 0]]); KE[2] = np.cross(KE[1], KE[0]); KE[2] *= np.sign(KE[2][0])  # ke hidung, ke atas, ke luar
BIBIR = PchipInterpolator([-31, -26, -14, -2, 9], [-2.9, -3.4, -4.6, -4.4, -6.4])
gab = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
iris_ = lambda a, b, k: -gab(-a, -b, k)
def elips(P, c, r): q = (P - c) / r; k0 = np.linalg.norm(q, axis=1); return k0 * (k0 - 1) / np.maximum(np.linalg.norm(q / r, axis=1), 1e-6)
def tabung(P, a, b, r): a, b = np.array(a, float), np.array(b, float); d = b - a; return np.linalg.norm(P - a - np.clip((P - a) @ d / (d @ d), 0, 1)[:, None] * d, axis=1) - r
def celah(M): k, u = (M - MATA) @ KE[0], (M - MATA) @ KE[1]; return (np.sqrt((k / 3.3) ** 2 + ((u + .06 * k) / 2.25) ** 2) - 1) * 2.25


def f(P):
    M = P * [0, 1, 1] + np.c_[np.sqrt(P[:, 0] ** 2 + .04), 0 * P[:, :2]]; x, y, z = M.T; yc = np.clip(y, -30.4, 75); a, b, w = ATAS(yc), BAWAH(yc), LEBAR(yc); c, h = (a + b) / 2, (a - b) / 2
    r = ((np.abs(x) / w) ** 2.3 + (np.abs(z - c) / h) ** 2.3) ** (1 / 2.3); d = np.maximum((r - 1) * np.minimum(w, h), np.maximum(-30.4 - y, y - 62))
    d = gab(d, elips(M, [9.6, 13, -4.5], [5.2, 9.5, 6.5]), 3.)  # otot rahang
    d = gab(d, tabung(M, [6.5, -16, 8.2], [10.2, -1.5, 13.4], 1.2), 2.4); d = gab(d, tabung(M, [10.2, -1.5, 13.4], [11.4, 9, 12.2], 1.1), 2.2)  # alis
    d = iris_(d, 3.0 - np.linalg.norm(M - [10.6, -15.5, 3.6], axis=1), 2.2)  # cekung di depan mata
    d = gab(d, np.linalg.norm(M - MATA, axis=1) - RM - .75, 1.6); d = np.maximum(d, -np.maximum(celah(M), .8 - (M - MATA) @ KE[2]))  # kelopak dan bukaannya
    d = iris_(d, -elips(M, [4.6, -26.6, 1.9], [1.3, 1.25, .95]), .5); d = iris_(d, -elips(M, [14.4, 23, 1.5], [1.5, 2.6, 3.4]), 1.)  # hidung, telinga
    bibir = np.maximum(np.abs(z - BIBIR(np.clip(y, -31, 9))) - .22 * np.clip((9 - y) / 6, 0, 1), y - 9); d = np.where(y < 12, np.maximum(d, -np.maximum(bibir, -1.1 - d)), d)
    return d - .35 * np.exp(-((y - 33 - .4 * z) / 1.8) ** 2) * (z < 6) + .3 * np.exp(-((y - 36.5 - .4 * z) / 1.5) ** 2) * (z < 6)  # lipatan leher


def ukur(P):
    """Panjang sisik mm: pelat di moncong dan ubun-ubun, butir halus di kelopak dan leher."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; s = np.interp(y, [-30, -22, -8, 8, 24, 40], [1.5, 2.1, 1.9, 1.9, 1.35, 1.25]); s = s * np.interp(z - (ATAS(np.clip(y, -30, 60)) + BAWAH(np.clip(y, -30, 60))) / 2, [-10, 0, 8, 12], [.8, .85, 1.05, 1.3])
    d = np.linalg.norm(np.c_[x, y, z] - MATA, axis=1); s = s * np.interp(d, [RM + .8, RM + 1.8, RM + 5], [.38, .5, 1.]); pipi = np.exp(-(((np.c_[x, y, z] - [14, 13, -7]) / [6, 5, 4]) ** 2).sum(1)); return np.maximum(s * (1 + .9 * pipi), .35) * (1 + .22 * K.derau(P, 7., 3.))


# ---------- kamera ditetapkan sebelum jala ----------
FOTO = dict(samping=F.kamera((168, -104, 22), (0, 1, 0), fokus=(11, -8, 4), lensa=88, f=16, kunci=(-.55, .95, -.35)),
            mata=F.kamera((74, -44, 24), (9, -4, 6), fokus=(13.5, -5, 7.5), lensa=100, f=16, kunci=(-.5, .9, -.5)),
            dekat=F.kamera((92, 10, -4), (12, 17, -2), lensa=100, f=16, kunci=(-.8, .7, -.3)))
v0, t0 = K.simpanan("kepala", open(__file__, encoding="utf-8").read().split("# ---------- kamera")[0] + str(KASAR), lambda: K.jala_kasar(f, (-18, -32, -17), (18, 64, 18), .9 if KASAR else .5)); n0 = K.normal(v0, t0); catat("jala kasar", len(v0))
target = (lambda P: np.full(len(P), 1.2 if KASAR else .25)) if "panel" in sys.argv else F.rapat(FOTO.values(), 14 if KASAR else 1.4, kasar=2., permukaan=(v0, n0))  # panel dilihat dari semua sisi, jadi tidak boleh jarang di belakang
v, t = K.rapatkan(v0, t0, target); v = K.proyeksikan(f, v, .4, 1 if KASAR else 2); N = K.normal(v, t); catat("rapat", len(v))

# ---------- sisik ----------
yb = np.arange(-29, 8, 1.75); baris = [np.c_[LEBAR(yb) * .97, yb, BIBIR(yb) + s] for s in (1.15, -1.15)]; P0 = K.proyeksikan(f, np.vstack([b * [s, 1, 1] for b in baris for s in (1, -1)]), 3., 8); S0 = np.full(len(P0), 1.9)
P, S = K.sebar(v0, t0, ukur, awal=(P0, S0), rapat=.72); P = K.tertibkan(P, S, v0, n0, len(P0)); K.periksa_sisik(S, KEPALA); catat("sisik", len(P))
def tumbuh(P): return K.sat(np.c_[0 * P[:, 0], 0 * P[:, 0] + 1, -.25 - .5 * K.halus(-P[:, 2], 2, 10)])
sk = K.Sisik(P, S, tumbuh(P), lonjong=1.15); M = v * [0, 1, 1] + np.c_[np.abs(v[:, 0]), 0 * v[:, :2]]; cl = celah(M); luar = (M - MATA) @ KE[2]; dekat = np.linalg.norm(M - MATA, axis=1) < RM + 3; tepi = dekat * (luar > 0) * np.exp(-np.maximum(cl, 0) / .32)
bibir = np.exp(-((v[:, 2] - BIBIR(np.clip(v[:, 1], -31, 9))) / .30) ** 2) * (v[:, 1] < 9.3); hidung = np.exp(-np.maximum(elips(M, [4.6, -26.6, 1.9], [1.3, 1.25, .95]), 0) / .35); telinga = np.exp(-np.maximum(elips(M, [14.4, 23, 1.5], [1.5, 2.6, 3.4]) + .5, 0) / .4); lekuk = np.clip(np.maximum(np.maximum(bibir, hidung), .8 * telinga), 0, 1)
leher = K.halus(v[:, 1], 18, 30); H, A = K.tumbuhkan(v, N, sk, ukur, kuat=(1 - .85 * tepi) * (1 - .9 * lekuk), tumpuk=.35, retak=.7 * K.halus(ukur(v), 1.4, 2.2), lubang=.6 * K.halus(-v[:, 1], 14, 24), cembung=.07 + .13 * leher)
H = H + dekat * (luar > 0) * .11 * np.cos(2 * np.pi * cl / .85 + 1.2 * K.derau(v, 1.3)) * K.halus(cl, .3, .7) * K.halus(-cl, -2.6, -1.3) + leher * .18 * K.fbm(v * [1, 2.2, .8], 5.5, 3, 4.)  # kerut kelopak dan leher

# ---------- warna, elemen, organ ----------
PAL = dict(gelap="#2a2c22", tengah="#5b5a42", terang="#9a946f", perut="#a89d80", hangat="#7a5a38", bercak="#b59a55", alur="#15130e", aus="#b9b397"); perut = K.halus(-v[:, 2], 1, 11); warna, kasar = K.cat(v, N, A, PAL, perut); daerah = np.clip(K.halus(v[:, 1] - .7 * v[:, 2], -14, 26) * (1 - tepi) * (1 - .7 * dekat), 0, 1)
warna, kasar, lebih = K.elemen(ELEMEN, v, N, A, warna, kasar, kuat=.55, daerah=daerah); gelap = np.maximum(tepi * (cl < .5), .85 * lekuk); warna = K.campur(warna, K.lin("#17130f"), .85 * gelap); w = v + N * H[:, None]
K.simpan(B + "kulit.npz", w, t, warna=warna, kasar=np.clip(kasar + .05 * lekuk, 0, 1), basah=np.clip(.9 * tepi * (cl < .6) + .5 * hidung, 0, 1), sss=.12 + .08 * perut, alur=A["alur"], **lebih); part = [F.part("Kulit", B + "kulit.npz", "kulit")]; catat("kulit")
O.iris_tex(B + "iris.png", n=300 if KASAR else 1400, celah=(.20, .27), miring=.1); bola, kornea, air = [], [], []
for s in (1, -1):
    b, k = O.bola_mata(MATA * [s, 1, 1], KE * [s, 1, 1], RM, n=60 if KASAR else 150, m=80 if KASAR else 200); bola.append(b); kornea.append(k); a = np.linspace(0, 2 * np.pi, 200)[:-1]; kk, uu = 3.15 * np.cos(a), 2.1 * np.sin(a) - .19 * np.cos(a); gg = np.sqrt(np.maximum(RM ** 2 - kk ** 2 - uu ** 2, 0)); C = (MATA + np.stack([kk, uu, gg], 1) @ KE) * [s, 1, 1]; air.append(O.garis_air(C, .10 + .05 * np.sin(a * 3 + 1) * (np.sin(a) < 0)))
q = O.satukan(bola); K.simpan(B + "mata.npz", *q[:2], uv=q[2]["uv"]); q = O.satukan(kornea + air); K.simpan(B + "kornea.npz", *q[:2]); part += [F.part("Mata", B + "mata.npz", "mata", tekstur=B + "iris.png"), F.part("Kornea", B + "kornea.npz", "kornea")]
tv, tt, ta, butir = O.tanah(420, {"api": "arang", "es": "salju"}.get(ELEMEN, "tanah"), tengah=(0, 0, -16), n=120 if KASAR else 420); K.simpan(B + "tanah.npz", tv, tt, **ta); part.append(F.part("Tanah", B + "tanah.npz", "salju" if ELEMEN == "es" else "tanah"))
if ELEMEN: g = np.random.default_rng(2); Z = [O.pecahan((x, y, -18), (x + g.normal(0, 4), y + g.normal(0, 4), -18 + h), h * .32, benih=i, elemen=ELEMEN) for i, (x, y, h) in enumerate(((-30, 20, 17), (-44, -10, 12), (24, 44, 9), (-22, -34, 7)))]; q = O.satukan(Z); K.simpan(B + "pecahan.npz", *q[:2], **q[2]); part.append(F.part("Pecahan", B + "pecahan.npz", "es" if ELEMEN == "es" else "kulit", **({} if ELEMEN == "es" else dict(lapis=0.))))
F.adegan("render/adegan.json", part, FOTO, HDRI, kuat=.6, pajanan=.35, tabur=[dict(titik=butir[:300] if KASAR else butir, bahan="salju" if ELEMEN == "es" else "tanah", warna=dict(api=(.02, .018, .016), es=(.94, .97, 1.)).get(ELEMEN, (.16, .12, .08)))]); catat("adegan")

if "panel" in sys.argv:
    from makhluk import panggang as G
    vr, tr = G.ringankan(v0, t0, 3000 if KASAR else 40000); vr = G.tebalkan(vr, K.normal(vr, tr), w); part = G.panggang([dict(nama="Kulit", v=vr, t=tr, penuh=B + "kulit.npz", f=f)], 256 if KASAR else 2048)
    bm = O.satukan([O.bola_mata(MATA * [s, 1, 1], KE * [s, 1, 1], RM, n=24, m=32)[0] for s in (1, -1)]); G.glb([*part, G.polos("Mata", bm[0], bm[1], "#ffffff", .05, uv=bm[2]["uv"] * [1, -1] + [0, 1], tekstur=B + "iris.png")], "model.glb"); catat("panel")
