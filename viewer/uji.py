"""Tes panel dari ujung ke ujung di browser asli, dengan orca palsu. Gambar masuk ke folder argumen pertama.
uv run --no-project --with playwright python uji.py /tmp/uji-panel
Hanya macOS, dan butuh model stick-ps4 dan macbook-air-m5 di sebelah folder viewer. Keduanya tidak ikut repo."""
import base64, json, os, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
SINI = Path(__file__).resolve().parent; OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
AK = Path(tempfile.mkdtemp()); (AK / "viewer").symlink_to(SINI); PORT = 8399; U = f"http://127.0.0.1:{PORT}"
def proyek(n, asal, glb, **k):
    d = AK / n; (d / "versi").mkdir(parents=True); versi = []
    for i, g in enumerate(glb): shutil.copy(SINI.parent / asal / "versi" / g, d / "versi" / f"v{i+1}.glb"); versi.append(f"v{i+1}")
    j = {"judul": n, "versi": versi, "persen": 100, "teks": "Selesai", "langkah": []} | k; (d / "live.json").write_text(json.dumps(j)); return d
stik = proyek("stik", "stick-ps4", ["v11.glb"], judul="Stick gaya PS4"); (stik / ".penerima").write_text("0" * 8 + "-0000-0000-0000-" + "0" * 12)
proyek("laptop", "macbook-air-m5", ["v3.glb"], judul="MacBook Air M5"); proyek("baru", "", [], judul="Tatakan gelas", persen=35, teks="Ukur referensi")
def kubus(tekstur):  # dua kubus bersebelahan; yang pertama bertekstur kalau diminta
    import struct
    q = [(x, y, z) for x in (0, .1) for y in (0, .1) for z in (0, .1)]; t = [0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3]
    png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="); v = [q[i] for i in t]; isi = b"".join(struct.pack("<3f", *x) for x in v) + b"".join(struct.pack("<2f", x[0] * 9, x[1] * 9) for x in v) + png + b"\0" * (-len(png) % 4)
    j = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0, 1]}], "nodes": [{"name": "Kulit", "mesh": 0}, {"name": "Polos", "mesh": 1, "translation": [.15, 0, 0]}], "buffers": [{"byteLength": len(isi)}], "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": 432}, {"buffer": 0, "byteOffset": 432, "byteLength": 288}, {"buffer": 0, "byteOffset": 720, "byteLength": len(png)}],
         "accessors": [{"bufferView": 0, "componentType": 5126, "count": 36, "type": "VEC3", "min": [0, 0, 0], "max": [.1, .1, .1]}, {"bufferView": 1, "componentType": 5126, "count": 36, "type": "VEC2"}], "images": [{"bufferView": 2, "mimeType": "image/png"}], "textures": [{"source": 0}], "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}} if tekstur else {}}, {}],
         "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "TEXCOORD_0": 1}, "material": i}]} for i in (0, 1)]}
    b = json.dumps(j).encode(); b += b" " * (-len(b) % 4); return struct.pack("<4sII", b"glTF", 2, 28 + len(b) + len(isi)) + struct.pack("<I4s", len(b), b"JSON") + b + struct.pack("<I4s", len(isi), b"BIN\0") + isi
(proyek("tekstur", "", [], versi=["v1"], judul="Kubus") / "versi/v1.glb").write_bytes(kubus(True))
palsu = AK / "orca"; palsu.write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" > "{AK}/terkirim"\nenv | grep -c ^ORCA_ >> "{AK}/terkirim"\nexit 0\n'); palsu.chmod(0o755)
srv = subprocess.Popen([sys.executable, str(SINI / "server.py")], env=os.environ | {"PANEL_AKAR": str(AK), "PANEL_PORT": str(PORT), "ORCA_CLI_COMMAND": str(palsu)}); time.sleep(.7)
def pos(isi, **h):
    r = urllib.request.Request(U + "/ubah", json.dumps(isi).encode(), {"Content-Type": "application/json", "Origin": U} | h)
    try: return urllib.request.urlopen(r).status
    except urllib.error.HTTPError as e: return e.code
