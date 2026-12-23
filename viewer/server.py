"""Server panel 3D: menyajikan ~/Documents/3d dan menjalankan perintah dari panel. Semua POST hanya diterima dari halaman panel sendiri.
/ubah    {m, teks, versi, part, gambar}   simpan permintaan, teruskan ke chat AI yang terakhir mengerjakan proyek
/ukuran  {m, nilai: {nama: angka}}        ubah ukuran.json lalu jalankan bangun.sh (hasilnya model.glb, boleh juga model.step)
/pulih   {m, versi}                       jadikan versi lama versi terbaru, beserta skripnya
/versi?m=&teks=            isi: GLB       hasil impor atau edit tangan jadi versi baru
/simpan?m=&nama=&ke=ekspor|impor  isi: file   simpan ke folder proyek
/tunjuk  {m, nama}                        tampilkan hasil ekspor di pengelola berkas"""
import base64, json, os, re, shutil, subprocess, sys, tempfile, threading, time, zipfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import live

AKAR = live.AKAR
PORT = int(os.environ.get("PANEL_PORT", 8377))
ASAL = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
KUNCI, SIBUK = threading.Lock(), set()


def proyek(m):
    if not isinstance(m, str) or not re.fullmatch(r"[\w-]+", m, re.A) or not (AKAR / m / "live.json").is_file(): raise ValueError("proyek tidak dikenal")
    return AKAR / m


def bersih():  # tanpa ORCA_*: identitas chat yang kebetulan menyalakan server tidak ikut terpakai
    e = {k: v for k, v in os.environ.items() if not k.startswith("ORCA_")}; e["PYTHONUTF8"] = "1"
    if os.name == "posix": e["PATH"] = e.get("PATH", "/usr/bin:/bin") + ":/opt/homebrew/bin:/usr/local/bin"
    return e


def sh():
    """Di Windows: sh milik Git, karena bash di PATH bisa berarti WSL."""
    if os.name == "posix": return "/bin/sh"
    git = shutil.which("git"); return shutil.which("sh") or str(Path(git or "git").parent.parent / "bin/sh.exe")


