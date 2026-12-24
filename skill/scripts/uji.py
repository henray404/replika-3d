"""Cek semua alat dengan jawaban yang sudah diketahui, tanpa internet. Blender dipakai untuk beberapa render kecil.
uv run -q --no-project --with numpy --with scipy --with trimesh --with pillow --with opencv-python-headless python uji.py"""
import json, re, shutil, tempfile
from pathlib import Path
import cv2, numpy as np, trimesh
import cek_foto as c, pas_foto as p

d = Path(tempfile.mkdtemp()); o = d / "hasil"; o.mkdir()
def model(t):  # kapsul: digemukkan t mm berarti permukaannya maju persis t mm di semua sisi
    m = trimesh.creation.capsule(height=80, radius=25 + t, count=[64, 64]); m.vertices[:, 2] -= m.bounds.mean(0)[2]; return m
kam, tengah = np.array([np.log(1500), 2.4, .3, .2, 5, -8, 320.]), np.array([500., 500])
S = c.siluet(model(0), kam, tengah, (1000, 1000))
cv2.imwrite(str(d / "f.png"), np.where(S[..., None] > 0, 40, 210).astype(np.uint8).repeat(3, 2))
P = np.array([(x, y, z) for x in (-20, 20) for y in (-15, 15) for z in (-40, 10, 50)], float)
K = max(cv2.findContours(S, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)[::15, 0] + 3  # jiplakan sengaja meleset 3 px
(d / "t.json").write_text(json.dumps({"f": {"file": "f.png", "titik": np.c_[P, c.proyeksi(kam, P, tengah)[0]].tolist(), "garis": {"tepi": K.tolist()}}}))
foto = json.loads((d / "t.json").read_text())["f"]
for t in (0, 2, -2):
    model(t).export(d / "m.stl"); h = c.nilai("f", foto, d, d / "m.stl", o)
    r = float(re.search(r"tepi: rata2 (\S+),", h)[1]); print(f"gemuk {t:+d} mm, terbaca {r:+.2f}")
    assert abs(r - t) < .4, h
sdf = lambda t: lambda x, y, z: np.sqrt(x * x + y * y + np.maximum(abs(z) - 40, 0) ** 2) - 25 - t
T = p.sinar(o / "f.npz", [(0, 0, -40), (0, 0, 0), (0, 0, 40)], 60, 361)
for t in (0, 2):
    r = np.median(p.sisa_foto(sdf(t), T)); print(f"SDF gemuk {t} mm, sisa {r:+.2f}"); assert abs(r + t) < .4

# kalibrasi: 6 foto buatan, hanya satu jarak yang diketahui, satu foto disisihkan
import kamera as km
from scipy.spatial.transform import Rotation as R
rng = np.random.default_rng(3); X = {f"t{i}": rng.uniform([200, -2000, 0], [900, 2000, 1400]) for i in range(16)}; X["a"], X["b"] = np.array([800., -1400, 300]), np.array([800., 1400, 300]); foto = {}
for n, ar, f in (("kanan", (1, 0, .1), 1.6), ("depan", (.1, -1, .1), 4), ("dep34", (.7, -1, .2), 1.5), ("bel34", (.8, 1, .3), 2), ("atas", (.3, -.4, 1), 3), ("uji", (1, -.5, .3), 2)):
    M = R.from_rotvec(rng.normal(0, .06, 3)).as_matrix() @ km.putaran(ar); c = np.r_[np.log(f * 3000), R.from_matrix(M).as_rotvec(), -M @ [0, 0, 700] + [50, -80, f * 7000]]
    Q = {k + s: v * [-1 if s else 1, 1, 1] for k, v in X.items() for s in ("", "-") if s == "" or n in ("depan", "atas")}
    uv = km.proyek(np.tile(c, (len(Q), 1)), np.array(list(Q.values())))[0] + [1500, 1000] + rng.normal(0, .5, (len(Q), 2)); foto[n] = dict(arah=ar, wh=[3000, 2000], peran="ujian" if n == "uji" else "acuan", titik=dict(zip(Q, uv.tolist())))
P3, H, E, _ = km.kalibrasi(foto, {"a": [None, -1400, 300], "b": [None, 1400, 300]}, [4000]); s3 = max(np.linalg.norm(P3[k] - X[k]) for k in X); e = max(np.median(list(E[n].values())) for n in E)
print(f"kalibrasi: titik 3D meleset maks {s3:.1f} dari 4000 mm, foto terburuk median {e:.2f} px"); assert s3 < 8 and e < 1.5 and "uji" in H

# unduh: sumber pertama menetes sangat pelan, sumber kedua sehat
import http.server, os, threading, time
import proyek as pj
gbr = cv2.imencode(".jpg", rng.integers(0, 255, (700, 900, 3), np.uint8))[1].tobytes()
class Server(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.end_headers()
        try:
            if "macet" in self.path:
                for _ in range(100): self.wfile.write(b"x"); self.wfile.flush(); time.sleep(.1)
            else: self.wfile.write(gbr)
        except OSError: pass
sv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server); threading.Thread(target=sv.serve_forever, daemon=True).start(); u = f"http://127.0.0.1:{sv.server_port}/"
os.chdir(d); pj.baru("p", "uji"); os.chdir("p"); pj.WAKTU = Path("waktu.jsonl"); pj.ambil.__defaults__ = (1, 40_000_000); t = time.time()
assert not pj.unduh({"sumber": {"depan": [u + "macet", u + "ok"]}}) and Path("ref/depan.jpg").read_bytes() == gbr and time.time() - t < 4
assert pj.unduh({"sumber": {"x": [u + "macet"]}})  # semua sumber gagal harus dilaporkan

# mode dipilih saat membuat proyek, dan PNG transparan diratakan ke latar kontras dengan aslinya disimpan
os.chdir(d); pj.baru("c", "uji", "cepat"); assert [json.loads(Path(x, "proyek.json").read_text())["mode"] for x in "pc"] == ["hemat", "cepat"]
try: pj.baru("x", "uji", "kilat"); raise AssertionError("mode salah harus ditolak")
except SystemExit: assert not Path("x").exists()
os.chdir("p"); pj.WAKTU = Path("waktu.jsonl"); al = np.zeros((700, 900, 4), np.uint8); al[200:500, 200:700] = (30, 40, 50, 255); cv2.imwrite("ref/alfa.png", al); b0 = Path("ref/alfa.png").read_bytes(); pj.ratakan("ref/alfa.png")
im = cv2.imread("ref/alfa.png", -1); assert im.shape == (700, 900, 3) and im[0, 0].min() > 200 and im[300, 300].tolist() == [30, 40, 50] and Path("ref/asli/alfa.png").read_bytes() == b0
al[..., 3] = 255; cv2.imwrite("ref/penuh.png", al); b0 = Path("ref/penuh.png").read_bytes(); pj.ratakan("ref/penuh.png"); pj.ratakan("ref/alfa.png"); assert Path("ref/penuh.png").read_bytes() == b0 and not Path("ref/asli/penuh.png").exists()

# sumbu dan satuan GLB, part yang dikecualikan dari ukuran, lalu syarat ukuran
b = trimesh.creation.box((.2, .1, .4)); b.apply_translation((0, .05, .1)); q = trimesh.creation.box((.5, .01, .01)); sc = trimesh.Scene(); sc.add_geometry(b, node_name="Bodi", geom_name="Bodi"); sc.add_geometry(q, node_name="Spion kiri", geom_name="Spion"); sc.export("m.glb")
m = pj.muat({"model": "m.glb"}); assert np.allclose(m["Bodi"].bounds, [[-100, -300, 0], [100, 100, 100]], atol=.01) and "Spion kiri" in m

# catatan waktu: hanya maju, tahap yang ditutup punya jam mulai dan selesai
pj.tahap("detail"); pj.tahap("bentuk", True); pj.tahap("selesai"); L = [x for x in pj.catatan() if "detik" in x]; assert [x["tahap"] for x in L] == ["referensi", "detail"] and all(x["mulai"] and x["selesai"] for x in L)

# lembar desain: benda tidak simetris depan-belakang, tampak lurus, tinggi 200 mm; gemuk 3 mm harus terbaca, lembar pincang harus ditolak
import contextlib, io, lembar as lb, cek_foto as cf
def benda(t):
    a = trimesh.creation.icosphere(4, 60 + t); a.apply_translation((0, 0, 80)); b = trimesh.creation.icosphere(4, 35 + t); b.apply_translation((0, -40, 165)); return trimesh.util.concatenate([a, b])
def gambar(f, pincang=1.):
    I = np.full((500, 1500, 3), 255, np.uint8)
    for i, (n, ar) in enumerate(lb.TAMPAK.items()):
        m = benda(0); q = m.vertices @ km.putaran(ar).T * 2 * (pincang if i == 1 else 1); q = np.round((q[:, :2] + [250 + 500 * i, 460]) * 8).astype(np.int32)
        for t in q[m.faces]: cv2.fillConvexPoly(I, t, (60, 90, 160), shift=3)
    cv2.imwrite(f, I)
pr = lambda: {"model": "b.stl", "ukuran": [dict(nama=n, sumbu=a, resmi=r, tanpa=[]) for n, a, r in (("lebar", "X", None), ("panjang", "Y", None), ("tinggi", "Z", 180))], "batas": {"ukuran_persen": 1.5, "p95_persen": 1.}, "foto": {}}
gambar("l.png"); gambar("pincang.png", 1.05); assert lb.main(pr(), "pincang.png") == 1 and lb.main(pr(), "l.png") == 0
# penolakan harus menyebut ketinggian dan sisinya: tonjolan di kiri gambar depan, setinggi 40-60%, tidak ada di belakang
I = cv2.imread("l.png"); m = (I.min(2) < 250); y = np.flatnonzero(m[:, :500].any(1)); a0, a1 = (int(y[-1] - f * np.ptp(y)) for f in (.6, .4)); I[a0:a1, 100:250] = (60, 90, 160); cv2.imwrite("sisi.png", I); h = lb.pisah(I)[2]; print("lembar pincang:", *h); assert len(h) == 1 and "ketinggian 40-60%" in h[0] and "kiri gambar depan" in h[0] and "depan lebih lebar" in h[0]
I = cv2.imread("pincang.png"); I[:, 500:1000] = np.roll(I[:, 500:1000], -20, 0); h = " ".join(lb.pisah(I)[2]); assert "kiri 379 px" in h and "kiri 22 px di atas yang terendah" in h, h
# titik lembar yang dibuang dan batas yang dilonggarkan: gagal tanpa alasan, tetap tercetak dengan alasan. Benda panjang mendapat batas dari tingginya
q = pr(); q["ukuran"][1]["resmi"] = 900; lb.main(q, "l.png"); assert q["batas"]["p95_persen"] == .4, q["batas"]
T = json.loads(Path("titik.json").read_text()); assert pj.lembar_utuh(q, T) == []; k = next(iter(T["kiri"]["garis"])); T["kiri"]["garis"][k] = T["kiri"]["garis"][k][5:]; assert pj.lembar_utuh(q, T) == ["lembar kiri"]
q["batas"]["p95_persen"] = 1.5; assert pj.lembar_utuh(q, T) == ["lembar kiri", "lembar batas"]; q["alasan"] = {"kiri": "ujung ekor beda tinggi di dua tampak", "batas": "x"}
with contextlib.redirect_stdout(io.StringIO()) as h: assert pj.lembar_utuh(q, T) == []
assert "5 dari" in h.getvalue() and "Alasan: ujung ekor" in h.getvalue(); lb.main(pr(), "l.png")
# titik nol lembar: tengah kotak luar, tanah Z = 0 (bola bawah menyentuh Z = 20 sebelum digeser)
def selisih(t):
    m = benda(t); m.apply_translation((0, -(benda(0).bounds.mean(0)[1]), -20)); m.export("b.stl"); T = json.loads(Path("titik.json").read_text()); ada = []
    for n in T:
        with contextlib.redirect_stdout(io.StringIO()): cf.nilai(n, T[n], Path("."), "b.stl", o)
        z = np.load(o / f"{n}.npz"); ada += [z[k] for k in z.files if k.startswith("selisih_")]
    return np.median(np.concatenate(ada))
for t in (0, 3):
    r = selisih(t); print(f"lembar: gemuk {t} mm, terbaca {r:+.2f}"); assert abs(r - t) < .6

# pencocok otomatis dengan garis dari lembar: dua bola harus kembali ke ukuran benarnya. Foto ujian yang garisnya ngawur tidak boleh berpengaruh atau dipilih
import subprocess, sys
def r3d(*a): return subprocess.run([sys.executable, pj.__file__, *a], capture_output=True, text=True)
j = json.loads(Path("proyek.json").read_text()); T = json.loads(Path("titik.json").read_text()); ng = {"z": [[10, 10], [60, 15], [90, 90]]}; j["foto"]["palsu"] = dict(j["foto"]["depan"], peran="ujian", garis=ng); T["palsu"] = dict(T["depan"], garis=ng); j["batas"]["p95_persen"] = 1.5; Path("proyek.json").write_text(json.dumps(j)); Path("titik.json").write_text(json.dumps(T))
Path("bentuk.py").write_text("""import numpy as np
PARAM = {"r": ([50, 45], 20, 80), "y": ([0, -20], -60, 60), "z": ([70, 130], 0, 200)}
def sdf(p, x, y, z): return np.minimum(*(np.sqrt(x * x + (y - b) ** 2 + (z - c) ** 2) - a for a, b, c in zip(p["r"], p["y"], p["z"])))
"""); h = h0 = r3d("pas"); assert h.returncode == 0, h.stdout + h.stderr[-2000:]
q = json.loads(Path("param.json").read_text()); print("pas dari lembar:", q); assert np.allclose(q["r"] + q["y"] + q["z"], [60, 35, 7.5, -32.5, 60, 145], atol=.6); h = r3d("pas", "palsu"); assert h.returncode == 1 and "ujian" in h.stderr
assert "putaran 1/3 langkah 1" in h0.stdout and "detik lagi" in h0.stdout  # kemajuan tampil
Path("param.json").unlink()

# pas: permukaan halus, ukuran sama dengan jala, batas menurut modelnya sendiri
import pas
Path("bentuk_uji.py").write_text("""import numpy as np
PARAM = {"a": ([0.] * 9, -5, 5)}
def sdf(p, x, y, z):  # bantal yang atapnya bisa bergelombang, dengan tumit tipis 0,6 mm di bawahnya
    a = np.maximum(np.maximum(abs(x) - 20, abs(y) - 20), np.maximum(z - 40 - np.interp(y, np.linspace(-20, 20, 9), p["a"]), -z)); return np.minimum(a, np.maximum(np.maximum(abs(x + 6) - .3, abs(y - 3) - 4), np.maximum(-5 - z, z - 1)))
""")
rg = (np.array([0., 0, 60]), 200.); pas.siapkan("bentuk_uji.py", [], [], [("a", 0, 9, (9,))], {"m": rg}); bt = pas.kotak(np.zeros(9), "m"); rg = (bt.mean(0), 45.); pas.G["ruang"] = {"m": rg}; bt = pas.kotak(np.zeros(9), "m"); print("kotak bentuk kecil di proyek besar:", bt.round(2).tolist()); assert np.allclose(bt, [[-20, -20, -5], [20, 20, 40]], atol=.05)
gl = lambda a: np.sqrt((pas.gelombang(lambda x, y, z: pas.G["m"].sdf({"a": np.array(a)}, x, y, z), pas.kisi(lambda x, y, z: pas.G["m"].sdf({"a": np.array(a)}, x, y, z), rg)) ** 2).sum()); r0, r1 = gl([0.] * 9), gl([0, 2, 0, 2, 0, 2, 0, 2, 0]); print(f"gelombang rata {r0:.2f}, bergelombang {r1:.2f}"); assert r1 > r0 + 5
ps = {"model": "besar.glb", "ukuran": [dict(sumbu="Y", resmi=200), dict(sumbu="Z", resmi=50, model="kecil.glb")]}; assert [cf.skala(ps, *x) for x in (("besar.glb", 199), ("kecil.glb", 49.9), ("kecil.glb", 400), ("lain.glb", 70))] == [200, 50, 200, 70]

# kamera tidak masuk akal: kamera sehat diam, sedangkan terbalik, fokus terlalu pendek, jarak terlalu jauh, dan titik sebidang dilaporkan
f0 = dict(arah=(1, -1, .5), wh=[3000, 2000]); kubus = np.array([(x, y, z) for x in (-50, 50) for y in (-50, 50) for z in (0, 80)], float); datar = kubus * [1, 1, 0]
cm = lambda ar, f=1.5: np.r_[np.log(f * 3000), R.from_matrix(km.putaran(ar)).as_rotvec(), 0, 0, 500]
def lapor(*a): x, y = km.periksa(*a); return " ".join(x), " ".join(y)
assert lapor(f0, cm((1, -1, .5)), kubus, 500, 100) == ("", "")
assert "terbalik" in lapor(f0, cm((-1, 1, .5)), kubus, 500, 100)[0] and "fokus" in lapor(f0, cm((1, -1, .5), .2), kubus, 500, 100)[0]
assert "jarak" in lapor(f0, cm((1, -1, .5)), kubus, 6500, 100)[1] and "sebidang" in lapor(f0, cm((1, -1, .5)), datar, 500, 100)[1] and lapor(dict(f0, fokus="hp"), cm((1, -1, .5)), datar, 500, 100)[1] == ""

# fokus bersama: foto datar dari depan tidak bisa menentukan fokusnya sendiri, tetapi bisa meminjam dari foto serong dan juga ke foto ujian
Y = {f"d{i}": np.array([*rng.uniform(-100, 100, 2), 0]) for i in range(9)} | {f"k{i}": rng.uniform([-100, -100, 0], [100, 100, 90]) for i in range(9)}; fb = {}
for n, ar in (("datar", (0, -.02, 1)), ("serong", (.8, -1, .7)), ("sisi", (-.9, -.6, .5)), ("uji", (.2, -1, .6))):
    M = km.putaran(ar); c = np.r_[np.log(1.3 * 3000), R.from_matrix(M).as_rotvec(), -M @ [0, 0, 40] + [5, -8, 420]]; Q = {k: v for k, v in Y.items() if n != "datar" or k[0] == "d"}
    uv = km.proyek(np.tile(c, (len(Q), 1)), np.array(list(Q.values())))[0] + [1500, 1000] + rng.normal(0, 1, (len(Q), 2)); fb[n] = dict(arah=ar, wh=[3000, 2000], fokus="hp", peran="ujian" if n == "uji" else "acuan", titik=dict(zip(Q, uv.tolist())))
_, H, _, _ = km.kalibrasi(fb, {"d0": Y["d0"].tolist(), "d1": Y["d1"].tolist()}, [200]); fk = [np.exp(H[n][0]) for n in fb]; print("fokus bersama:", *(f"{x:.0f}" for x in fk), "seharusnya 3900"); assert np.ptp(fk) < 1e-6 * fk[0] and abs(fk[0] / 3900 - 1) < .03

# jarak yang tidak terkunci: tanpa fokus bersama, foto yang hanya punya titik sebidang harus ketahuan walau median kecil, sedangkan foto serong tidak
for f in fb.values(): f.pop("fokus")
gy = {}; _, H, E, _ = km.kalibrasi(fb, {"d0": Y["d0"].tolist(), "d1": Y["d1"].tolist()}, [200], gy); print("goyah:", {n: f"{x:.0%}" for n, x in gy.items()}); assert gy["datar"] > .2 > max(gy["serong"], gy["sisi"]) and np.median(list(E["datar"].values())) < 2
assert "tidak terkunci" in lapor(f0, cm((1, -1, .5)), kubus, 500, 100, gy["datar"])[1]

# percobaan yang diam tidak boleh lulus, kecuali yang memang diperiksa supaya tetap di tempat
import ast
U = {}; exec(compile(ast.Module([n for n in ast.parse(Path(pj.__file__).with_name("uji_coba.py").read_text(encoding="utf-8")).body if isinstance(n, ast.FunctionDef) or isinstance(n, ast.Assign) and n.targets[0].id == "WAJIB"], []), "uji_coba", "exec"), U)
bk, tt = dict(jenis="putar", id="tutup", derajat=110, lulus={"antiGuling": True}), dict(jenis="putar", id="tutup", derajat=2)
assert U["diam"](bk, 0, .3) and not U["diam"](bk, 0, 107) and U["lawan"]([bk, tt], bk) is tt and U["lawan"]([bk], bk) is None and U["diam"](dict(jenis="dorong"), 0, 0) and not U["diam"](dict(jenis="dorong", lulus={"geser": 5}), 0, 0)

J = U["jauh"]; rd, tk = dict(jenis="engsel", induk="badan"), dict(jenis="geser", batas=[0, .7], induk="badan"); pt, dr = dict(jenis="putar", derajat=180), dict(jenis="dorong")
assert "8.0 dari 180.0" in J(pt, rd, [0, 0, 8], 0) and not J(pt, rd, [0, -1, 171], 0) and "700.0 dari 180.0" in J(pt, rd, [0, 0, 700], 0) and not J(dict(jenis="putar", derajat=-15), rd, [0, -14.2, 0], 0)
assert "0.10 dari 0.70 mm" in J(dr, tk, [0, 0, .1], 0) and "badan ikut terdorong 54 mm" in J(dr, tk, [0, 0, .7], 54) and not J(dr, tk, [0, 0, .7], 1) and not J(dict(dr, lulus={"geser": 60}), tk, [0, 0, .7], 54) and not J(dr, {}, None, 900)

# cek_foto menolak pose terbalik: titik sebidang dari depan cocok untuk dua pose, "awal" memilih yang benar
ck = np.r_[np.log(1500), R.from_matrix(km.putaran((0, -.75, .66))).as_rotvec(), 0, 0, 20000.]; pd = np.array([(x, y, 0) for x in (-90, 0, 90) for y in (-60, 0, 60)], float) * 20; Tt = np.c_[pd, cf.proyeksi(ck, pd, tengah)[0]]
balik = np.r_[ck[0], R.from_matrix(km.putaran((0, .75, .66)) * [[-1], [-1], [1]]).as_rotvec(), ck[4:]]
for aw in (ck, balik): h = cf.kamera(Tt, tengah, 1000, aw)[0]; assert cf.pandang(h) @ cf.pandang(aw) > .5

# warna GLB: abu-abu gelap harus kembali ke angka semula, tekstur dan bahan lain tidak tersentuh
import warna_glb as wg
def bahan(f): b = Path(f).read_bytes(); assert int.from_bytes(b[8:12], "little") == len(b); return {m["name"]: m["pbrMetallicRoughness"]["baseColorFactor"] for m in json.loads(b[20:20 + int.from_bytes(b[12:16], "little")])["materials"]}
sc = trimesh.Scene()
for n, w in (("hitam", [10, 11, 12, 128]), ("lain", [200, 100, 50, 255])): q = trimesh.creation.box((.1, .1, .1)); q.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(name=n, baseColorFactor=w)); sc.add_geometry(q, node_name=n, geom_name=n)
sc.export("w.glb"); lama = bahan("w.glb"); wg.warna("w.glb", {"hitam": "#17181a"}); br = bahan("w.glb"); assert np.allclose(br["hitam"][:3], [((x / 255 + .055) / 1.055) ** 2.4 for x in (23, 24, 26)]) and br["hitam"][3] == lama["hitam"][3] and br["lain"] == lama["lain"] and len(trimesh.load("w.glb").geometry) == 2
try: wg.warna("w.glb", {"salah nama": "#000000"}); raise SystemExit("nama bahan salah harus ditolak")
except ValueError: pass

