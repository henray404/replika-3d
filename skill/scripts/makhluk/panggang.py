"""Model panel: jala ringan bertekstur dari model penuh. Normal, warna, kekasaran, bayangan sela, dan pijar dipindah dari titik rapat ke atlas UV. Dikerjakan paling akhir, sesudah render lulus."""
import io, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from sistem import gpu
from .kulit import INTI, cKDTree, campur, halus, lin, normal, rame, sat

PIJAR = [(0., "#000000"), (.35, "#8a1503"), (.65, "#ff5a10"), (1., "#ffc860")]
PIJAR_DINGIN = [(0., "#000000"), (.35, "#0b3a7a"), (.65, "#2f8fe0"), (1., "#c4ecff")]


def ringankan(v, t, sasaran):
    """Sederhanakan sampai kira-kira sasaran segitiga. Tepi terbuka (selaput) tidak disentuh; tanpa itu ujungnya menyusut."""
    import fast_simplification as fs
    a, b = np.asarray(v, np.float32), np.asarray(t, np.int32)
    for k in (4, 7, 10, 14):  # potongan bersisi datar sering berhenti sebelum sasaran
        if len(b) <= sasaran * 1.1: break
        a, b = fs.simplify(a, b, target_reduction=1 - sasaran / len(b), agg=k, preserve_border=True); b = b.astype(np.int32)
    if len(b) > sasaran * 1.1: print(f"ringankan berhenti di {len(b)} segitiga, sasaran {sasaran}: selaput dibuat ulang dengan nu dan nv kecil", file=sys.stderr)
    return a.astype(float), b.astype(np.int64)


def tebalkan(v, n, penuh, maks=2.):
    """Geser jala polos ke rata-rata permukaan bersisik. Tanpa ini model panel lebih kurus daripada model penuh dan p95-nya gagal."""
    j, i = cKDTree(penuh).query(v, k=min(24, len(penuh)), workers=INTI); h = np.where(j[:, 0] < maks * 1.5, np.clip(((penuh[i] - v[:, None]) * n[:, None]).sum(-1).mean(1), -maks / 4, maks), 0); return v + n * h[:, None]


def bayangan(f, v, n, alur=0., jarak=(1.2, 4., 10.)):
    """Bayangan sela 0..1 dari SDF: gelap di lipatan dan di alur sisik."""
    a = np.ones(len(v), np.float32)
    for d in jarak: a -= np.clip(1 - rame(f, np.asarray(v + n * d, float)) / d, 0, 1) / len(jarak)
    return np.clip(a * (1 - .45 * np.asarray(alur)), .15, 1)


def bungkus(L, res, isi=4):
    """Atlas UV beberapa jala [(v, t, n)] -> [(v, t, n, uv)]. Permukaan sangat kasar (batu) bisa bermenit-menit: beri uv kisinya sendiri."""
    import xatlas
    A = xatlas.Atlas(); [A.add_mesh(v.astype(np.float32), t.astype(np.uint32), g.astype(np.float32)) for v, t, g in L]; c = xatlas.ChartOptions(); c.max_iterations = 1; c.max_cost = 6.; p = xatlas.PackOptions(); p.resolution = res; p.padding = isi; p.bilinear = True; A.generate(c, p)
    H = []
    for i, (v, t, g) in enumerate(L): peta, F, uv = A[i]; H.append((v[peta], F.astype(np.int64), g[peta], uv.astype(float)))
    return H


