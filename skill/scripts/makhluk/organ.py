"""Organ dan benda di sekitar makhluk: gigi, cakar, tanduk, mata, selaput, pecahan es atau batu lava, tanah. mm.
Tiap fungsi mengembalikan (v, t, atribut per titik) yang bisa digabung dengan satukan() lalu ditulis dengan kulit.simpan(). Bahan yang cocok tertulis di docstring."""
import sys
import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates
from .kulit import campur, derau, fbm, halus, lin, punggung, sat


# ---------- jala ----------
def satukan(L):
    """Gabungkan [(v, t, atribut)]. Atribut yang tidak ada di sebagian potongan diisi nol."""
    N = {n: np.shape(a)[1:] for _, _, d in L for n, a in d.items()}; k = np.cumsum([0] + [len(v) for v, _, _ in L])
    return np.concatenate([v for v, _, _ in L]), np.concatenate([t + i for (_, t, _), i in zip(L, k)]), {n: np.concatenate([np.asarray(d.get(n, np.zeros((len(v), *b))), float) for v, _, d in L]) for n, b in N.items()}


def cincin(V, akhir=None):
    """V[cincin, sisi, 3] jadi jala tertutup dengan tutup di pangkal dan ujung."""
    m, n = V.shape[:2]; j = np.arange(n); k = (j + 1) % n; a = np.arange(m - 1)[:, None] * n + j; q = np.arange(m - 1)[:, None] * n + k; z = m * n; v = np.vstack([V.reshape(-1, 3), V[0].mean(0), V[-1].mean(0) if akhir is None else akhir])
    F = np.vstack([np.stack([a, q, q + n], -1).reshape(-1, 3), np.stack([a, q + n, a + n], -1).reshape(-1, 3), np.stack([k, j, 0 * j + z], -1), np.stack([(m - 1) * n + j, (m - 1) * n + k, 0 * j + z + 1], -1)])
    x = v[F] - v.mean(0); return v, F if np.einsum("ij,ij->", x[:, 0], np.cross(x[:, 1], x[:, 2])) > 0 else F[:, ::-1]


def petak(nu, nv): i = (np.arange(nu - 1)[:, None] * nv + np.arange(nv - 1)).ravel(); return np.vstack([np.stack([i, i + 1, i + nv + 1], 1), np.stack([i, i + nv + 1, i + nv], 1)])


