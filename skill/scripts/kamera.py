"""Kalibrasi: cari posisi 3D titik ciri dan kamera semua foto sekaligus (bundle adjustment).

Koordinat mm: X ke kanan gambar depan, Y ke belakang (depan benda = -Y), Z ke atas; bidang simetri X = 0.
titik3d di proyek.json: {"nama": [x, y, z]}, null = dicari. Angka dianggap pasti, jadi isi hanya dari ukuran resmi.
Nama berakhiran "-" di foto = cerminan titik itu (X dibalik).
Foto berperan "ujian" tidak ikut menentukan titik 3D; kameranya dicari belakangan dari titik yang sudah jadi.
Foto dengan label "fokus" yang sama berbagi satu panjang fokus (piksel)."""
import json, sys
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R


def putaran(arah):
    """Matriks dunia -> kamera (x kanan, y bawah, z maju). arah = dari benda ke kamera; dari tepat atas, sisi atas gambar = +Y."""
    z = -np.array(arah, float); z /= np.linalg.norm(z); x = np.cross(z, [0, 0, 1.] if abs(z[2]) < .98 else [0, 1., 0]); x /= np.linalg.norm(x); return np.array([x, np.cross(z, x), z])


def proyek(C, P):
    q = R.from_rotvec(C[..., 1:4]).apply(P) + C[..., 4:7]; return q[:, :2] / q[:, 2:] * np.exp(C[..., :1]), q[:, 2]


def awal(F, N, tahu, pusat, L):
    """Tebakan awal tanpa perspektif: dengan arah kira-kira, posisi titik, skala, dan geseran foto jadi persamaan linear."""
    nP = len(N); A, b = [], []
    def baris(isi, kanan, w=1.):
        r = np.zeros(3 * nP + 3 * len(F)); [r.__setitem__(i, r[i] + v * w) for i, v in isi]; A.append(r); b.append(kanan * w)
    for k, f in enumerate(F):
        for i, c, uv in zip(f["i"], f["cermin"], f["uv"]):
            for s in (0, 1): baris([(3 * i + a, f["R"][s, a] * (c if a == 0 else 1)) for a in range(3)] + [(3 * nP + 3 * k + s, 1.), (3 * nP + 3 * k + 2, -uv[s] / f["L"])], 0.)
    for i in range(nP):
        for a in range(3): v = tahu[i, a]; baris([(3 * i + a, 1.)], (pusat[a] if np.isnan(v) else v) / L, .02 if np.isnan(v) else 100.)
    x = np.linalg.lstsq(np.array(A), np.array(b), rcond=None)[0]; return x[:3 * nP].reshape(-1, 3) * L, x[3 * nP:].reshape(-1, 3) * L


def pasang(f, P, g, fokus=None):
    """Kamera satu foto dari titik 3D tetap; g = tebakan (geser x, geser y, mm per lebar foto); fokus = log fokus yang sudah pasti."""
    Q = P[f["i"]] * np.c_[f["cermin"], np.ones((len(f["i"]), 2))]; best = None; sk = abs(g[2]) / f["L"] or 1.
    for k in (1, 2, 4, 8) if fokus is None else (np.exp(fokus) / f["L"],):
        fo = np.log(k * f["L"]); c0 = np.r_[fo, R.from_matrix(f["R"]).as_rotvec(), g[0], g[1], np.exp(fo) * sk - (Q @ f["R"][2]).mean()]
        def sisa(c):
            p, z = proyek(np.tile(c, (len(Q), 1)), Q); return np.r_[((p - f["uv"]) * f["w"]).ravel(), (.3 if fokus is None else 1e4) * (c[0] - fo), 1e3 * np.minimum(z / np.ptp(P) - .05, 0)]
        try: h = least_squares(sisa, c0, loss="soft_l1", f_scale=20, x_scale=np.r_[.05, .05, .05, .05, [np.ptp(P) * .06] * 3], max_nfev=80)
        except ValueError: continue
        if best is None or h.cost < best[0]: best = h.cost, h.x, fo
    if best is None: sys.exit(f"kamera {f['nama']} tidak ketemu; periksa arah dan titiknya")
    if fokus is not None: best[1][0] = fokus
    return best[1], best[2]