def lulus(n, x): print("LULUS" if x else "GAGAL", n); GAGAL.append(n) if not x else None
GAGAL = []; PX = "data:image/png;base64,iVBORw0KGgo="; OK = {"m": "stik", "teks": "x", "versi": "v1", "part": [], "gambar": PX}
try:
    lulus("situs lain ditolak", pos(OK, Origin="https://jahat.example") == 403 and pos(OK, Origin="null") == 403)
    lulus("host palsu ditolak", pos(OK, Host="jahat.example") == 403)
    lulus("form biasa ditolak", pos(OK, **{"Content-Type": "text/plain"}) == 403)
    lulus("path keluar folder ditolak", pos(OK | {"m": "../viewer"}) == 400 and pos(OK | {"m": "tidakada"}) == 400)
    lulus("isi rusak ditolak", pos(OK | {"teks": " "}) == 400 and pos(OK | {"gambar": "x"}) == 400 and pos([]) == 400)
    lulus("tidak ada file dari permintaan yang ditolak", not (stik / "permintaan").exists() and not (AK / "terkirim").exists())
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--use-angle=metal"]); salah = []
        def lembar(m, w=640, h=860, tema="light", gerak="reduce"):
            g = b.new_page(viewport={"width": w, "height": h}, color_scheme=tema, reduced_motion=gerak); g.on("pageerror", lambda e: salah.append(str(e))); g.on("console", lambda c: salah.append(c.text) if c.type == "error" else None); g.goto(f"{U}/viewer/index.html?m={m}&uji"); return g
        g0 = lembar("baru", gerak="no-preference"); g0.wait_for_timeout(2500); g0.screenshot(path=OUT / "1-mulai.png")
        g = lembar("stik", gerak="no-preference"); g.wait_for_function("window.uji&&uji.part().length>0"); g.wait_for_timeout(4000); g.screenshot(path=OUT / "2-pasang.png"); lulus("kursor AI tampil saat merakit", g.evaluate("getComputedStyle(document.getElementById('kursor')).opacity") == "1"); g.close()
        g = lembar("stik"); g.wait_for_function("window.uji&&uji.part().length>0"); g.wait_for_timeout(3500); g.screenshot(path=OUT / "3-jadi.png")
        titik = lambda n: g.evaluate("n=>{const b=new uji.T.Box3().setFromObject(uji.part().find(p=>p.nama===n).o);return uji.layar(b.getCenter(new uji.T.Vector3))}", n)
        kot = g.locator("canvas").bounding_box(); x, y = titik("arah_atas"); klik = lambda x, y: g.mouse.click(kot["x"] + x, kot["y"] + y)
        klik(x, y); g.wait_for_timeout(300); lulus("klik memilih part", g.locator("#menu b").text_content().startswith("arah")); g.screenshot(path=OUT / "4-pilih.png")
        g.keyboard.press("Escape"); g.click("[data-n=ukur]"); a, c = titik("arah_kiri"), titik("arah_kanan"); klik(*a); klik(*c); g.wait_for_timeout(300)
        mm = float(g.locator("#jarak").text_content().split()[0].replace(",", ".")); lo, hi = g.evaluate("(()=>{const B=n=>new uji.T.Box3().setFromObject(uji.part().find(p=>p.nama===n).o),a=B('arah_kiri'),b=B('arah_kanan'),k=1000/uji.skala();return[(b.min.x-a.max.x)*k,a.union(b).getSize(new uji.T.Vector3).length()*k]})()"); lulus(f"ukur jarak: {mm} mm ada di antara celah {lo:.1f} dan ujung ke ujung {hi:.1f}", lo - .1 <= mm <= hi); g.screenshot(path=OUT / "5-ukur.png")
        g.click("[data-n=ubah]"); import math
        X, Y = titik("touchpad"); g.mouse.move(kot["x"] + X + 70, kot["y"] + Y); g.mouse.down()
        for i in range(1, 25): g.mouse.move(kot["x"] + X + 70 * math.cos(i / 24 * 6.28), kot["y"] + Y + 42 * math.sin(i / 24 * 6.28))
        g.mouse.up(); g.wait_for_timeout(200); g.fill("#teks-ubah", "Haluskan 'touchpad'; $(whoami) `id`"); g.screenshot(path=OUT / "6-ubah.png"); g.click("#minta .utama"); g.wait_for_selector("#kabar:not([hidden])"); lulus("panel bilang terkirim", "Terkirim" in g.locator("#kabar").text_content()); g.screenshot(path=OUT / "7-terkirim.png")
        j = json.loads((stik / "permintaan/1.json").read_text()); s = next((q for q in j["part"] if q["nama"] == "touchpad"), None); print("  ", j["part"])
        lulus("lingkaran mengenai touchpad", j["part"] and j["part"][0]["nama"] == "touchpad")
        lulus("titik mm ada di dalam touchpad", s and -27 <= s["titik_mm"][0] <= 27 and 16 <= s["titik_mm"][1] <= 47.1 and -19.1 <= s["titik_mm"][2] <= .5)
        t = (AK / "terkirim").read_text(); lulus("pesan sampai utuh ke orca, tanpa identitas chat lain", "Haluskan 'touchpad'; $(whoami) `id`" in t and "orca_session_id:0000" in t and t.strip().splitlines()[-1] == "0"); shutil.copy(stik / "permintaan/1.png", OUT / "8-coretan.png")
        (stik / ".penerima").write_text(""); g.click("[data-n=ubah]"); klik(*titik("arah_atas")); g.fill("#teks-ubah", "tes"); g.click("#minta .utama"); g.wait_for_selector("#kabar button"); lulus("gagal kirim memberi tombol salin", (stik / "permintaan/2.json").exists())
        g.keyboard.press("Escape"); g.click("[data-buka=potong]"); g.locator("#potong").fill("0.42"); g.evaluate("document.querySelector('[data-a=\"1,0,0\"]').click()"); g.wait_for_timeout(300); g.screenshot(path=OUT / "9-potong.png"); g.locator("#potong").fill("0"); g.evaluate("document.getElementById('awal').click()")
        g.click("[data-buka=urai]"); g.locator("#urai").fill("0.6"); g.wait_for_timeout(200); g.evaluate("document.getElementById('awal').click()"); g.wait_for_timeout(300); g.screenshot(path=OUT / "10-urai.png"); g.locator("#urai").fill("0")
        g.click("[data-buka=bagian]"); g.wait_for_timeout(200); g.screenshot(path=OUT / "11-part.png"); g.click("[data-buka=pandang]"); g.click("#simpan"); g.evaluate("document.querySelector('[data-a=\"0,1,0\"]').click()"); g.wait_for_timeout(700); lulus("kubus ke atas", g.evaluate("uji.cam.position.y") > 2.5); g.screenshot(path=OUT / "12-atas.png")
        k = lembar("tekstur"); k.wait_for_function("window.uji&&uji.part().length>1"); k.wait_for_timeout(2000); k.screenshot(path=OUT / "12-tekstur.png")
        lulus("garis tepi hanya di mesh tanpa tekstur", k.evaluate("Object.fromEntries(uji.part().map(p=>{let n=0;p.o.traverse(x=>n+=!!x.isLineSegments);return[p.nama,n]}))") == {"Kulit": 0, "Polos": 1})
        d = lembar("laptop", 1100, 760, "dark"); d.wait_for_function("window.uji&&uji.part().length>0"); d.wait_for_timeout(4000); d.screenshot(path=OUT / "13-laptop.png")
        k = lembar("stik", 360, 640); k.wait_for_function("window.uji&&uji.part().length>0"); k.wait_for_timeout(2500); k.screenshot(path=OUT / "14-sempit.png")
        lulus("halaman sempit tidak meluber", k.evaluate("document.documentElement.scrollWidth<=innerWidth")); lulus(f"tanpa galat di konsol {salah[:3]}", not salah); b.close()
finally: srv.terminate(); shutil.rmtree(AK)
sys.exit(bool(GAGAL))