def rangka(P, n, atas=(.3, .2, 1.), rapat=1.):
    """Kurva halus lewat titik P: letak relatif titik, q 0..1, titik tengah, arah maju, atas, samping."""
    P = np.array(P, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t /= t[-1]; q = np.linspace(0, 1, n) ** rapat; C = CubicSpline(t, P)(q); T = sat(np.gradient(C, axis=0)); e = np.array(atas, float); E = [sat(e - (e @ T[0]) * T[0])]
    for k in range(1, n): E.append(sat(E[-1] - (E[-1] @ T[k]) * T[k]))
    E = np.array(E); return t, q, C, T, E, np.cross(T, E)


def tumpul(q, aus): return np.sqrt(np.clip(1 - np.clip((q - 1 + aus) / aus, 0, 1) ** 2, 0, 1))  # ujung membulat sepanjang bagian aus


# ---------- gigi, cakar, tanduk: bahan "kulit" ----------
def gigi(P, r, benih=0, aus=.5, noda=.6, sisi=28, n=44, pipih=.82, pal=dict(pangkal="#7d6a49", tengah="#c9bd9b", ujung="#ddd6c2", noda="#4b3822")):
    """Satu gigi kerucut. aus 0..1 = tumpul dan sumbing di ujung, noda 0..1 = karang di gusi, garis kotor, dan retak rambut. r = jari-jari pangkal."""
    g = np.random.default_rng(benih); q0 = rangka(P, n, rapat=.85); q, C, E, B = q0[1], q0[2], q0[4], q0[5]; w = np.arange(sisi) * 2 * np.pi / sisi; G, W = np.repeat(q, sisi), np.tile(w, n)
    R = r * (1 - q ** 1.65 * (1 - .10 - .22 * aus)) ** .8 * tumpul(q, .05 + .10 * aus) * (1 + .12 * np.exp(-(q / .12) ** 2)); arah = E[:, None] * np.cos(w)[None, :, None] * pipih + B[:, None] * np.sin(w)[None, :, None]; Vq = (C[:, None] + arah * R[:, None, None]).reshape(-1, 3)
    X = np.c_[np.cos(W) * 2, np.sin(W) * 2, G * 1.2] + benih * 3.1; serat = punggung(X, .7, 3); sumbing = aus * halus(G, .72, .96) * halus(np.cos(W - g.uniform(0, 6.28)) + .5 * derau(X, .8, 5.), .35, .8); rt = halus(punggung(X * [1, 1, .35], 1.1, 2, 9.), .86, .97) * halus(-G, -.9, -.6)
    h = np.repeat(R, sisi) * (.045 * (serat - .5) + .05 * derau(X, 1.6, 3.) - .30 * sumbing - .035 * rt * noda + .07 * noda * halus(-G, -.24, -.08) * halus(derau(X, .9, 7.), -.2, .5)); v, F = cincin((Vq + arah.reshape(-1, 3) * h[:, None]).reshape(n, sisi, 3)); i = np.r_[np.arange(n * sisi), 0, n * sisi - 1]; Q, X, rt, sumbing = G[i], X[i], rt[i], sumbing[i]
    c = campur(lin(pal["pangkal"]), lin(pal["tengah"]), halus(Q + .10 * derau(X, 1.2, 2.), .02, .4)); c = campur(c, lin(pal["ujung"]), halus(Q + .08 * derau(X, 1., 4.), .4, .95)); c = c * (g.uniform(.72, 1.06) * (1 + .16 * fbm(X, .9, 3)))[:, None]
    k = np.clip(halus(-Q + .16 * fbm(X, .8, 3, 11.), -.30, -.04) + .55 * halus(derau(X * [1, 1, .22], .55, 13.), .25, .7) * (1 - .6 * Q) + .8 * rt, 0, 1); c = campur(c, lin(pal["noda"]), noda * .85 * k); c = campur(c, lin("#e9e4d6"), .5 * sumbing)
    return v, F, dict(warna=np.clip(c, 0, 1), kasar=np.clip(.22 + .34 * noda * k + .12 * derau(X, .7, 6.) + .2 * sumbing, .12, .8), basah=.55 * (1 - .5 * Q) * (1 - .6 * k), sss=.22 * (1 - .5 * k))


def deret_gigi(garis, turun, luar, n, panjang, kepala, benih=0, batas=.07, tegak=.18, gusi=None, **k):
    """Sebaris gigi sepanjang garis gusi [m, 3], dari depan ke belakang. panjang = yang terbesar; kepala = panjang kepala mm.
    Panjang dibatasi 7% kepala (kaiman kira-kira 6%), ukurannya bercampur, ada yang tanggal, baru tumbuh, miring, dan patah. turun, luar = arah satuan, satu atau per titik garis.
    gusi = SDF badan f(P). Isi selalu: tiap gigi digeser sepanjang turun sampai pangkalnya tertanam. Tanpa itu garis yang meleset sedikit membuat gigi melayang atau tenggelam. noda dan aus diisi sendiri, jangan dikirim lagi."""
    if panjang > batas * kepala: print(f"gigi {panjang:.1f} mm dipotong jadi {batas * kepala:.1f} mm ({batas:.0%} panjang kepala)", file=sys.stderr); panjang = batas * kepala
    g = np.random.default_rng(benih); L = []; garis = np.asarray(garis, float); turun, luar = (np.broadcast_to(np.asarray(a, float), garis.shape) for a in (turun, luar)); s = np.linspace(.01, .99, n) + g.normal(0, .22 / n, n); x = np.linspace(0, 1, len(garis)); di = lambda A, q: np.array([np.interp(q, x, A[:, j]) for j in range(3)]); maju = sat(np.gradient(garis, axis=0)); geser = np.linspace(-.12, .12, 97) * kepala; lepas = 0
    for i, q in enumerate(np.clip(s, 0, 1)):
        nasib = g.random()
        if nasib < .07: continue
        l = panjang * np.clip(.30 + .55 * np.abs(np.sin(i * 1.9 + benih)) ** 1.5 * (1 - .5 * q) + g.normal(0, .10), .20, 1.) * (g.uniform(.3, .55) if nasib < .20 else 1); r = l * g.uniform(.17, .23) + .02 * panjang; p, d, o, m = di(garis, q), sat(di(turun, q)), sat(di(luar, q)), di(maju, q); mr = g.normal(0, .09)
        if gusi is not None:  # perpotongan terdekat dengan permukaan gusi, dilihat dari luar ke akar
            h = np.asarray(gusi(p - d * geser[:, None])) < -.5 * r; j = np.flatnonzero(~h[:-1] & h[1:]) + 1
            if not len(j): lepas += 1; continue
            p = p - d * geser[j[np.abs(geser[j]).argmin()]]
        L.append(gigi([p - d * .25 * l, p + d * .45 * l + o * (tegak * .6 + mr) * l, p + d * l + o * tegak * .5 * l + m * (.16 + g.normal(0, .07)) * l], r, benih=benih * 100 + i, aus=np.clip(g.normal(.5, .25), .1, 1), noda=np.clip(g.normal(.6, .2), .15, 1), **k))
    if lepas: print(f"{lepas} gigi dibuang: tidak ada gusi dalam {.12 * kepala:.1f} mm dari garisnya, periksa garis dan arah turun", file=sys.stderr)
    if not L: raise ValueError("tidak ada gigi yang mengenai gusi")
    return satukan(L)


def cakar(P, r, benih=0, aus=.5, sisi=44, n=90, pipih=.72, pal=dict(pangkal="#241d18", tengah="#3b322a", ujung="#6d6152", debu="#7a6a55")):
    """Cakar keratin: penampang gepeng dengan alur di bawah, lapisan memanjang, goresan silang, ujung aus, tanah di pangkal. r = [pangkal, ..., dekat ujung] mm."""
    t, q, C, T, E, B = rangka(P, n, rapat=.9); w = np.arange(sisi) * 2 * np.pi / sisi; R = PchipInterpolator(np.linspace(0, 1, len(r) + 1), [*r, r[-1] * (.18 + .30 * aus)])(q) * tumpul(q, .04 + .08 * aus); G, W = np.repeat(q, sisi), np.tile(w, n); bawah = np.exp(-((np.abs(np.angle(np.exp(1j * (w - np.pi)))) / .5) ** 2))
    arah = E[:, None] * (np.cos(w) * (1 - .30 * bawah))[None, :, None] + B[:, None] * (np.sin(w) * pipih)[None, :, None]; Vq = (C[:, None] + arah * R[:, None, None]).reshape(-1, 3); X = np.c_[np.cos(W) * 3, np.sin(W) * 3, G * 1.5] + benih * 2.7; lapis = punggung(X, .62, 4); g = np.random.default_rng(benih)
    gores = np.zeros(len(G))
    for _ in range(26): a, b, s, l = g.uniform(0, 6.28), g.uniform(.15, .95), g.normal(0, .5), g.uniform(.03, .13); d = np.angle(np.exp(1j * (W - a))); u = (G - b) - s * d * .12; gores = np.maximum(gores, np.exp(-(u / .0045) ** 2) * (np.abs(d) < l * 6) * g.uniform(.4, 1))
    pecah = halus(punggung(X * [1, 1, .4], 1.3, 3, 8.), .84, .97) * halus(G, .1, .5); h = np.repeat(R, sisi) * (.065 * (lapis - .5) + .05 * fbm(X, 1.4, 3, 2.) - .045 * gores - .07 * pecah); v, F = cincin((Vq + arah.reshape(-1, 3) * h[:, None]).reshape(n, sisi, 3)); i = np.r_[np.arange(n * sisi), 0, n * sisi - 1]; Q, X, lapis, gores, pecah = (a[i] for a in (G, X, lapis, gores, pecah))
    c = campur(lin(pal["pangkal"]), lin(pal["tengah"]), np.clip(.2 + .5 * Q + .7 * (lapis - .5), 0, 1)); c = campur(c, lin(pal["ujung"]), halus(Q + .16 * fbm(X, .9, 3, 4.), .55, 1.05)); c = campur(c, lin("#8f8474"), .45 * gores); c = c * (1 - .6 * pecah)[:, None]; debu = halus(-Q + .25 * fbm(X, .8, 4, 6.), -.42, .02); c = campur(c, lin(pal["debu"]), .55 * debu)
    return v, F, dict(warna=np.clip(c, 0, 1), kasar=np.clip(.40 + .25 * (lapis - .5) + .18 * derau(X, .8, 3.) + .22 * gores + .30 * debu + .15 * halus(Q, .8, 1), .2, .9), basah=0 * Q, sss=.05 + 0 * Q)


def tanduk(P, r, benih=0, sisi=56, n=170, pal=dict(pangkal="#2a2521", tengah="#544a40", ujung="#8d8069"), cincin_=22, bening=0., mulai=.5):
    """Tanduk keratin bercincin tumbuh; jarak dan dalamnya cincin tidak rata. P = titik dari pangkal ke ujung, r = jari-jari di tiap titik kecuali yang terakhir, jadi satu lebih pendek daripada P (ujungnya dihitung sendiri). bening > 0 = ujungnya tembus cahaya mulai dari letak "mulai"."""
    t, q, C, T, E, B = rangka(P, n); w = np.arange(sisi) * 2 * np.pi / sisi; R = PchipInterpolator(t, [*r, .12 * r[-1]])(q); G, W = np.repeat(q, sisi), np.tile(w, n); arah = E[:, None] * np.cos(w)[None, :, None] + B[:, None] * np.sin(w)[None, :, None]; Vq = (C[:, None] + arah * R[:, None, None]).reshape(-1, 3); k = r[0]
    a = np.random.default_rng(benih); m = int(cincin_); s = np.r_[0, np.cumsum(a.uniform(.4, 1.6, m))]; u = np.interp(G, s / s[-1], np.arange(m + 1)) + .35 * derau(Vq, k, benih * 2.)
    dalam = a.uniform(.25, 1., m + 3)[np.clip(np.round(u).astype(int) + 1, 0, m + 2)] * (1 - .7 * halus(derau(np.c_[np.cos(W), np.sin(W), G * m * .35 + benih], .9, 4.), -.1, .5)); gel = 1 - dalam * (1 - (1 - np.abs((u % 1) * 2 - 1)) ** .6)  # alur di bilangan bulat, sebagian hanya separuh lingkar
    serat = punggung(np.c_[np.cos(W) * 3, np.sin(W) * 3, G * 4 + benih], .55, 3); h = (.055 * gel * (1 - .75 * G) + .05 * (serat - .5) + .06 * fbm(Vq, .6 * k, 3, benih * 1.)) * np.repeat(R, sisi)
    v, F = cincin((Vq + arah.reshape(-1, 3) * h[:, None]).reshape(n, sisi, 3)); G, serat, gel = np.r_[G, 0, 1], np.r_[serat, .5, .5], np.r_[gel, .5, .5]; m = halus(G + .10 * fbm(v, 1.2 * k, 3, benih * 1.3), mulai - .28, mulai + .3)
    c = campur(lin(pal["pangkal"]), lin(pal["tengah"]), np.clip(.2 + .5 * G + .45 * (serat - .5), 0, 1)) * (.62 + .5 * gel)[:, None]; return v, F, dict(warna=campur(c, lin(pal["ujung"]), m), kasar=.46 - .22 * m * (bening > 0) + .1 * (1 - gel), basah=0 * G, sss=.05 + .25 * m * (bening > 0), bening=bening * m)


# ---------- mata: bahan "mata" (tekstur iris) dan "kornea" ----------
def bola_mata(pusat, sumbu, R, iris=1.0, cekung=.16, n=150, m=200):
    """Bola mata di balik kornea. sumbu = (ke hidung, ke atas, ke luar), satuan. Hasil: (bola, kornea); bola punya uv dengan iris di tengah."""
    s = np.array(sumbu, float); th = np.linspace(0, np.pi * .62, n); ph = np.arange(m) * 2 * np.pi / m; O = []
    for kornea in (False, True):
        r = R * (1. if kornea else .955); z, p = r * np.cos(th), r * np.sin(th)
        if kornea: z = z + R * .035 * halus(-th, -iris * 1.05, -.1)
        else: k = 1 - halus(th, iris - .10, iris + .02); z = z - k * (z - R * .955 * np.cos(iris) - R * cekung * .25 * (th / iris) ** 2 * k) * .72
        v = np.stack([p[:, None] * np.cos(ph), p[:, None] * np.sin(ph), z[:, None] * np.ones(m)], -1).reshape(-1, 3) @ s + pusat; j = np.arange(m); a = np.arange(n - 1)[:, None] * m + j; b = np.arange(n - 1)[:, None] * m + (j + 1) % m; F = np.vstack([np.stack([a, a + m, b + m], -1).reshape(-1, 3), np.stack([a, b + m, b], -1).reshape(-1, 3)])
        v = v[m - 1:]; F = np.maximum(F - (m - 1), 0); F = F[F[:, 0] != F[:, 2]]  # satu titik di kutub: titik kembar bernormal nol dan terlihat sebagai bintik hitam
        q = (th / iris * .42)[:, None]; O.append((v, F if np.linalg.det(s) > 0 else F[:, ::-1], {} if kornea else dict(uv=np.stack([.5 + q * np.cos(ph), .5 + q * np.sin(ph)], -1).reshape(-1, 2)[m - 1:])))
    return O


def iris_tex(ke, n=1400, benih=8, celah=(.05, .80), miring=0., bintik=.2, pal=dict(luar="#4a3214", tengah="#a8762c", dalam="#e2c27a", urat="#1c1208", emas="#c9973f", putih="#5d5048")):
    """Tekstur iris reptil: serat, urat, bintik, lingkar gelap, pupil. celah = (setengah lebar, setengah tinggi) pupil terhadap jari-jari iris; sama besar = pupil bulat. bintik di atas kira-kira 0.4 menjadi pola cacing."""
    y, x = np.mgrid[:n, :n] / (n - 1.) * 2 - 1; y = -y; x, y = x * np.cos(miring) - y * np.sin(miring), x * np.sin(miring) + y * np.cos(miring); r = np.hypot(x, y) / .84; a = np.arctan2(y, x); im = lambda q: q.reshape(n, n); K = lambda f, g, s: np.stack([np.cos(a) * f, np.sin(a) * f, r * g + s], -1).reshape(-1, 3); W = np.stack([x, y, 0 * x], -1).reshape(-1, 3) * 10
    serat = im(punggung(K(6., 1.1, benih), .62, 4)); jurai = im(fbm(K(3., 2.4, benih + 3), 1.1, 4)); urat = im(punggung(W + .5 * np.stack([derau(W, 1.1, 2.), derau(W, 1.1, 5.), 0 * W[:, 0]], 1), 1.7, 3, 4.)); bt = im(punggung(W, .30, 3, 9.)) + .6 * im(fbm(W, .55, 4, 6.))
    c = campur(lin(pal["luar"]), lin(pal["tengah"]), halus(1 - r + .22 * jurai, .05, .5)); c = campur(c, lin(pal["dalam"]), np.clip(halus(1 - r + .25 * jurai, .35, .85) * .8 + .5 * (serat - .55), 0, 1)); c = campur(c * (.55 + .3 * serat)[..., None], lin(pal["dalam"]), bintik * halus(bt, .44, .80) * (.55 + .45 * halus(r, .1, .5))); c = c * (1 - .72 * halus(-bt, -.42, -.1) * bintik)[..., None]
    lb = celah[0] * np.sqrt(np.clip(1 - (y / .84 / celah[1]) ** 2, 0, 1)); jarak = np.where(np.abs(y) / .84 < celah[1], np.abs(x) / .84 - lb * (1 + .08 * np.sin(y * 34 + 2 * np.sin(y * 11)) * (celah[0] < .5 * celah[1])), 1.)
    c = campur(c, lin(pal["emas"]), .55 * np.exp(-np.maximum(jarak, 0) / .10)); c = campur(c, lin(pal["urat"]), .75 * halus(urat, .74, .96) * halus(r, .12, .4)); c = c * (.8 + .3 * serat)[..., None]; c = campur(c, lin(pal["urat"]) * .5, halus(r, .80, .98) * .92); c = campur(c, lin(pal["putih"]) * (.7 + .5 * jurai)[..., None], halus(r, .99, 1.05)) * halus(jarak, .0, .022)[..., None]
    c = np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, 1) ** (1 / 2.4) - .055); Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(ke)