def kalibrasi(foto, titik3d, ukuran, goyah=None):
    """foto: {nama: {arah, titik, peran, wh}} -> (titik 3D, kamera, meleset px per titik, nama titik yang bisa dipercaya).
    goyah, kalau diberi dict, diisi perubahan jarak kamera acuan (pecahan) untuk galat titik 1 px."""
    S = {n: f for n, f in foto.items() if len(f["titik"]) >= 4}; acu = [n for n in S if S[n].get("peran") != "ujian"]
    pasti = {k for k, v in titik3d.items() if None not in v}  # boleh hanya terlihat di foto ujian
    N = sorted({k.rstrip("-") for n in S for k in S[n]["titik"] if n in acu or k.rstrip("-") in pasti}); I = {k: i for i, k in enumerate(N)}
    tahu = np.array([[np.nan if v is None else v for v in titik3d.get(k, [None] * 3)] for k in N], float)
    if sum(np.ptp(x[~np.isnan(x)]) > 0 for x in tahu.T if (~np.isnan(x)).any()) < 1: sys.exit("titik3d harus punya minimal dua angka pasti di sumbu yang sama, misalnya jarak sumbu roda; tanpa itu skala tidak diketahui")
    L = max(ukuran); pusat = np.array([np.nanmean(x) if (~np.isnan(x)).any() else 0. for x in tahu.T]); F = {}
    for n in S:
        K = [k for k in S[n]["titik"] if k.rstrip("-") in I]; w = max(S[n]["wh"]); uv = np.array([S[n]["titik"][k] for k in K], float) - np.array(S[n]["wh"]) / 2
        F[n] = dict(nama=n, K=K, i=np.array([I[k.rstrip("-")] for k in K]), cermin=np.array([-1. if k.endswith("-") else 1. for k in K]), uv=uv, L=w, R=putaran(S[n]["arah"]))
    besar = 2000 / np.median([np.ptp(f["uv"], 0).max() for f in F.values()])  # bobot sama per piksel: foto kecil memang kurang teliti
    for f in F.values(): f["w"] = besar
    A = [F[n] for n in acu]; P, G = awal(A, N, tahu, pusat, L); C, fo = map(np.array, zip(*[pasang(f, P, g) for f, g in zip(A, G)]))
    bebas = np.isnan(tahu); fi = np.concatenate([[k] * len(f["i"]) for k, f in enumerate(A)]); pi = np.concatenate([f["i"] for f in A]); ce = np.c_[np.concatenate([f["cermin"] for f in A]), np.ones((len(fi), 2))]; uv = np.concatenate([f["uv"] for f in A]); w = np.concatenate([[f["w"]] * len(f["i"]) for f in A])[:, None]; P0 = P.copy()
    kol = np.arange(7 * len(A)).reshape(-1, 7); grup = {}  # kolom tiap kamera di x; foto berlabel "fokus" sama memakai satu kolom fokus
    for k, n in enumerate(acu):
        if S[n].get("fokus"): grup.setdefault(S[n]["fokus"], []).append(k)
    for g in grup.values():
        lf = np.median(C[g, 0]); C[g, 6] *= np.exp(lf - C[g, 0]); C[g, 0] = lf; fo[g] = np.median(fo[g]); kol[g, 0] = kol[g[0], 0]
    pakai = np.unique(kol); kol = np.searchsorted(pakai, kol); m = len(pakai)
    def urai(x): Q = P0.copy(); Q[bebas] = x[m:]; return x[kol], Q
    def sisa(x):
        C, Q = urai(x); p, z = proyek(C[fi], Q[pi] * ce); return np.r_[((p - uv) * w).ravel(), (x[m:] - P0[bebas]) * 10 / L, (C[:, 0] - fo) * .3, 1e3 * np.minimum(z / L - .05, 0)]
    # tiap sisa cuma bergantung pada satu kamera dan satu titik, jadi turunan numeriknya bisa dihitung berkelompok
    from scipy.sparse import lil_matrix
    nb = int(bebas.sum()); no = len(fi); id_ = np.full(P.shape, -1); id_[bebas] = np.arange(nb); J = lil_matrix((2 * no + nb + len(A) + no, m + nb), dtype=int)
    for r in range(no):
        isi = [*kol[fi[r]]] + [m + k for k in id_[pi[r]] if k >= 0]
        for q in (2 * r, 2 * r + 1, 2 * no + nb + len(A) + r): J[q, isi] = 1
    for k in range(nb): J[2 * no + k, m + k] = 1
    for k in range(len(A)): J[2 * no + nb + k, kol[k, 0]] = 1
    x = np.r_[C.ravel()[pakai], P[bebas]]; sk = np.r_[np.tile(np.r_[[.05] * 4, [L * .06] * 3], len(A))[pakai], np.full(nb, L * .01)]
    from scipy.optimize._numdiff import approx_derivative, group_columns
    J = J.tocsr(); gr = group_columns(J); jac = lambda x: approx_derivative(sisa, x, sparsity=(J, gr)).toarray()
    for ls, fs in (("soft_l1", 30), ("soft_l1", 5), ("cauchy", 3)):
        x = least_squares(sisa, x, jac=jac, loss=ls, f_scale=fs, x_scale=sk, max_nfev=300).x
    C, P = urai(x); jumlah = np.bincount(pi, minlength=len(N)); percaya = {N[i] for i in range(len(N)) if jumlah[i] >= 2 or not bebas[i].any()}
    H = dict(zip(acu, C))
    if goyah is not None:
        j = jac(x) * sk; v = np.sqrt(np.diag(np.linalg.pinv(j.T @ j, hermitian=True))) * sk * besar; goyah.update({n: float(v[kol[k, 6]] / abs(C[k, 6])) for k, n in enumerate(acu)})
    for n in S:
        if n in H: continue
        f = F[n]; o = [k.rstrip("-") in percaya for k in f["K"]]; f.update(K=[k for k, y in zip(f["K"], o) if y], i=f["i"][o], cermin=f["cermin"][o], uv=f["uv"][o])
        if len(f["i"]) < 6: sys.exit(f"foto ujian {n} butuh minimal 6 titik yang juga terlihat di foto acuan")
        q = P[f["i"]] * np.c_[f["cermin"], np.ones((len(f["i"]), 2))] @ f["R"].T; g = np.linalg.lstsq(np.r_[np.c_[f["uv"][:, 0], -np.ones(len(q)), np.zeros(len(q))], np.c_[f["uv"][:, 1], np.zeros(len(q)), -np.ones(len(q))]], np.r_[q[:, 0], q[:, 1]], rcond=None)[0]
        H[n] = pasang(f, P, [g[1], g[2], g[0] * f["L"]], C[grup[S[n]["fokus"]][0], 0] if S[n].get("fokus") in grup else None)[0]
    E = {n: dict(zip(F[n]["K"], np.linalg.norm(proyek(np.tile(H[n], (len(F[n]["i"]), 1)), P[F[n]["i"]] * np.c_[F[n]["cermin"], np.ones((len(F[n]["i"]), 2))])[0] - F[n]["uv"], axis=1))) for n in S}
    return dict(zip(N, P)), H, E, percaya


