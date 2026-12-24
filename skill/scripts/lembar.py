"""Lembar desain tiga tampak (depan, samping menghadap kiri, belakang) -> foto, kamera, dan garis luar untuk ukur dan cek.

Hanya untuk karakter fiksi atau desain baru. Tampaknya lurus tanpa perspektif, jadi kameranya dihitung langsung, tanpa titik ciri.
Titik nol model: X = tengah lebar, Y = tengah kedalaman, Z = 0 di tanah."""
import json, sys
from pathlib import Path
import cv2
import numpy as np
from scipy.spatial.transform import Rotation as R
from kamera import putaran, proyek

TAMPAK = {"depan": (0, -1, 0), "kiri": (1, 0, 0), "belakang": (0, 1, 0)}
JAUH = 50  # shortcut: fokus 50x lebar gambar sebagai pengganti kamera ortogonal, galat sekitar 0,2%; ganti kalau render.py mendukung ORTHO


def beda(D, B):
    """Bagian yang beda antara siluet depan dan belakang, dari yang terbesar. D dan B = topeng tampak, sudah dipotong ke kotaknya."""
    t = max(len(D), len(B)); tepi = []
    for m in (D, B[:, ::-1]):  # belakang dicermin supaya kiri dan kanannya sama dengan gambar depan
        m = cv2.resize(m, (m.shape[1], 400), interpolation=cv2.INTER_NEAREST); ada = m.any(1); tepi.append(np.where(ada, [m.argmax(1), m.shape[1] - m[:, ::-1].argmax(1)], np.nan))
    a, b = tepi; b = b + np.nanmedian(a.mean(0) - b.mean(0)); L, K = np.nan_to_num(100 * (a - b) / t) * [[-1], [1]]; lebih = L + K; O = []  # + berarti depan lebih lebar
    y = np.flatnonzero(abs(lebih) > 1.5)
    for g in np.split(y, np.flatnonzero(np.diff(y) > 6) + 1) if len(y) else []:
        if len(g) < 4: continue
        k, n, e = L[g].mean(), K[g].mean(), lebih[g].mean(); sisi = "kedua sisi" if min(abs(k), abs(n)) > .4 * max(abs(k), abs(n)) else "sisi " + ("kiri" if abs(k) > abs(n) else "kanan") + " gambar depan"
        O.append((abs(e) * len(g), f"ketinggian {100 - (g[-1] + 1) / 4:.0f}-{100 - g[0] / 4:.0f}% dari tanah, {sisi}: tampak {'depan' if e > 0 else 'belakang'} lebih lebar {abs(e):.1f}% tinggi"))
    return [x for _, x in sorted(O, reverse=True)[:4]]


def pisah(im):
    """Kotak dan topeng tiap tampak, dari latar polos. Mengembalikan juga daftar alasan lembar ditolak."""
    H, W = im.shape[:2]; tepi = np.concatenate([im[:6].reshape(-1, 3), im[-6:].reshape(-1, 3), im[:, :6].reshape(-1, 3), im[:, -6:].reshape(-1, 3)]).astype(int); latar = np.median(tepi, 0); salah = []
    if np.percentile(abs(tepi - latar).max(1), 99) > 20: salah.append("latar tidak polos, atau benda menyentuh tepi gambar")
    M = cv2.medianBlur((abs(im.astype(int) - latar).max(2) > 28).astype(np.uint8), 5); isi = np.flatnonzero(np.diff(np.r_[0, M.sum(0) > 2, 0])); V = []
    for a, b in zip(isi[::2], isi[1::2]):
        if b - a < W * .04: continue
        y = np.flatnonzero(M[:, a:b].any(1)); V.append((int(a), int(y[0]), int(b), int(y[-1]) + 1))
    if len(V) != 3: return V, M, salah + [f"terbaca {len(V)} tampak, harus 3 dan tidak saling menempel"]
    t = [v[3] - v[1] for v in V]
    if max(t) - min(t) > .01 * max(t): salah.append(f"tinggi tampak beda {100 * (max(t) - min(t)) / max(t):.1f}%, batas 1%: " + ", ".join(f"{n} {x} px" for n, x in zip(TAMPAK, t)))
    if np.ptp([v[3] for v in V]) > .01 * max(t): salah.append("garis tanah tidak sejajar: " + ", ".join(f"{n} {max(v[3] for v in V) - v[3]} px di atas yang terendah" for n, v in zip(TAMPAK, V)))
    def lebar(v): m = cv2.resize(M[v[1]:v[3], v[0]:v[2]], (v[2] - v[0], 400), interpolation=cv2.INTER_NEAREST); return np.where(m.any(1), m.shape[1] - m[:, ::-1].argmax(1) - m.argmax(1), 0)
    p = 100 * np.percentile(abs(lebar(V[0]) - lebar(V[2])), 95) / max(t)
    if p > 1.5: salah.append(f"siluet depan dan belakang beda {p:.1f}% tinggi, batas 1,5%" + "".join(f"\n    {x}" for x in beda(*(M[v[1]:v[3], v[0]:v[2]] for v in (V[0], V[2])))))
    return V, M, salah