def garis_air(C, r, sisi=10):
    """Garis air mata: tabung tipis sepanjang kurva melingkar C di tepi kelopak. Bahan "kornea". r angka atau per titik, buat tidak rata."""
    C = np.asarray(C, float); n = len(C); T = sat(np.roll(C, -1, 0) - np.roll(C, 1, 0)); e = sat(np.cross(T, C - C.mean(0))); k = np.cross(T, e); w = np.arange(sisi) * 2 * np.pi / sisi; V = C[:, None] + (e[:, None] * np.cos(w)[None, :, None] + k[:, None] * np.sin(w)[None, :, None]) * np.broadcast_to(r, n)[:, None, None]
    i = np.arange(n)[:, None] * sisi; j = (np.arange(n)[:, None] + 1) % n * sisi; a, b = np.arange(sisi), (np.arange(sisi) + 1) % sisi; return V.reshape(-1, 3), np.vstack([np.stack([i + a, i + b, j + b], -1).reshape(-1, 3), np.stack([i + a, j + b, j + a], -1).reshape(-1, 3)]), {}


# ---------- pecahan es (bahan "es") atau batu lava (bahan "kulit") ----------
def pecahan(a, u, r, benih=0, elemen="es", sisi=5, pipih=1., badan=.4, benam=.38, atas=(1., .1, .2), n=70, m=60, tumpul_=.05):
    """Pecahan alam dari a (pangkal) ke u (ujung): bidang patah tidak sama besar, rusuk tumpul, ujung sumbing. "es": atribut beku, tipis dan tidak rata, supaya intinya tetap bening. "api": arang dengan retakan membara."""
    g = np.random.default_rng(benih); a, u = np.array(a, float), np.array(u, float); d = sat(u - a); L = np.linalg.norm(u - a); e = np.array(atas, float); e = sat(e - (e @ d) * d); k = np.cross(d, e); w = np.arange(m) * 2 * np.pi / m; s = np.r_[np.linspace(-benam, .92, n - 10), np.linspace(.93, 1, 10)]
    ph = np.arange(sisi) * 2 * np.pi / sisi + g.uniform(-.42, .42, sisi); mul = np.clip(badan + g.uniform(-.38, .3, sisi), .02, .85); dp = g.uniform(.72, 1.08, sisi); mir = g.uniform(-.16, .12, sisi); ofs = g.uniform(-.22, .22, 2)
    D = np.stack([r * dp[i] * np.where(s < mul[i], 1 + mir[i] * s / mul[i], (1 + mir[i]) * np.clip((1 - s) / (1 - mul[i]), 0, 1) ** g.uniform(.8, 1.05)) + r * .035 for i in range(sisi)], 1); X = D[:, None] / np.clip(np.cos(w[:, None] - ph[None]), .08, 1)[None]; kk = tumpul_ * r + 1e-3; mn = X.min(-1, keepdims=True)
    R = np.clip(mn[..., 0] - kk * np.log(np.exp(-(X - mn) / kk).sum(-1)), .012 * r, 2 * r) * (1 - .72 * np.clip(-s / benam, 0, 1) ** 1.3)[:, None]; rad = e * np.cos(w)[:, None] + k * np.sin(w)[:, None]
    P = a + d * (s * L)[:, None, None] + (e * np.cos(w)[:, None] * pipih + k * np.sin(w)[:, None])[None] * R[..., None] + (e * ofs[0] + k * ofs[1]) * (np.clip(s, 0, 1) ** 1.4 * r)[:, None, None]; Q = P.reshape(-1, 3); G = np.repeat(np.clip(s, 0, 1), m)
    z = .035 * fbm(Q, r * 1.1, 3, benih * .7) - .10 * halus(derau(Q, r * .8, benih * 1.1), .35, .75) + .012 * derau(Q, r * .16, benih); lekah = 0 * G
    if elemen == "api": lekah = halus(punggung(Q, r * 1.3, 4, benih * .5), .80, .95); z = z + .07 * fbm(Q, r * .35, 4, 3.) - .10 * lekah
    v, F = cincin((Q + np.tile(rad, (n, 1)) * (z * r)[:, None] * halus(1 - G, 0, .1)[:, None]).reshape(P.shape)); G, lekah = np.r_[G, 0, 1], np.r_[lekah, 0, 0]
    if elemen == "es": return v, F, dict(beku=np.clip(.85 * (1 - halus(G + .34 * fbm(v, r * .8, 6, benih * .3), .0, .30)) ** 1.5 + .30 * halus(fbm(v, r * .35, 5, benih * .9), .35, .9), 0, 1))
    if elemen != "api": raise ValueError('elemen pecahan harus "es" atau "api"')
    bara = lekah * halus(fbm(v, r * 1.1, 3, benih * .4) - .5 * G, -.6, .3) * (.55 + .5 * halus(derau(v, r * .4, 6.), -.5, .5)); abu = halus(fbm(v, r * .3, 4, 8.), .25, .8) * (1 - halus(bara, .02, .2)); c = campur(lin("#1a1614") * (1 + .5 * fbm(v, r * .5, 4))[:, None], lin("#6b635c"), .5 * abu)
    return v, F, dict(warna=np.clip(c, 0, 1), kasar=np.clip(.72 + .15 * derau(v, r * .3), .4, .95), suhu=np.clip(bara, 0, 1), basah=0 * G, sss=0 * G)