def beda_pandang(a, b):
    """Sudut (derajat) antara arah pandang dua matriks dunia -> kamera. Putaran gambar tidak dihitung."""
    return float(np.degrees(np.arccos(np.clip(a[2] @ b[2], -1, 1))))


def periksa(f, c, Q, z, L, goyah=0.):
    """(kesalahan, peringatan) untuk satu kamera; median piksel yang kecil tidak menjamin kameranya benar."""
    salah, awas = [], []; lebar = np.exp(c[0]) / max(f["wh"]); s = np.linalg.svd(Q - Q.mean(0), compute_uv=False); b = beda_pandang(R.from_rotvec(c[1:4]).as_matrix(), putaran(f["arah"]))
    if b > 60: salah.append(f"kamera terbalik: arah pandang beda {b:.0f} derajat dari \"arah\". Periksa tanda \"-\" dan kiri/kanan titiknya, atau \"arah\"-nya")
    if lebar < .35: salah.append(f"fokus {np.exp(c[0]):.0f} px hanya {lebar:.2f} x lebar foto, tidak wajar (HP biasa 0,7 ke atas)")
    if z > 40 * L: awas.append(f"jarak {z/1000:.1f} m = {z/L:.0f} x ukuran benda. Hanya wajar untuk render produk; kalau ini foto biasa, kameranya salah")
    if s[2] < .02 * s[0] and not f.get("fokus"): awas.append("titiknya hampir sebidang, jadi fokus dan jarak bisa salah walau median kecil. Tambah titik di ketinggian lain, atau pakai \"fokus\" bersama foto dari kamera yang sama")
    if goyah > .2: awas.append(f"jarak {z/1000:.1f} m tidak terkunci: titik yang bergeser 1 px mengubahnya {min(goyah, 9.99):.0%}, jadi angkanya bisa salah jauh walau median kecil. Biasanya titik bagian yang bergerak hanya terlihat di satu foto. Isi posisinya di titik3d, atau tambah titik di bagian yang diam")
    return salah, awas