def texel(v, F, g, uv, res):
    """Nomor texel, letak, normal, dan dua sumbu singgung tiap texel yang tertutup segitiga."""
    H = []
    for G in np.array_split(F, max(1, len(F) // 20000)):
        q = uv[G] * res - .5; lo = np.floor(q.min(1)).astype(int).clip(0); hi = (np.ceil(q.max(1)).astype(int) + 1).clip(None, res); d = np.maximum(hi - lo, 0); n = d.prod(1); k = np.repeat(np.arange(len(G)), n); j = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n); x = lo[k, 0] + j % d[k, 0]; y = lo[k, 1] + j // d[k, 0]
        a, b, e = q[:, 0], q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; D = b[:, 0] * e[:, 1] - b[:, 1] * e[:, 0]; ok = np.abs(D) > 1e-9; D = np.where(ok, D, 1.); w = np.stack([x, y], 1) - a[k]; s = (w[:, 0] * e[k, 1] - w[:, 1] * e[k, 0]) / D[k]; r = (b[k, 0] * w[:, 1] - b[k, 1] * w[:, 0]) / D[k]; m = ok[k] & (s >= -.02) & (r >= -.02) & (s + r <= 1.02); k, x, y, s, r = k[m], x[m], y[m], s[m, None], r[m, None]
        P = v[G[k, 0]] * (1 - s - r) + v[G[k, 1]] * s + v[G[k, 2]] * r; N = sat(g[G[k, 0]] * (1 - s - r) + g[G[k, 1]] * s + g[G[k, 2]] * r); e1, e2 = v[G[:, 1]] - v[G[:, 0]], v[G[:, 2]] - v[G[:, 0]]; dv = (e2 * b[:, :1] - e1 * e[:, :1]) / D[:, None]; du = (e1 * e[:, 1:] - e2 * b[:, 1:]) / D[:, None]
        T = sat(du[k] - (du[k] * N).sum(1)[:, None] * N); B = np.cross(N, T); B = B * np.where((B * -dv[k]).sum(1) < 0, -1, 1)[:, None]; H.append([(y * res + x).astype(np.int64), *(z.astype(np.float32) for z in (P, N, T, B))])
    return [np.concatenate(z) for z in zip(*H)]


def pindah(X, sumber, res, kolom, k=4):
    """Tiap texel mengambil titik rapat terdekat yang searah. X = [texel(...)], sumber = [dict(v, n, kolom...)] sejajar. Hasil {kolom: gambar}, "normal" di ruang singgung."""
    G = {}; ada = np.zeros(res * res, bool)
    for (ix, P, N, T, B), s in zip(X, sumber):
        po = cKDTree(s["v"]); O = {}
        for a in range(0, len(ix), 600000):
            z = slice(a, a + 600000); d, i = po.query(P[z], k=k, workers=INTI); n = s["n"][i]; w = np.clip((n * N[z][:, None]).sum(-1), .02, 1) / (d + .03) ** 2; w = (w / w.sum(1, keepdims=True))[..., None]; m = sat((n * w).sum(1)); O.setdefault("normal", []).append(np.stack([(m * T[z]).sum(1), (m * B[z]).sum(1), np.clip((m * N[z]).sum(1), .08, 1)], 1))
            for c in kolom: q = np.asarray(s.get(c, np.zeros(len(s["v"])))); O.setdefault(c, []).append(((q[:, None] if q.ndim == 1 else q)[i] * w).sum(1))
        for c, q in O.items(): q = np.concatenate(q); G.setdefault(c, np.zeros((res * res, q.shape[1]), np.float32))[ix] = q
        ada[ix] = True
    j = distance_transform_edt(~ada.reshape(res, res), return_distances=False, return_indices=True); H = {c: q.reshape(res, res, -1)[j[0], j[1]] for c, q in G.items()}; H["normal"] = sat(H["normal"]) * .5 + .5; return H


def srgb(c): return np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-7, 1) ** (1 / 2.4) - .055)


def gambar(a, mutu=84, ukuran=None):
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8).squeeze()).convert("RGB"); im = im.resize((ukuran,) * 2, 3) if ukuran and ukuran < im.width else im; f = io.BytesIO(); im.save(f, "JPEG", quality=mutu, subsampling=0 if mutu > 86 else 2); f.seek(0); return Image.open(f)