def isi_es(a, u, r, benih=0, retak=7, gelembung=30):
    """Yang membuat es terbaca bening: bidang retak melengkung (bahan "retak") dan gelembung [x, y, z, jari-jari] untuk "tabur"."""
    g = np.random.default_rng(benih + 900); a, u = np.array(a, float), np.array(u, float); d = u - a; R, B = [], []; m = 26
    for i in range(retak):
        s = g.uniform(.03, .7) ** 1.2; k = sat(g.normal(size=3)); x = sat(np.cross(k, g.normal(size=3))); y = np.cross(k, x); q = r * (1 - .75 * s) * (g.uniform(.45, .72) if i < retak // 2 else g.uniform(.12, .35)); th = np.arange(m) * 2 * np.pi / m; rr = np.linspace(.05, 1, 9); tepi = 1 + .4 * np.interp(th, np.linspace(0, 2 * np.pi, 9), g.uniform(-1, .6, 9), period=2 * np.pi)
        Q = (a + d * s + (x * g.normal() + y * g.normal()) * .1 * r + q * (rr[:, None] * tepi)[..., None] * (x * np.cos(th)[:, None] + y * np.sin(th)[:, None] * g.uniform(.4, .9))[None]).reshape(-1, 3); Q = Q + k * (.35 * q * fbm(Q, q * 1.2, 3, benih + i))[:, None]
        p = np.arange(8)[:, None] * m; i0, i1 = p + np.arange(m), p + (np.arange(m) + 1) % m; R.append((Q, np.vstack([np.stack([i0, i1, i1 + m], -1).reshape(-1, 3), np.stack([i0, i1 + m, i0 + m], -1).reshape(-1, 3)]), {}))
    kol = sat(g.normal(size=3)) * r * .25  # gelembung berkumpul dalam lajur, seperti udara yang terjebak
    for _ in range(gelembung): s = g.beta(1.3, 2.2) * .7; B.append([*(a + d * s + kol * (1 - s) + g.normal(size=3) * r * .12 * (1 - s)), r * float(np.clip(g.lognormal(-4.2, .6), .006, .05))])
    return *satukan(R), [list(map(float, b)) for b in B]


# ---------- selaput sayap, jengger, sirip: bahan "selaput" ----------
def urat_peta(n, benih, dari_tepi=9, tengah=3):
    """Peta urat bercabang di petak satuan: u antar dua tulang, v dari pangkal ke tepi. Hasil: (tajam, kabur)."""
    from PIL import ImageDraw
    g = np.random.default_rng(benih); L = Image.new("L", (n, n), 0); d = ImageDraw.Draw(L)
    def urat(u, q, au, w, sisa):
        while sisa > 0 and 0 <= u <= 1 and q < 1.02:
            u2, q2 = u + au * .010 / (.25 + q), q + .0125; d.line([u * n, q * n, u2 * n, q2 * n], fill=int(min(255, 60 + 50 * w)), width=max(1, round(w * n / 512))); u, q = u2, q2; au = au * .985 + g.normal() * .13; sisa -= 1
            if w > .55 and g.random() < .11: urat(u, q, au + g.choice([-1, 1]) * g.uniform(.5, 1.3), w * .56, sisa * .7)
            w *= .987
    for q in np.linspace(.05, .85, dari_tepi): [urat(sisi, q + g.uniform(-.03, .03), (1 - 2 * sisi) * g.uniform(.4, 1.1), 3.4 * (1 - .4 * q), 46) for sisi in (0., 1.)]
    for u in g.uniform(.2, .8, tengah): urat(u, .08, g.normal() * .2, 2.4, 70)
    a = np.array(L, float) / 255; return gaussian_filter(a, .7 * n / 512), gaussian_filter(a, 5 * n / 512)


def selaput(kiri, kanan, nu=250, nv=200, kendur=.08, lekuk=.10, benih=0, pal=dict(gelap="#2a221d", terang="#5b4a3f", tembus="#a9683f", tembus2="#5e2f22", urat="#3d1512")):
    """Satu petak selaput di antara dua tulang (titik [m, 3] dari pangkal ke ujung). kendur = dalamnya lengkung terhadap lebar, lekuk = cekungan tepi terhadap panjang.
    Tebalnya tidak rata: gelap dan rapat di dekat tulang, lebih tembus di tengah, dengan bercak, parut, serat, dan urat."""
    K = [lambda s, p=np.array(p, float): CubicSpline(np.linspace(0, 1, len(p)), p)(s) for p in (kiri, kanan)]; u = np.linspace(0, 1, nu); s0 = np.linspace(0, 1, nv)[None]; tepi = 1 - lekuk * np.sin(np.pi * u) - .006 * np.sin(np.pi * u) * (np.sin(u * 23 + benih) + .7 * np.sin(u * 47 + 2 * benih)); s = tepi[:, None] * s0; A, B = K[0](s), K[1](s); P = A * (1 - u)[:, None, None] + B * u[:, None, None]
    N = sat(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))); lb = np.linalg.norm(B - A, axis=-1); im = lambda q: q.reshape(nu, nv); m1, m2 = urat_peta(1024, 30 + benih); mk = [np.tile(s0[0], nu) * 1023, np.repeat(u, nv) * 1023]; u1, u2 = (im(map_coordinates(m, mk, order=1)) for m in (m1, m2)); X = np.stack([np.repeat(u, nv), np.tile(s0[0], nu), np.full(nu * nv, benih * 3.3)], 1)
    tarik = im(fbm(X * [1.6, 7, 1], 1.5, 3)); serat = im(punggung(X @ np.array([[13., 150, 0], [13, -40, 0], [0, 0, 1]]), 1.6, 3)); sv = np.sin(np.pi * u)[:, None]; tl = np.minimum(u, 1 - u)[:, None]; skala = float(lb.mean())
    d = lb * (kendur * sv * np.sin(np.pi * np.clip(s0 * .87, 0, 1)) + .02 * tarik * sv) + skala * (.010 * u2 + .003 * u1 + .0012 * (serat - .5)); P = P + N * d[..., None]; Q = P.reshape(-1, 3)
    k1 = halus(im(fbm(Q, .45 * skala, 4, 3.)), -.6, .7); k2 = im(fbm(Q, .06 * skala, 4, 9.)); parut = halus(im(punggung(Q, .5 * skala, 3, 17.)), .86, .97); rapat = np.clip(np.exp(-tl / .07) + .5 * halus(-k1, -.5, -.1) + .35 * np.exp(-s0 / .25) + .25 * halus(s0, .93, 1), 0, 1)
    c = campur(lin(pal["gelap"]), lin(pal["terang"]), k1) * (1 + .22 * k2 + .30 * (serat - .55))[..., None]; c = campur(c, lin(pal["urat"]), np.clip(u1 + .4 * u2, 0, .8)); c = campur(c, lin(pal["terang"]) * 1.4, .4 * parut)
    b = campur(lin(pal["tembus2"]), lin(pal["tembus"]), k1) * (1 + .3 * k2 + .34 * (serat - .55))[..., None]; b = campur(b, lin(pal["urat"]) * .5, np.clip(1.4 * u1 + .8 * u2, 0, .92)); b = b * (1 - .88 * rapat)[..., None]
    return Q, petak(nu, nv), dict(warna=np.clip(c, 0, 1).reshape(-1, 3), tembus=np.clip(b, 0, 1).reshape(-1, 3), kasar=np.clip(.45 + .12 * k2 + .1 * parut, .2, .9).ravel())