def main(pr):
    foto = {}
    for n, f in pr["foto"].items():
        im = cv2.imread(f["file"])
        if im is None: sys.exit(f"foto tidak terbaca: {f['file']}")
        foto[n] = dict(f, wh=[im.shape[1], im.shape[0]])
    ukuran = [u["resmi"] for u in pr["ukuran"] if u["resmi"]]
    if not ukuran: sys.exit('isi "resmi" di proyek.json dulu')
    P, H, E, percaya = kalibrasi(foto, pr["titik3d"], ukuran, goyah := {}); K = {}; T = {}; buruk = []; salah = []
    for n, c in H.items():
        z = float((R.from_rotvec(c[1:4]).apply(np.mean([P[k] for k in percaya], 0)) + c[4:7])[2]); mm = z / np.exp(c[0]); e = E[n]; top = sorted(e, key=e.get)[:-4:-1]; med = float(np.median(list(e.values()))); per = foto[n].get("peran", "acuan")
        print(f"{n:14s} {per:6s} median {med:5.2f} px = {med*mm:6.2f} mm, jarak {z/1000:6.2f} m, fokus {np.exp(c[0])/max(foto[n]["wh"]):5.2f} x lebar, terburuk: " + ", ".join(f"{k} {e[k]:.1f} px" for k in top)); buruk += [n] if med * mm > max(ukuran) * .01 else []
        Q = np.array([P[k.rstrip("-")] * [-1 if k.endswith("-") else 1, 1, 1] for k in e]); x, y = periksa(foto[n], c, Q, z, max(ukuran), goyah.get(n, 0.)); salah += [n] if x else []
        for t in x + y: print(f"  {'SALAH' if t in x else 'PERINGATAN'} {n}: {t}")
        K[n] = dict(file=foto[n]["file"], peran=per, wh=foto[n]["wh"], kamera=c.tolist(), median_px=round(med, 2), median_mm=round(med * mm, 2))
        if foto[n].get("garis"): T[n] = dict(file=foto[n]["file"], garis=foto[n]["garis"], titik=[[*(np.round(P[k.rstrip('-')] * [-1 if k.endswith('-') else 1, 1, 1], 3).tolist()), *foto[n]["titik"][k]] for k in e if k.rstrip("-") in percaya], **{"kamera" if foto[n].get("fokus") else "awal": c.tolist()})
    if x := [n for n in pr["foto"] if n not in H]: print("dilewati, titik kurang dari 4:", ", ".join(x))
    if x := sorted(set(P) - percaya): print("hanya terlihat sekali, tidak dijadikan patokan:", ", ".join(x))
    Path("kamera.json").write_text(json.dumps(dict(kamera=K, titik={k: np.round(v, 2).tolist() for k, v in P.items() if k in percaya}), indent=1)); Path("titik.json").write_text(json.dumps(T))
    if buruk: print("BELUM LULUS, median lebih dari 1% ukuran benda:", ", ".join(buruk))
    if salah: print("BELUM LULUS, kamera tidak masuk akal:", ", ".join(salah))
    return bool(buruk or salah)