def panggang(part, res=2048, nama="kulit", dingin=False):
    """part = [dict(nama, v, t, penuh=dict(v, t, warna, kasar, ...) atau npz, f=SDF kalau ada)], v dan t = jala ringan. Satu atlas, satu bahan. Hasil daftar siap untuk glb().
    dingin = retakan biru. Mengantre dengan render r3d: keduanya bersamaan memenuhi memori dan membuat sebagian render hitam."""
    with gpu(600): return _panggang(part, res, nama, PIJAR_DINGIN if dingin else PIJAR)


def _panggang(part, res, nama, pijar):
    from trimesh.visual.material import PBRMaterial
    S = []
    for d in part:
        A = d["penuh"]; A = dict(A if isinstance(A, dict) else np.load(A)); A["n"] = normal(A["v"], A["t"]); A["ao"] = bayangan(d["f"], A["v"], A["n"], A.get("alur", 0.)) if d.get("f") else 1 - .45 * np.asarray(A.get("alur", np.zeros(len(A["v"])))); S.append(A)
    Q = bungkus([(d["v"], d["t"], normal(d["v"], d["t"])) for d in part], res); H = pindah([texel(*q, res) for q in Q], S, res, ("warna", "kasar", "ao", "suhu")); orm = gambar(np.concatenate([H["ao"], H["kasar"], 0 * H["ao"]], -1), 82, res // 2); par = {}
    if H["suhu"].max() > .02: T = np.stack([np.interp(H["suhu"][..., 0], [x for x, _ in pijar], [srgb(lin(h))[k] for _, h in pijar]) for k in range(3)], -1); par = dict(emissiveTexture=gambar(T * halus(H["suhu"], .02, .2), 82, res // 2), emissiveFactor=[1.] * 3)
    m = PBRMaterial(name=nama, baseColorFactor=[255] * 4, baseColorTexture=gambar(srgb(H["warna"]) * (.8 + .2 * H["ao"]), 86), normalTexture=gambar(H["normal"], 84), metallicRoughnessTexture=orm, occlusionTexture=orm, metallicFactor=1., roughnessFactor=1., **par); return [(d["nama"], m, *q) for d, q in zip(part, Q)]


def polos(nama, v, t, warna, kasar=.5, alfa=1., uv=None, tekstur=None):
    """Part tanpa panggangan: es (alfa 0.6), mata (uv dan tekstur iris), atau benda satu warna. warna hex."""
    from trimesh.visual.material import PBRMaterial
    w = [int(warna.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]; m = PBRMaterial(name=nama, baseColorFactor=[*(255 * lin(warna)).round().astype(int).tolist(), int(alfa * 255)] if not tekstur else [255] * 4, roughnessFactor=kasar, metallicFactor=0., alphaMode="BLEND" if alfa < 1 else "OPAQUE", **(dict(baseColorTexture=Image.open(tekstur).convert("RGB")) if tekstur else {}))
    return nama, m, v, t, normal(v, t), np.zeros((len(v), 2)) if uv is None else uv


def glb(L, ke, maks_mb=20):
    """Tulis GLB (meter, Y ke atas) dari daftar (nama, bahan, v, t, normal, uv) dalam mm, Z ke atas."""
    import trimesh
    s = trimesh.Scene(); G = lambda a: np.asarray(a)[:, [0, 2, 1]] * [1, 1, -1]
    for n, m, v, t, g, uv in L: q = trimesh.Trimesh(G(v) / 1000, t, vertex_normals=G(g), process=False); q.visual = trimesh.visual.TextureVisuals(uv=np.stack([uv[:, 0], 1 - uv[:, 1]], 1), material=m); s.add_geometry(q, node_name=n, geom_name=n)
    s.export(ke); mb = Path(ke).stat().st_size / 1e6; seg = sum(len(x[3]) for x in L); print(f"{ke}: {len(L)} part, {seg} segitiga, {mb:.1f} MB" + (". TERLALU BERAT untuk panel, kecilkan res atau sasaran" if mb > maks_mb or seg > 300000 else ""))