def kirim(d, teks):
    """Teruskan ke chat Orca. True kalau Orca menerima pesannya."""
    pen = d / ".penerima"; id = pen.read_text(encoding="utf-8").strip() if pen.is_file() else ""
    orca = os.environ.get("ORCA_CLI_COMMAND") or shutil.which("orca")
    if not orca or not re.fullmatch(r"[0-9a-f-]{36}", id): return False
    try: r = subprocess.run([orca, "agent", "send", "--id", f"orca_session_id:{id}", "--text", teks, "--json"], env=bersih(), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
    except (OSError, subprocess.TimeoutExpired): return False
    return r.returncode == 0


def ubah(q):
    d, teks = proyek(q["m"]), q["teks"].strip(); m, versi = q["m"], str(q["versi"])[:12]
    if not teks or len(teks) > 2000: raise ValueError("teks kosong atau terlalu panjang")
    awal = "data:image/png;base64,"
    if not q["gambar"].startswith(awal): raise ValueError("gambar bukan PNG")
    png = base64.b64decode(q["gambar"][len(awal):], validate=True)
    part = [{"nama": str(p["nama"])[:80], "titik_mm": [round(float(x), 1) for x in p["titik_mm"]]} for p in q["part"][:40]]
    f = d / "permintaan"; f.mkdir(exist_ok=True)
    with KUNCI:
        n = 1 + max([int(p.stem) for p in f.glob("*.json") if p.stem.isdigit()], default=0)
        (f / f"{n}.png").write_bytes(png)
        (f / f"{n}.json").write_text(json.dumps({"teks": teks, "versi": versi, "part": part, "sumbu": "mm, Z ke atas, X kanan, Y menjauh dari pelihat"}, ensure_ascii=False, indent=1), encoding="utf-8")
    kena = ", ".join(p["nama"] for p in part[:6]) or "tidak ada"
    pesan = (f"[Panel 3D] Ubah {m} ({versi}): {teks}\n\nPart yang ditandai: {kena}\n"
             f"Gambar coretan: {f}/{n}.png\nTitik dalam mm: {f}/{n}.json\nKalau sudah jadi, kirim versi barunya ke panel pakai live.py.")
    j = json.loads((d / "live.json").read_text(encoding="utf-8")); beda = []  # versi yang dibuat dari panel sejak versi AI terakhir
    for v in reversed(j["versi"]):
        i = j.get("info", {}).get(v, {})
        if i.get("asal") != "panel": break
        beda.insert(0, f"- {v}: {i['teks']}" + ("" if i.get("sumber") else " (hanya modelnya, skrip belum ikut berubah)"))
    if beda: pesan += "\n\nSejak versi terakhirmu, user mengubah ini langsung di panel. Baca ulang skrip dan ukuran.json sebelum mengedit:\n" + "\n".join(beda)
    return {"n": n, "terkirim": kirim(d, pesan), "pesan": pesan}


def pesan_tempat(d, m):
    """Pastikan tidak ada yang sedang mengerjakan proyek ini, lalu pesan tempatnya."""
    with KUNCI:
        f = d / "live.json"; jalan = json.loads(f.read_text(encoding="utf-8")).get("persen", 100) < 100 and time.time() - f.stat().st_mtime < 1800  # 30 menit tanpa kabar: AI-nya dianggap berhenti
        if m in SIBUK or jalan: raise ValueError("modelnya masih dikerjakan, tunggu selesai dulu")
        SIBUK.add(m)


def bangun(d, m, lama, teks):
    galat = None
    try:
        t = {p: p.stat().st_mtime_ns if p.exists() else 0 for p in (d / "model.glb", d / "model.step")}
        with tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as log:
            r = subprocess.run([sh(), "bangun.sh"], cwd=d, env=bersih(), stdout=log, stderr=subprocess.STDOUT, timeout=900)
            log.seek(0); baris = [b.strip() for b in log.read()[-4000:].splitlines() if b.strip()]
        baru = {p: p.exists() and p.stat().st_mtime_ns > w for p, w in t.items()}
        if r.returncode or not baru[d / "model.glb"]: galat = (baris[-1] if baris else "bangun.sh tidak menghasilkan model.glb")[:200]
    except subprocess.TimeoutExpired: galat = "lebih dari 15 menit, dihentikan"
    except OSError as e: galat = str(e)[:200]
    try:
        with live.buka(m) as (_, j):
            if galat: (d / "ukuran.json").write_text(lama, encoding="utf-8"); j["galat"] = "Ukuran tidak jadi diubah: " + galat; j["teks"] = j.pop("teks_lama", "Selesai")
            else: live.tambah(d, j, d / "model.glb", teks, "panel", d / "model.step" if baru[d / "model.step"] else None); j.pop("teks_lama", None); j["teks"] = teks
            j["persen"] = 100
    finally: SIBUK.discard(m)


def ukuran(q):
    m, d = q["m"], proyek(q["m"]); f = d / "ukuran.json"
    if not f.is_file(): raise ValueError("model ini belum punya daftar ukuran")
    lama = f.read_text(encoding="utf-8"); J = json.loads(lama); U = {u["nama"]: u for u in J["ukuran"]}; beda = []
    if not isinstance(q["nilai"], dict): raise ValueError("nilai tidak dikenal")
    for n, x in q["nilai"].items():
        u = U.get(n)
        if not u or isinstance(x, bool) or not isinstance(x, (int, float)): raise ValueError("ukuran tidak dikenal")
        if not u["min"] <= x <= u["maks"]: raise ValueError(f"{u['label']} harus antara {u['min']:g} dan {u['maks']:g} {u.get('satuan', 'mm')}")
        if x != u["nilai"]: beda.append(f"{u['label']} {u['nilai']:g} jadi {x:g} {u.get('satuan', 'mm')}"); u["nilai"] = x
    if not beda: raise ValueError("ukurannya sama dengan yang sekarang")
    teks = ", ".join(beda)
    if not (d / "bangun.sh").is_file():  # skripnya belum bisa dibangun sendiri: AI yang mengerjakan
        pesan = f"[Panel 3D] Ubah ukuran {m}: {teks}.\nSesuaikan ukuran.json dan skripnya, lalu kirim versi barunya ke panel pakai live.py."
        return {"jalan": False, "terkirim": kirim(d, pesan), "pesan": pesan}
    pesan_tempat(d, m)
    try:
        f.write_text(json.dumps(J, ensure_ascii=False, indent=1), encoding="utf-8")
        with live.buka(m) as (_, j): j["teks_lama"] = j.get("teks", ""); j.update(persen=50, teks="Menyesuaikan ukuran"); j.pop("galat", None)
        threading.Thread(target=bangun, args=(d, m, lama, teks)).start()
    except BaseException: SIBUK.discard(m); f.write_text(lama, encoding="utf-8"); raise
    return {"jalan": True}


def pulih(q):
    m, d, v = q["m"], proyek(q["m"]), q["versi"]; pesan_tempat(d, m)
    try:
        with live.buka(m) as (_, j):
            if v not in j["versi"]: raise ValueError("versi tidak dikenal")
            V = d / "versi"; z = V / f"{v}.zip"; s = V / f"{v}.step"
            if z.is_file():
                n = 1
                while (V / f"sebelum-pulih-{n}.zip").exists(): n += 1
                live.arsip(d, V / f"sebelum-pulih-{n}.zip")  # skrip yang sekarang tetap aman
                with zipfile.ZipFile(z) as Z:
                    for i in Z.namelist():
                        if Path(i).name == i and Path(i).suffix in live.SUMBER and i != "live.json": (d / i).write_bytes(Z.read(i))
            baru = live.tambah(d, j, V / f"{v}.glb", f"Dipulihkan dari {v}", "panel", s if s.is_file() else None, z if z.is_file() else None)
            j["info"][baru]["sumber"] = z.is_file(); j.update(persen=100, teks=f"Dipulihkan dari {v}"); j.pop("galat", None)
            if not z.is_file(): (V / f"{baru}.zip").unlink(missing_ok=True)
        return {"versi": baru, "sumber": z.is_file()}
    finally: SIBUK.discard(m)


def versi(q, isi):
    m, d, teks = q["m"], proyek(q["m"]), " ".join(q["teks"].split())[:160]
    if isi[:4] != b"glTF" or int.from_bytes(isi[8:12], "little") != len(isi): raise ValueError("file GLB rusak")
    pesan_tempat(d, m)
    try:
        with tempfile.TemporaryDirectory() as t, live.buka(m) as (_, j):
            g = Path(t) / "baru.glb"; g.write_bytes(isi); v = live.tambah(d, j, g, teks or "Diubah di panel", "panel"); j["info"][v]["sumber"] = False
            (d / "versi" / f"{v}.zip").unlink(missing_ok=True); j.update(persen=100, teks=teks or "Diubah di panel"); j.pop("galat", None)
        return {"versi": v}
    finally: SIBUK.discard(m)


def simpan(q, isi):
    d, nama = proyek(q["m"]), q["nama"]
    if q["ke"] not in ("ekspor", "impor") or not re.fullmatch(r"[\w(][\w .()+-]{0,90}\.(stl|3mf|step|stp|glb|obj|pdf|svg)", nama, re.I): raise ValueError("nama file tidak dikenal")
    f = d / q["ke"]; f.mkdir(exist_ok=True); p, n = f / nama, 2
    with KUNCI:
        while p.exists(): p = f / f"{Path(nama).stem} {n}{Path(nama).suffix}"; n += 1
        p.write_bytes(isi)
    return {"nama": p.name, "path": str(p)}


def tunjuk(q):
    p = proyek(q["m"]) / "ekspor" / Path(str(q["nama"])).name
    if not p.is_file(): raise ValueError("filenya tidak ada")
    subprocess.run(["open", "-R", str(p)] if sys.platform == "darwin" else f'explorer /select,"{p}"' if os.name == "nt" else ["xdg-open", str(p.parent)], check=False); return {}


JSON, BINER = {"/ubah": ubah, "/ukuran": ukuran, "/pulih": pulih, "/tunjuk": tunjuk}, {"/versi": versi, "/simpan": simpan}


class H(SimpleHTTPRequestHandler):
    extensions_map = SimpleHTTPRequestHandler.extensions_map | {".js": "text/javascript", ".css": "text/css"}  # registry Windows bisa menyebut .js sebagai text/plain
    def __init__(self, *a): super().__init__(*a, directory=str(AKAR))
    def log_message(self, *a): pass
    def end_headers(self): self.send_header("Cache-Control", "no-cache"); super().end_headers()
    def jawab(self, kode, isi):
        b = json.dumps(isi, ensure_ascii=False).encode()
        self.send_response(kode); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if self.headers.get("Host") not in ASAL or "/." in self.path: return self.jawab(403, {"galat": "ditolak"})
        super().do_GET()

    def do_POST(self):
        # Permintaan di sini jadi perintah untuk AI atau menjalankan skrip, jadi hanya halaman panel sendiri yang boleh mengirim, bukan situs lain di browser
        u = urlsplit(self.path); biner = u.path in BINER
        if self.headers.get("Host") not in ASAL or self.headers.get("Origin", "").removeprefix("http://") not in ASAL or self.headers.get("Content-Type") != ("application/octet-stream" if biner else "application/json"): return self.jawab(403, {"galat": "ditolak"})
        n = int(self.headers.get("Content-Length") or 0)
        if not (biner or u.path in JSON) or not 0 < n < (400_000_000 if biner else 12_000_000): return self.jawab(400, {"galat": "permintaan tidak dikenal atau filenya terlalu besar"})
        isi = self.rfile.read(n)
        try: self.jawab(200, BINER[u.path]({k: v[0] for k, v in parse_qs(u.query).items()}, isi) if biner else JSON[u.path](json.loads(isi)))
        except KeyError as e: self.jawab(400, {"galat": f"kurang data: {e.args[0]}"})
        except (ValueError, TypeError, AttributeError) as e: self.jawab(400, {"galat": str(e)})


if __name__ == "__main__": ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