# dua pose dalam satu proyek, dan kamera di bawah lantai: foto "buka" memakai model kedua, "bawah" dilihat dari bawah
def balok(f, tinggi):
    q = trimesh.creation.box((.1, tinggi, .08)); q.apply_translation((0, tinggi / 2, 0)); q.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(name="abu", baseColorFactor=[150, 150, 150, 255])); trimesh.Scene({"Badan": q}).export(f)
balok("model.glb", .02); balok("buka.glb", .06); Fp, Kp, Tp = {}, {}, {}
for n, ar, tg, mdl in (("tutup", (.5, -1, .6), 20, None), ("buka", (.5, -1, .6), 60, "buka.glb"), ("bawah", (.3, -.4, -1), 20, None)):
    M = km.putaran(ar); c0 = np.r_[np.log(900), R.from_matrix(M).as_rotvec(), -M @ [0, 0, 20] + [0, 0, 300]]; q = trimesh.creation.box((100, 80, tg)); q.apply_translation((0, 0, tg / 2)); s0 = cf.siluet(q, c0, np.array([300., 300]), (600, 600))
    cv2.imwrite(f"ref/{n}.png", np.where(s0[..., None] > 0, 40, 210).astype(np.uint8).repeat(3, 2)); gt = {"tepi": max(cv2.findContours(s0, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)[::8, 0].tolist()}; sd = np.array([(x, y, z) for x in (-50, 50) for y in (-40, 40) for z in (0, 20)], float); px = cf.proyeksi(c0, sd, np.array([300., 300]))[0]
    Fp[n] = dict(file=f"ref/{n}.png", garis=gt, titik={}) | ({"model": mdl} if mdl else {}); Tp[n] = dict(file=f"ref/{n}.png", garis=gt, titik=np.c_[sd, px].tolist(), kamera=c0.tolist()); Kp[n] = dict(file=f"ref/{n}.png", peran="acuan", wh=[600, 600], kamera=c0.tolist())
Path("titik.json").write_text(json.dumps(Tp)); Path("kamera.json").write_text(json.dumps({"kamera": Kp})); Path("render").mkdir(exist_ok=True)
pp = {"model": "model.glb", "batas": {"ukuran_persen": .5, "p95_persen": 1.5}, "foto": Fp, "ukuran": [dict(nama="tinggi", sumbu="Z", resmi=20, tanpa=[]), dict(nama="terbuka", sumbu="Z", resmi=60, tanpa=[], model="buka.glb"), dict(nama="lebar", sumbu="X", resmi=100, tanpa=[])]}
def ukur(): Path("proyek.json").write_text(json.dumps(pp)); return subprocess.run([sys.executable, pj.__file__, "ukur"], capture_output=True, text=True)
h = ukur(); assert h.returncode == 0, h.stdout + h.stderr[-2000:]
Fp["buka"].pop("model"); h = ukur(); assert h.returncode == 1 and "buka" in h.stdout.split("BELUM LULUS")[0].splitlines()[-1], h.stdout; Fp["buka"]["model"] = "buka.glb"  # pose yang salah harus ketahuan
# jala berlubang: tepi terbuka, lubang tembus yang jalanya tetap rapat, lembaran stiker, dan sisi terbuka yang tertutup part lain
kt = trimesh.creation.box((100, 80, 20)).subdivide_to_size(6); tri = lambda *M: np.vstack([m.triangles for m in M]); bl = kt.copy(); bl.update_faces(~((bl.triangles_center[:, 2] > 9.9) & (np.linalg.norm(bl.triangles_center[:, :2], axis=1) < 12))); x = pj.lubang(bl, 3, tri(bl)); assert not pj.lubang(kt, 3, tri(kt)) and len(x) == 1 and 15 < x[0][0] < 40 and np.allclose(x[0][1], [0, 0, 10], atol=2)
st = trimesh.Trimesh(*trimesh.triangles.to_kwargs(kt.triangles[kt.triangles_center[:, 2] > 9.9]).values()); tp = trimesh.creation.box((200, 200, 2)); tp.apply_translation((0, 0, 30)); assert not pj.lubang(st, 3, tri(st)) and not pj.lubang(bl, 3, tri(bl, tp)) and not pj.lubang(trimesh.Trimesh([[0, 0, 0], [9, 0, 0], [0, 9, 0]], [[0, 1, 2]]), 3, tri(tp))
Path("bentuk.py").write_text("PARAM = {'h': (20, 5, 40)}\nimport numpy as np\ndef sdf(p, x, y, z, pose): h = 60 if pose == 'buka.glb' else p['h']; return np.maximum(np.maximum(abs(x) - 50, abs(y) - 40), abs(z - h / 2) - h / 2)\n"); Path("param.json").write_text('{"h": 20}'); h = ukur(); assert h.returncode == 0, h.stdout + h.stderr[-2000:]
bk = [trimesh.creation.box(bounds=q) for q in (((-.05, 0, -.04), (.01, .02, .04)), ((.035, 0, -.04), (.05, .02, .04)), ((.01, 0, -.04), (.035, .02, -.02)), ((.01, 0, .02), (.035, .02, .04)))]; b0 = Path("model.glb").read_bytes(); trimesh.Scene(dict(zip("abcd", bk))).export("model.glb"); h = ukur(); assert h.returncode == 1 and "BERLUBANG: permukaan bentuk.py" in h.stdout, h.stdout + h.stderr[-2000:]
Path("model.glb").write_bytes(b0); Path("param.json").unlink()
Path("bentuk.py").write_text("""import trimesh
PARAM = {"lebar": (80, 60, 130), "dalam": (95, 50, 120), "tinggi": (30, 5, 40), "buka": (45, 30, 90)}
def jala(p, pose):
    m = trimesh.creation.box((p["lebar"], p["dalam"], p["buka" if pose == "buka.glb" else "tinggi"])); m.apply_translation((0, 0, -m.bounds[0][2])); return m
"""); Path("proyek.json").write_text(json.dumps(pp)); h = r3d("pas"); assert h.returncode == 0, h.stdout + h.stderr[-2000:]
q = json.loads(Path("param.json").read_text()); print("pas dari jala, dua pose:", q); assert np.allclose([q[k] for k in ("lebar", "dalam", "tinggi", "buka")], [100, 80, 20, 60], atol=.8)
pj.lihat(pp, ["0,0", "90,0"]); g = cv2.imread("render/lihat.jpg").astype(float); assert g.shape == (675, 1800, 3) and abs(g[:, :900] - g[:, 900:]).max() > 40  # lebar 100 dari depan, 80 dari samping
Fp["bawah"]["warna"] = {"abu": [280, 280, 320, 320]}; pj.warna(pp, ["buka", "bawah"]); g = cv2.imread("render/warna_bawah.png").astype(float)
assert g[220:260, 220:260].mean() > 40, "render dari bawah lantai gelap"; assert abs(g[220:260, 220:260].mean() - g[:20, :20].mean()) > 5, "benda tidak terlihat dari bawah"
# jiplakan kasar yang meleset sampai 6 px harus menempel ke tepi
sq = np.array(Fp["bawah"]["garis"]["tepi"], float); Fp["bawah"]["kasar"] = {"sisi": [[200, 214], [300, 204], [400, 215]]}; im = np.full((600, 600, 3), 210, np.uint8); im[210:] = 40; cv2.imwrite("ref/bawah.png", im); pj.jiplak(pp, "bawah", 15); assert abs(np.array(Fp["bawah"]["garis"]["sisi"])[:, 1] - 209.5).max() < 1.2
# makhluk: contoh kepala kadal di jala kasar, dua elemen, model panel, lalu satu render sangat kecil dengan lingkungan buatan
mk = d / "mk"; mk.mkdir(); os.chdir(mk); Path("proyek.json").write_text('{"foto": {}}'); kd = str(Path(pj.__file__).parents[1] / "contoh/kepala-kadal/kepala.py"); lt = np.full((64, 128, 3), .6, np.float32); lt[32:] = .15; cv2.imwrite("langit.hdr", lt); cv2.imwrite("acuan.png", np.full((60, 80, 3), 90, np.uint8))
h = r3d("makhluk", kd, "langit.hdr", "es", "kasar"); assert h.returncode == 0, h.stdout + h.stderr[-2000:]; es = dict(np.load("bagian/kulit.npz")); h = r3d("makhluk", kd, "langit.hdr", "api", "kasar", "panel"); assert h.returncode == 0, h.stdout + h.stderr[-2000:]; api = dict(np.load("bagian/kulit.npz"))
assert es["embun"].max() > .5 and es["suhu"].max() == 0 and api["suhu"].max() > .5 and .001 < (api["suhu"] > .1).mean() < .25 and "embun" not in api
bh = Path("model.glb").read_bytes(); bh = json.loads(bh[20:20 + int.from_bytes(bh[12:16], "little")]); m = next(x for x in bh["materials"] if x["name"] == "kulit"); assert {"normalTexture", "emissiveTexture", "occlusionTexture"} <= set(m) and {x["name"] for x in bh["nodes"]} >= {"Kulit", "Mata"}
Path("alat.py").write_text("""import numpy as np
from makhluk import foto as F, kulit as K, organ as O, panggang as G
bola = lambda P: np.linalg.norm(P, axis=1) - 10; v, t = K.jala_kasar(bola, [-12] * 3, [12] * 3, 1.); n = K.normal(v, t); assert abs(np.linalg.norm(v, axis=1) - 10).max() < .02 and (n * v).sum(1).min() > 0
k = F.kamera((60, 0, 0), (0, 0, 0), ukuran=(400, 300)); v2, t2 = K.rapatkan(v, t, F.rapat([k], 4, kasar=5., permukaan=(v, n))); dk = v2[t2].mean(1)[:, 0]; assert (dk > 5).sum() > 4 * (dk < -5).sum()  # rapat hanya di sisi yang menghadap kamera
e = np.sort(t2[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1); assert (np.unique(e, axis=0, return_counts=True)[1] == 2).all()  # tetap tertutup
uk = lambda P: np.full(len(P), 1.5); P, S = K.sebar(v, t, uk); P = K.tertibkan(P, S, v, n); assert K.periksa_sisik(S, 100) and not K.periksa_sisik(S, 20)
H, A = K.tumbuhkan(v2, K.normal(v2, t2), K.Sisik(P, S, np.tile([0., 0, 1], (len(P), 1))), uk); w, r = K.cat(v2, K.normal(v2, t2), A, dict(gelap="#222222", tengah="#555555", terang="#999999", perut="#aaaaaa", alur="#111111", aus="#bbbbbb")); w2, r2, x = K.elemen(None, v2, None, A, w, r); assert w2 is w and r2 is r and not x["suhu"].any() and H.max() < .8
g = np.c_[np.linspace(0, 60, 30), np.zeros((30, 2))]; gv, gt, _ = O.deret_gigi(g, (0, 0, 1), (0, -1, 0), 16, 20, 100, benih=1); q = [np.ptp(x[:, 2]) for x in np.split(gv, len(gv) // (28 * 44 + 2))]; print("tinggi gigi:", *(f"{x:.1f}" for x in q)); assert max(q) < 9 and min(q) < .5 * max(q) and np.std(q) > .8  # permintaan 20 mm dibatasi 7% kepala, dan tidak seragam
for f in (O.cakar([(0, 0, 0), (0, 5, 3), (0, 10, 0)], [2, 1.6]), O.tanduk([(0, 0, 0), (0, 5, 3), (0, 10, 5)], [2, 1.5]), O.pecahan((0, 0, 0), (0, 0, 10), 2, elemen="api"), O.gigi([(0, 0, 0), (0, 1, 3), (0, 2, 6)], 1)):
    a, b, c = f; e = np.sort(b[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1); assert (np.unique(e, axis=0, return_counts=True)[1] == 2).all() and {"warna", "kasar"} <= set(c) and all(len(z) == len(a) and np.isfinite(z).all() for z in c.values())
b = O.pecahan((0, 0, 0), (0, 0, 10), 2)[2]["beku"]; print(f"es: {b.mean():.0%} buram"); assert b.mean() < .3 and len(O.isi_es((0, 0, 0), (0, 0, 10), 2)[3]) == 30
s = O.selaput([(0, 0, 0), (0, 0, 40)], [(0, 0, 0), (30, 0, 30)], 60, 50)[2]["tembus"]; assert s.mean(1).std() > .3 * s.mean()  # tidak rata
x = K.elemen("es", v2, K.normal(v2, t2), A, w, r, retak=.8)[2]; assert x["suhu"].max() > .3 and not K.elemen("es", v2, K.normal(v2, t2), A, w, r)[2]["suhu"].any()  # retakan dingin hanya kalau diminta
for a, b, _ in O.bola_mata(np.zeros(3), np.eye(3), 4, n=20, m=30): assert len(np.unique(a.round(6), axis=0)) == len(a) == 19 * 30 + 1 and np.linalg.norm(K.normal(a, b), axis=1).min() > .99  # satu titik di kutub
gusi = lambda P: P[:, 2]; g = np.c_[np.linspace(0, 60, 30), np.zeros(30), np.linspace(-3, 4, 30)]; N_ = 28 * 44 + 2
def akar(**k): x = O.deret_gigi(g, (0, 0, 1), (0, -1, 0), 16, 7, 100, benih=1, **k)[0]; return [(q[:28, 2].max(), q[:, 2].max()) for q in np.split(x, len(x) // N_)]
A0, A1 = akar(), akar(gusi=gusi); print(f"pangkal gigi tertinggi {max(a for a, _ in A0):+.1f} mm, dengan gusi {max(a for a, _ in A1):+.1f} mm"); assert max(a for a, _ in A0) > 1 and max(a for a, _ in A1) < 0 < min(b for _, b in A1)  # garis gusi yang miring tidak membuat gigi melayang atau tenggelam
a, b, _ = O.selaput([(0, 0, 0), (0, 60, 20), (0, 120, 30)], [(0, 0, 0), (50, 40, 10), (90, 70, 20)], 120, 100); c, e = G.ringankan(a, b, 3000); assert len(e) <= 3300 and abs(c[e].reshape(-1, 3).max(0) - a.max(0)).max() < 1e-3  # ujung selaput tidak menyusut
try: K.elemen("listrik", v2, None, A, w, r); raise SystemExit("elemen salah harus ditolak")
except ValueError: pass
"""); h = r3d("makhluk", "alat.py"); print(h.stdout.strip()); assert h.returncode == 0, h.stderr[-2000:]
Path("salah.py").write_text("a = tidak_ada\n"); h = r3d("makhluk", "salah.py"); assert h.returncode == 1 and "undefined name" in h.stderr
# kunci render: panggang menunggu selama proses lain memegangnya, dan langsung jalan begitu proses itu mati mendadak
Path("panggang.py").write_text("""import numpy as np, trimesh
from makhluk import panggang as G
b = trimesh.creation.icosphere(subdivisions=2, radius=10); v, t = np.array(b.vertices), np.array(b.faces); G.panggang([dict(nama="B", v=v, t=t, penuh=dict(v=v, t=t, warna=np.full((len(v), 3), .5), kasar=np.full(len(v), .5)))], 64); print("panggang selesai", flush=True)
""")
A_ = subprocess.Popen([sys.executable, "-c", "import sistem, time\nwith sistem.gpu(0): print('pegang', flush=True); time.sleep(600)"], cwd=Path(pj.__file__).parent, stdout=subprocess.PIPE, text=True)
while "pegang" not in (b := A_.stdout.readline()): assert b, "pemegang kunci mati"
B_ = subprocess.Popen([sys.executable, pj.__file__, "makhluk", "panggang.py"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
try:
    b = B_.stdout.readline(); assert "menunggu" in b, b
    time.sleep(3); assert B_.poll() is None; A_.kill(); A_.wait(); t = time.time(); b = B_.communicate(timeout=120)[0]; assert B_.returncode == 0 and "panggang selesai" in b, b; print(f"kunci render: panggang menunggu, jalan {time.time() - t:.1f} detik sesudah pemegangnya dimatikan")
finally: [x.kill() for x in (A_, B_) if x.poll() is None]
j = json.loads(Path("render/adegan.json").read_text()); j["foto"]["samping"]["acuan"] = j["foto"]["mata"]["acuan"] = "acuan.png"; shutil.copy("acuan.png", "render/p_mata.png"); Path("render/adegan.json").write_text(json.dumps(j)); h = r3d("potret", "samping", "12", "6"); assert h.returncode == 0, h.stdout + h.stderr[-2000:]
g = cv2.imread("render/p_samping.png").astype(float); assert g.shape == (144, 192, 3) and g[60:90, 60:120].std() > 5 and cv2.imread("render/sanding.jpg").shape[:2] == (675 * 2, 1800)  # render mata yang lama tetap ikut
print("lulus")