# ---------- tanah: bahan "tanah" atau "salju" ----------
def tanah(jari, jenis="tanah", tengah=(0, 0, 0), n=420, gumpal=1., benih=0):
    """Alas alam selebar jari mm tanpa tepi rapi. jenis: "tanah", "salju", "arang". Hasil (v, t, atribut, butir); butir [x, y, z, jari-jari] masuk ke "tabur" supaya permukaannya berbutir.
    gumpal = tinggi gundukan mm. Titiknya rapat di tengah dan jarang di tepi."""
    if jenis not in ("tanah", "salju", "arang"): raise ValueError('jenis tanah harus "tanah", "salju", atau "arang"')
    x = np.linspace(-1, 1, n); x = np.sign(x) * np.abs(x) ** 1.5 * jari; X, Y = np.meshgrid(x, x, indexing="ij"); P = np.stack([X, Y, 0 * X], -1).reshape(-1, 3) + [0, 0, benih * 9.]
    lempung = halus(fbm(P, 26 * gumpal, 4, 3.), -.5, .7); z = gumpal * (2.6 * fbm(P, 60 * gumpal, 3) + 1.5 * lempung + .5 * fbm(P, 7 * gumpal, 4, 5.)); g = np.random.default_rng(benih)
    if jenis == "salju": z = z + gumpal * (.55 * halus(fbm(P, 5 * gumpal, 4, 8.), -.1, .6) + .14 * derau(P, 1.1 * gumpal, 4.) + .10 * derau(P, .5 * gumpal, 6.)); c = campur(lin("#b9c3ca"), lin("#eef1f2"), halus(z, -2 * gumpal, 2.5 * gumpal)); A = dict(warna=c, kasar=np.full(len(P), .55))
    else:
        rt = halus(punggung(P + 2.5 * lengkung2(P, 9.), 22 * gumpal, 3, 7.), .86, .95); z = z - 1.2 * gumpal * rt + gumpal * (.55 * punggung(P, 4.5 * gumpal, 4, 2.) + .30 * derau(P, 1.2 * gumpal, 4.)); w = ("#2b241e", "#6e5a45") if jenis == "tanah" else ("#0e0c0b", "#3a3430"); c = campur(lin(w[0]), lin(w[1]), halus(fbm(P, 9 * gumpal, 5, 9.) + .25 * z / gumpal, -.6, 1.1)) * (1 - .6 * rt)[:, None]
        A = dict(warna=np.clip(c, 0, 1), kasar=np.clip(.82 + .1 * derau(P, 2.), .5, 1), suhu=(rt * halus(fbm(P, 40 * gumpal, 3, 12.), 0, .5) * .9 if jenis == "arang" else 0 * z))
    m = 12000; k = g.integers(0, n * n, m * 3); k = k[np.hypot(P[k, 0], P[k, 1]) < jari * .6][:m]; rr = gumpal * np.clip(g.lognormal(-1.7, .75, len(k)), .05, 2.2) * (.5 if jenis == "salju" else 1); V = np.c_[P[:, :2], z] + np.asarray(tengah, float)
    return V, petak(n, n)[:, ::-1], A, np.c_[V[k] + np.c_[g.normal(0, .3, (len(k), 2)) * gumpal, .25 * rr], rr].tolist()


def lengkung2(P, skala): return np.stack([derau(P, skala, 1.7), derau(P, skala, 11.3), 0 * P[:, 0]], 1)
