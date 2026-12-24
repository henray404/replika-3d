"""Lima kamera, lampu akhir, kerapatan jala menurut kamera, dan penulisan adegan.json untuk "r3d potret"."""
import json
from pathlib import Path
import numpy as np
from .kulit import cKDTree, halus, sat

LEBAR_SENSOR = 36.


def kamera(dari, ke, fokus=None, lensa=85, f=8., skala_asli=1., ukuran=(1600, 1200), jauh=None, kunci=(-.75, .85, -.45), tepi=(.9, .7, .8), terang=(1., 1., .3), acuan=None):
    """Satu foto. dari, ke, fokus dalam mm. f = bukaan lensa sungguhan. skala_asli = ukuran hewan aslinya dibagi ukuran model: naga 12 m yang dimodelkan 600 mm berarti 20.
    Tanpa skala_asli, latar dan ekornya terlalu kabur dan hewan besar terbaca sebagai miniatur.
    Lampu kunci menyamping, tepi dari belakang; keduanya mengikuti kamera: (kanan, atas, menjauhi kamera). terang = kunci, tepi, isi. acuan = foto asli yang disandingkan di render/sanding.jpg."""
    dari, ke = np.array(dari, float), np.array(ke, float); v = sat(ke - dari); kn = sat(np.cross(v, [0, 0, 1.])); at = np.cross(kn, v); j = jauh or np.linalg.norm(ke - dari); e = (j / 100) ** 2 * 100; T = lambda c: (ke + sat(kn * c[0] + at * c[1] + v * c[2]) * j).tolist()
    return dict(dari=dari.tolist(), ke=ke.tolist(), fokus=np.array(ke if fokus is None else fokus, float).tolist(), lensa=lensa, f=f * skala_asli, ukuran=list(ukuran), lampu=[
        dict(nama="kunci", dari=T(kunci), ukuran=j * .22, daya=13. * e * terang[0], warna=[1., .94, .86]), dict(nama="tepi", dari=T(tepi), ukuran=j * .25, daya=5. * e * terang[1], warna=[.86, .93, 1.]), dict(nama="isi", dari=T((.6, .1, -.8)), ukuran=j * .8, daya=.25 * e * terang[2], warna=[.9, .95, 1.])], **(dict(acuan=str(acuan)) if acuan else {}))


def rapat(foto, piksel=1.3, kasar=3., paling_halus=.05, permukaan=None):
    """target(P) untuk kulit.rapatkan: panjang rusuk mm supaya satu segitiga kira-kira "piksel" di foto terdekat. Di luar semua bingkai, dan di sisi yang membelakangi kamera kalau permukaan=(v, n) diberikan, dipakai kasar."""
    po = cKDTree(permukaan[0]) if permukaan else None
    def target(P):
        H = np.full(len(P), float(kasar)); N = permukaan[1][po.query(P)[1]] if po else None
        for k in foto:
            d, ke = np.array(k["dari"]), np.array(k["ke"]); v = sat(ke - d); kn = sat(np.cross(v, [0, 0, 1.])); at = np.cross(kn, v); Q = P - d; z = np.maximum(Q @ v, 1e-3); w, h = k["ukuran"]; fp = k["lensa"] / LEBAR_SENSOR * max(w, h); luar = np.maximum(np.abs(Q @ kn) / z * fp / (w / 2), np.abs(Q @ at) / z * fp / (h / 2)); b = halus(luar, 1.05, 1.35)
            if N is not None: b = np.maximum(b, halus(-(sat(-Q) * N).sum(1), .15, .45))
            H = np.minimum(H, np.clip(z / fp * piksel, paling_halus, kasar) * (1 - b) + kasar * b)
        return H
    return target


def part(nama, npz, bahan, **par): return dict(nama=nama, npz=str(npz), bahan=bahan, par=par)


def adegan(ke, part, foto, hdri, kuat=.45, putar=0, latar="hdri", tabur=(), pajanan=0., gaya="Medium High Contrast", pantul=None):
    """Tulis adegan.json. foto = {nama: kamera(...)}. latar "hdri" = lingkungan asli yang kabur karena bukaan (bawaan); dua warna [bawah, atas] = studio polos, yang membuat hewan terbaca sebagai patung.
    kuat = terang HDRI untuk benda, pantul = untuk pantulan (bawaan sama dengan kuat). tabur = [{"titik": [[x, y, z, r], ...], "bahan": ..., "par": {}}] untuk gelembung dan butiran."""
    for p in [*(q["npz"] for q in part), hdri]:
        if not Path(p).is_file(): raise SystemExit(f"berkas adegan tidak ada: {p}")
    Path(ke).parent.mkdir(parents=True, exist_ok=True); Path(ke).write_text(json.dumps(dict(part=part, foto=foto, cahaya=dict(hdri=str(hdri), kuat=kuat, putar=putar, latar=latar, pantul=kuat if pantul is None else pantul), tabur=list(tabur), pajanan=pajanan, gaya=gaya)), encoding="utf-8")
