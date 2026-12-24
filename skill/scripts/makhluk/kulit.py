"""Kulit bersisik dari perpindahan satu permukaan, untuk makhluk apa pun yang bentuknya punya SDF f(P) -> mm (negatif di dalam). Tanpa Blender.
Urutan: jala_kasar -> rapatkan(target dari foto.rapat) -> sebar titik sisik -> tertibkan -> Sisik -> tumbuhkan (tinggi) -> cat (warna) -> elemen (es, api, atau tidak ada) -> simpan npz."""
import hashlib, os, pickle, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates, spline_filter, zoom
from scipy.spatial import cKDTree

INTI = max(1, min(6, (os.cpu_count() or 2) - 2))  # sisakan inti untuk pekerjaan lain
SEGITIGA = (0, 1, 1, 2, 2, 0)


# ---------- dasar ----------
def sat(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def halus(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def campur(a, b, t): return a + (b - a) * np.asarray(t)[..., None]


def lin(h):
    """Hex sRGB ke linear."""
    c = np.array([int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def rame(f, Q, potong=150000):
    """Jalankan f per potongan di beberapa inti."""
    if len(Q) < 20000: return f(Q)
    with ThreadPoolExecutor(INTI) as k: return np.concatenate(list(k.map(f, np.array_split(Q, max(INTI, len(Q) // potong)))))


_V = spline_filter(np.random.default_rng(21).uniform(-1, 1, (48,) * 3), order=3, mode="grid-wrap")
def derau(P, skala, geser=0.): return rame(lambda Q: map_coordinates(_V, (Q / skala + geser).T, order=3, mode="grid-wrap", prefilter=False), np.asarray(P, float))
def fbm(P, skala, n=4, geser=0.): return sum(derau(P, skala / 2.1 ** i, geser + 7.3 * i) * .52 ** i for i in range(n))
def punggung(P, skala, n=4, geser=0.): return sum((1 - np.abs(derau(P, skala / 2.1 ** i, geser + 5.1 * i)) * 2.2) * .5 ** i for i in range(n)) / 1.9
def lengkung(P, skala, geser=0.): return np.stack([derau(P, skala, geser + k) for k in (1.7, 11.3, 23.9)], 1)


def simpanan(nama, kunci, f, folder="bagian"):
    """Hasil f() disimpan di bagian/ dan dipakai lagi selama kunci (teks) sama. Marching cubes badan utuh bisa 1-3 menit."""
    d = Path(folder); p = d / f"{nama}-{hashlib.md5(kunci.encode()).hexdigest()[:10]}.pkl"
    if not p.exists(): isi = pickle.dumps(f(), 4); d.mkdir(parents=True, exist_ok=True); [q.unlink() for q in d.glob(f"{nama}-*.pkl")]; p.write_bytes(isi)
    return pickle.loads(p.read_bytes())


def simpan(ke, v, t, **A):
    """Tulis jala dan atribut per titik untuk adegan.py."""
    Path(ke).parent.mkdir(parents=True, exist_ok=True); np.savez(ke, v=np.asarray(v, np.float32), t=np.asarray(t, np.int32), **{k: np.broadcast_to(np.asarray(a, np.float32), (len(v), *np.shape(a)[1:])) for k, a in A.items()})


# ---------- jala ----------
def gradien(f, v, e=.03): return np.stack([f(v + d) - f(v - d) for d in np.eye(3) * e], 1) / (2 * e)


def proyeksikan(f, v, h, kali=3):
    """Tarik titik ke permukaan f = 0, paling jauh h/2 tiap langkah."""
    for _ in range(kali): g = rame(lambda q: gradien(f, q), v); v = v - np.clip(rame(f, v) / np.maximum((g * g).sum(1), .05), -h / 2, h / 2)[:, None] * g
    return v


def ratakan(v, t):
    n = len(v); i, j = t[:, SEGITIGA].ravel(), t[:, (1, 0, 2, 1, 0, 2)].ravel(); c = np.bincount(i, minlength=n); return np.stack([np.bincount(i, v[j, k], n) for k in range(3)], 1) / np.maximum(c, 1)[:, None]


def normal(v, t):
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); return sat(np.stack([np.bincount(t.ravel(), np.repeat(n[:, k], 3), len(v)) for k in range(3)], 1))


def jala_kasar(f, lo, hi, h):
    """Marching cubes jarang: kisi 4h dulu, lalu h hanya di pita permukaan."""
    from skimage.measure import marching_cubes
    ax = [np.arange(a, b + 4 * h, h) for a, b in zip(lo, hi)]; ax = [a[:(len(a) - 1) // 4 * 4 + 1] for a in ax]; s = [a[::4] for a in ax]
    K = rame(f, np.stack(np.meshgrid(*s, indexing="ij"), -1).reshape(-1, 3)).reshape([len(a) for a in s]).astype(np.float32)
    V = zoom(K, [len(a) / len(b) for a, b in zip(ax, s)], order=1, grid_mode=False).astype(np.float32); m = np.abs(V) < 3.6 * h; i = np.argwhere(m); V[m] = rame(f, np.stack([ax[k][i[:, k]] for k in range(3)], 1))
    v, t = marching_cubes(V + 1.7e-5, 0., spacing=(h,) * 3)[:2]; v = proyeksikan(f, v + [a[0] for a in ax], h)
    for _ in range(2): v = proyeksikan(f, v + .5 * (ratakan(v, t) - v), h, 1)  # segitiga lebih rata, permukaan tetap
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); q = np.random.default_rng(0).integers(0, len(t), 500)
    return v, (t if (n[q] * gradien(f, v[t[q]].mean(1))).sum(1).mean() > 0 else t[:, ::-1])


def rapatkan(v, t, target, putaran=6, maks=6_000_000):
    """Belah rusuk yang lebih panjang dari target(titik tengah) mm. Tetangga ikut terbelah, jadi tidak ada sambungan bolong. Berhenti di maks segitiga."""
    for _ in range(putaran):
        E = np.sort(t[:, SEGITIGA].reshape(-1, 2), 1); u, inv = np.unique(E[:, 0].astype(np.int64) * len(v) + E[:, 1], return_inverse=True); a, b = u // len(v), u % len(v); c = (v[a] + v[b]) / 2; belah = np.linalg.norm(v[a] - v[b], axis=1) > target(c) * 1.35
        if not belah.any(): break
        if len(t) + 2 * belah.sum() > maks: print(f"jala berhenti di {len(t)} segitiga supaya memori cukup; naikkan target atau jauhkan kamera", file=sys.stderr); break
        nomor = np.where(belah, len(v) + np.cumsum(belah) - 1, -1); v = np.vstack([v, c[belah]]); m = nomor[inv.ravel()].reshape(-1, 3); k = (m >= 0).sum(1)
        x, y = t[k == 3], m[k == 3]; H = [t[k == 0], np.stack([x[:, 0], y[:, 0], y[:, 2]], 1), np.stack([y[:, 0], x[:, 1], y[:, 1]], 1), np.stack([y[:, 2], y[:, 1], x[:, 2]], 1), y]
        for r in range(3):
            q = np.roll(np.arange(3), -r); z = (k == 1) & (m[:, r] >= 0); x, y = t[z][:, q], m[z][:, r]; H += [np.stack([x[:, 0], y, x[:, 2]], 1), np.stack([y, x[:, 1], x[:, 2]], 1)]
            z = (k == 2) & (m[:, r] < 0); x, y = t[z][:, q], m[z][:, q]; H += [np.stack([x[:, 0], x[:, 1], y[:, 1]], 1), np.stack([x[:, 0], y[:, 1], y[:, 2]], 1), np.stack([y[:, 2], y[:, 1], x[:, 2]], 1)]
        t = np.concatenate(H)
    return v, t


# ---------- sisik ----------
def periksa_sisik(S, kepala, batas=.045):
    """Sisik yang terlalu besar membuat hewannya terbaca kecil. Iguana dan kaiman: median sisik badan kira-kira 1-4% panjang kepala."""
    r = float(np.median(S)) / kepala; print(f"sisik: median {np.median(S):.2f} mm = {r:.1%} panjang kepala" + (f". TERLALU BESAR, paling banyak {batas:.1%}: hewannya akan terkesan kecil" if r > batas else "") + (f". HAMPIR SERAGAM (p90/p10 {x:.1f}): bedakan ukuran di ukur(P) antara punggung, perut, leher, dan sendi" if (x := np.percentile(S, 90) / np.percentile(S, 10)) < 2 else "")); return r <= batas


def sebar(v, t, ukur, awal=None, rapat=.72, benih=1, acak=.22):
    """Titik sisik berjarak menurut ukur(P) mm (cakram Poisson). awal = (titik, ukuran) sisik yang letaknya ditentukan, misalnya baris bibir dan alis."""
    g = np.random.default_rng(benih); a, c, d = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; L = np.linalg.norm(np.cross(c - a, d - a), axis=1) / 2 / ukur((a + c + d) / 3) ** 2; n = int(L.sum() * 9) + 1; i = g.choice(len(t), n, p=L / L.sum()); p, r = np.sqrt(g.random((n, 1))), g.random((n, 1))
    P = a[i] * (1 - p) + c[i] * p * (1 - r) + d[i] * p * r; S = ukur(P) * np.clip(g.lognormal(0, acak, n), .6, 1.7)
    if awal is not None: P, S = np.vstack([awal[0], P]), np.r_[awal[1], S]
    po = cKDTree(P); hidup = np.ones(len(P), bool); pilih = []
    for k in range(len(P)):
        if hidup[k]: pilih.append(k); hidup[po.query_ball_point(P[k], S[k] * rapat)] = False
    return P[pilih], S[pilih]


def tertibkan(P, S, v, n, tetap=0, putaran=8):
    """Dorong titik sampai jaraknya rata: sisik berbaris seperti kulit asli, tetap dengan cacat kecil. v, n = titik dan normal jala; tetap = jumlah titik awal yang diam."""
    po = cKDTree(v); P = P.copy()
    for _ in range(putaran):
        d, i = cKDTree(P).query(P, k=9, workers=INTI); d, i = d[:, 1:], i[:, 1:]; r = .49 * (S[:, None] + S[i]); k = np.clip(1 - d / r, 0, .6); g = ((P[:, None] - P[i]) / np.maximum(d, 1e-6)[..., None] * (k * r)[..., None]).sum(1) * .42; g[:tetap] = 0
        j = po.query(P, workers=INTI)[1]; Q = P + g - (g * n[j]).sum(1)[:, None] * n[j]; j = po.query(Q, workers=INTI)[1]; P = Q - ((Q - v[j]) * n[j]).sum(1)[:, None] * n[j]
    return P


class Sisik:
    """Sel Voronoi berbobot yang bengkok dan memanjang searah tumbuh D. lonjong > 1 = memanjang."""
    def __init__(s, P, S, D, lonjong=1.25, bengkok=.2, benih=1):
        s.P, s.S, s.D, s.l, s.b = P, S, sat(D), np.broadcast_to(lonjong, len(P)), bengkok; s.t = cKDTree(P); s.acak = np.random.default_rng(benih).random((len(P), 4))

    def medan(s, Q, N, ukur):
        """sel, tepi (0 di alur .. sekitar 1 di tengah), depan (-1 pangkal .. 1 ujung), samping."""
        W = Q + s.b * ukur(Q)[:, None] * (lengkung(Q, 5.2) + .45 * lengkung(Q, 1.9, 4.))
        def f(Z):
            q, n = Z[:, :3], Z[:, 3:]; i = s.t.query(q, k=min(9, len(s.P)))[1]; d = q[:, None] - s.P[i]; a = (d * s.D[i]).sum(-1); l = s.l[i]; w = np.sqrt(np.maximum((d * d).sum(-1) - a * a, 0) * l + a * a / l) / s.S[i]
            o = np.argpartition(w, 1, axis=1)[:, :2]; x = np.arange(len(q)); wa, wb = w[x, o[:, 0]], w[x, o[:, 1]]; o0 = np.where(wa > wb, o[:, 1], o[:, 0]); c = i[x, o0]
            return np.c_[c, np.abs(wb - wa), a[x, o0] / s.S[c], (d[x, o0] * np.cross(n, s.D[c])).sum(1) / s.S[c]]
        H = rame(f, np.c_[W, N]); return H[:, 0].astype(int), H[:, 1], H[:, 2], H[:, 3]


def tumbuhkan(P, N, sk, ukur, kuat=1., lunas=0., tumpuk=.5, retak=0., lubang=0., cembung=.07):
    """Tinggi sisik (mm) dan atributnya. Angka atau array per titik: kuat, lunas (gigir tengah), tumpuk (ujung terangkat), retak (celah halus), lubang (peraba di moncong), cembung (sisik butir: 0.2)."""
    c, e, t, s = sk.medan(P, N, ukur); S = np.minimum(sk.S[c], ukur(P) * 1.5); r = sk.acak[c]; alur = np.exp(-(e / .11) ** 1.25); isi = 1 - alur
    h = S * ((.115 + .06 * r[:, 0]) * isi + cembung * halus(e, 0, .75) + tumpuk * .085 * np.clip(t, -.6, .7) * isi + (r[:, 1] - .5) * .05 * isi + lunas * .12 * np.exp(-(s / .13) ** 2) * isi * halus(t, -.7, -.1)); rt = 0 * e
    if np.any(np.asarray(retak) > 0): rt = halus(punggung(P, 1.5, 3, 2.), .80, .93) * halus(e, .05, .25) * retak * halus(derau(P, 4., 6.), -.5, .5); h = h - rt * .05 * S
    lb = np.exp(-(np.hypot(t - (r[:, 2] - .5) * .5, s - (r[:, 3] - .5) * .5) / .10) ** 4) * lubang * (r[:, 0] > .35); h = h - lb * .10 * S + S * (.016 * derau(P, .75, 3.) + .022 * derau(P, 1.7, 8.))
    return h * kuat, dict(sel=c, tepi=e, alur=alur * np.minimum(kuat, 1), depan=t, samping=s, acak=r, retak=rt, lubang=lb, tinggi=h / S)


# ---------- warna ----------
def cat(P, N, A, pal, perut=0., belang=None, skala=1., bercak=.7):
    """Warna berlapis (linear) dan kekasaran. pal (hex): gelap, tengah, terang, perut, alur, aus, dan boleh hangat, bercak. skala 1 cocok untuk kepala 60 mm; pakai panjang kepala / 60.
    Pigmen sengaja tidak mengikuti batas sisik: satu warna per sisik langsung terbaca CG."""
    p = {k: lin(v) for k, v in pal.items()}; r = A["acak"]; b1 = halus(fbm(P, 38 * skala, 4, 1.), -.7, .8); b2 = halus(fbm(P, 9 * skala, 4, 5.), -.7, .7); perut = np.clip(np.broadcast_to(perut, len(P)), 0, 1)
    c = campur(p["gelap"], p["tengah"], .15 + .7 * b1); c = campur(c, p.get("hangat", p["tengah"]), .55 * halus(fbm(P, 21 * skala, 4, 51.) + .3 * (r[:, 1] - .5), .12, .6)); c = campur(c, p["terang"], np.clip(.55 * b2 * b1 + .30 * (r[:, 2] - .35), 0, 1))
    if belang is not None: c = c * (1 - .55 * belang)[:, None]
    c = campur(c, p["perut"], np.clip(perut * (.8 + .25 * b2), 0, 1)); c = c * ((.78 + .44 * r[:, 3]) * (1 + .16 * fbm(P, 1.6 * skala, 3, 9.)))[:, None]
    b3 = halus(fbm(P, 5.5 * skala, 4, 31.) + .25 * derau(P, .8 * skala, 4.), .02, .17) * (.35 + .65 * halus(fbm(P, 24 * skala, 2, 41.), -.3, .3)); c = c * ((1 - bercak * b3 * (1 - .85 * perut)) * (1 - .35 * np.clip(-A["depan"], 0, .7)))[:, None]
    b4 = halus(fbm(P, 8 * skala, 5, 111.) + .22 * derau(P, .7 * skala, 113.), .10, .21) * (.3 + .7 * halus(fbm(P, 30 * skala, 2, 117.), -.35, .25)); c = campur(c, p.get("bercak", p["terang"] * 1.15), .75 * bercak * b4 * (1 - .5 * perut))  # bercak terang bertepi tegas, seperti di kulit kaiman
    b5 = halus(derau(P, .34 * skala, 51.) + .5 * derau(P, .15 * skala, 52.) + .5 * fbm(P, 6 * skala, 3, 53.), .18, .5); b6 = halus(derau(P, .26 * skala, 55.) + .6 * fbm(P, 4 * skala, 3, 56.), .42, .62); c = c * (1 - .5 * bercak * b5)[:, None]; c = campur(c, p["terang"], .3 * bercak * b6)  # pigmen halus di dalam tiap sisik; tanpa ini terbaca seperti tanah liat
    a = np.clip(A["alur"] * 1.05 + .6 * A["retak"], 0, 1); c = campur(c, p["alur"] * (.6 + .8 * b2)[:, None], a * .82); c = c * (1 - .75 * A["lubang"])[:, None]
    aus = halus(A["tepi"], .1, .22) * halus(-A["tepi"], -.55, -.25) * halus(A["depan"], .0, .5) * halus(derau(P, 5. * skala, 3.) + .5 * derau(P, .9 * skala), -.3, .7); c = campur(c, p["aus"], .42 * aus)
    return np.clip(c, 0, 1), np.clip(.31 + .14 * fbm(P, 3. * skala, 3, 2.) + .10 * (r[:, 1] - .5) - .06 * aus + .22 * a, .2, 1)


def membara(P, A, luas, skala):
    """Suhu 0..1 di celah sisik, luas 0..1 per titik. Celah yang lebarnya sama dan terangnya rata terbaca sebagai garis neon: tepinya digerogoti, lebarnya berubah, sebagian tersumbat, suhunya turun naik."""
    gigit = .055 * derau(P, .55 * skala, 73.) + .035 * derau(P, .22 * skala, 74.); lebar = .012 + .13 * halus(derau(P, 2.2 * skala, 77.) + .5 * derau(P, .8 * skala, 78.), -.25, .9) ** 1.6; e = np.maximum(A["tepi"] + gigit, 0)
    sumbat = halus(fbm(P, 2.4 * skala, 4, 71.), -.30, .42); panas = halus(fbm(P, 5.5 * skala, 3, 83.), -.55, .65); inti = np.exp(-(e / lebar) ** 2); lekah = halus(A["retak"], .45, 1.) * halus(derau(P, .7 * skala, 75.), -.1, .5)
    return np.clip(luas * sumbat * (np.maximum(inti, .5 * lekah) * (.22 + .72 * panas) + .20 * panas * np.exp(-e / .16)), 0, 1)


def elemen(jenis, P, N, A, warna, kasar, kuat=.5, daerah=1., skala=1., retak=0.):
    """Lapisan elemen di atas kulit biasa. Hasil (warna, kasar, atribut tambahan untuk bahan "kulit"). kuat 0..1 = luasnya, daerah 0..1 per titik = tempatnya.
    None: tidak mengubah apa-apa. "es": bunga es berbutir di sisi atas dan sela; retak 0..1 = luas retakan dingin yang menyala (beri dingin=True pada bahan "kulit" dan pada panggang). "api": sisik jadi arang, jelaga, dan retakan membara yang terputus-putus dengan suhu tidak rata."""
    n = len(P); r = A["acak"]; a = np.clip(A["alur"] + .6 * A["retak"], 0, 1); daerah = np.broadcast_to(np.asarray(daerah, float), n)
    if jenis is None or kuat <= 0: return warna, kasar, dict(suhu=np.zeros(n))
    if jenis == "es":
        f = halus(.75 * fbm(P, 15 * skala, 5, 12.) + .5 * N[:, 2] + .62 * a + .30 * derau(P, .55 * skala) + .22 * derau(P, .27 * skala, 3.) + .25 * (r[:, 0] - .5) + 1.3 * kuat, 1.25, 1.85) * daerah; butir = halus(derau(P, .33 * skala, 7.), -.4, .5)
        return campur(warna, lin("#dfe8ec"), f * (.45 + .35 * butir)), np.clip(kasar + .25 * f, .2, 1), dict(suhu=membara(P, A, halus(fbm(P, 26 * skala, 4, 61.) + 1.5 * (retak - .5) + .25 * (r[:, 2] - .5), -.12, .42) * daerah, skala) if retak > 0 else np.zeros(n), embun=f)
    if jenis != "api": raise ValueError('elemen harus None, "es", atau "api"')
    luas = halus(fbm(P, 26 * skala, 4, 61.) + 1.5 * (kuat - .5) + .25 * (r[:, 2] - .5), -.12, .42) * daerah  # petak besar yang masih panas, tepinya tidak rata
    suhu = membara(P, A, luas, skala)
    arang = np.clip(luas * (.65 + .5 * r[:, 1]) + .25 * halus(derau(P, 12 * skala, 91.), .1, .6) * daerah, 0, 1); abu = halus(fbm(P, 1.4 * skala, 5, 95.) + .4 * N[:, 2] + .35 * r[:, 3] + .5 * halus(-np.abs(A["tepi"] - .16), -.10, 0), .50, 1.05) * arang * (1 - halus(suhu, .03, .15)); jelaga = halus(fbm(P, 17 * skala, 4, 97.) + .9 * kuat, .25, .9) * (1 - .5 * arang)
    c = campur(warna, lin("#15110f") * (.7 + .8 * r[:, 3])[:, None], .88 * arang); c = campur(c, lin("#0d0b0a"), .55 * jelaga); c = campur(c, lin("#8d857c"), .55 * abu); return c, np.clip(kasar + .28 * arang + .22 * jelaga + .15 * abu, .2, .95), dict(suhu=suhu, arang=arang)