def potongan(M, tinggi):
    """Garis luar otomatis, dibagi per seperlima tinggi supaya selisihnya terbaca per bagian."""
    G = {}; y = np.flatnonzero(M.any(1)); y0, y1 = y[0], y[-1] + 1
    for K in cv2.findContours(M, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
        K = K[:, 0]
        if len(K) < 60: continue
        z = np.clip((5 * (y1 - 1 - K[:, 1]) / (y1 - y0)).astype(int), 0, 4)
        for q in np.split(np.arange(len(K)), np.flatnonzero(np.diff(z)) + 1):
            if len(q) >= 25: n = f"z{z[q[0]] * 20}-{z[q[0]] * 20 + 20}%"; G[f"{n} {sum(k.startswith(n) for k in G) + 1}"] = K[q][::4].tolist()
    return G


def main(pr, berkas):
    im = cv2.imread(berkas)
    if im is None: sys.exit(f"gambar tidak terbaca: {berkas}")
    U = {u["sumbu"]: u for u in pr["ukuran"]}
    if not U.get("Z", {}).get("resmi"): sys.exit('isi "resmi" untuk tinggi (Z) di proyek.json dulu: lembar tidak punya skala')
    V, M, salah = pisah(im)
    if salah: print("LEMBAR DITOLAK, generate ulang:", *salah, sep="\n- "); return 1
    Z = U["Z"]["resmi"]; mm = Z / np.mean([v[3] - v[1] for v in V]); s = int(max(max(v[2] - v[0], v[3] - v[1]) for v in V) * 1.2); K = {}; T = {}; Path("ref").mkdir(exist_ok=True)
    for (n, ar), (x0, y0, x1, y1) in zip(TAMPAK.items(), V):
        geser = np.float32([[1, 0, s / 2 - (x0 + x1) / 2], [0, 1, s / 2 - (y0 + y1) / 2]]); satu = np.zeros_like(M); satu[y0:y1, x0:x1] = M[y0:y1, x0:x1]
        f = f"ref/{n}.png"; latar = [int(v) for v in np.median(im[:6].reshape(-1, 3), 0)]; bersih = np.where(cv2.dilate(satu, np.ones((9, 9), np.uint8))[..., None] > 0, im, np.uint8(latar))
        cv2.imwrite(f, cv2.warpAffine(bersih, geser, (s, s), borderValue=latar)); m = cv2.warpAffine(satu, geser, (s, s), flags=cv2.INTER_NEAREST)
        rot = putaran(ar); c = np.r_[np.log(JAUH * s), R.from_matrix(rot).as_rotvec(), -rot @ [0, 0, Z / 2] + [0, 0, JAUH * s * mm]]; garis = potongan(m, Z)
        P = np.array([(a, b, h) for a in (-Z / 5, Z / 5) for b in (-Z / 5, Z / 5) for h in (0, Z)], float); uv = proyek(np.tile(c, (8, 1)), P)[0] + s / 2
        K[n] = dict(file=f, peran="acuan", wh=[s, s], kamera=c.tolist(), median_px=0, median_mm=0); T[n] = dict(file=f, kamera=c.tolist(), garis=garis, titik=np.c_[P, uv].tolist()); pr["foto"][n] = dict(file=f, peran="acuan", arah=ar, titik={}, garis=garis)
    for a, v in (("X", V[0]), ("Y", V[1])):
        d = round((v[2] - v[0]) * mm, 1); isi = a in U and not U[a]["resmi"]; print(f"{a} dari lembar {d} mm" + (", dipakai sebagai ukuran desain" if isi else ""))
        if isi: U[a]["resmi"] = d
    b = pr["batas"]; b["p95_persen"] = min(b["p95_persen"], round(2 * Z / max(u["resmi"] for u in U.values() if u["resmi"]), 2))  # 2% tinggi: ekor atau sayap yang panjang tidak boleh melonggarkan batas kepala dan kaki
    Path("ref/garis-lembar.json").write_text(json.dumps(dict(p95_persen=b["p95_persen"], garis={n: t["garis"] for n, t in T.items()})))  # pembanding untuk ukur
    pr["asal"] = "desain"; Path("kamera.json").write_text(json.dumps(dict(kamera=K, titik={}), indent=1)); Path("titik.json").write_text(json.dumps(T)); Path("proyek.json").write_text(json.dumps(pr, indent=1, ensure_ascii=False))
    print(f"lembar lolos, {mm:.2f} mm per piksel, batas p95 {b['p95_persen']}% ukuran terpanjang. Kamera dan garis luar sudah ditulis: lewati r3d kamera, lanjut ke bentuk."); return 0
