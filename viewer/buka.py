"""Buka panel 3D di samping chat: buka.py <proyek> ["Judul"]
<proyek> = nama folder di ~/Documents/3d (huruf, angka, - dan _)"""
import json, os, re, shutil, subprocess, sys, time, urllib.request, webbrowser
from pathlib import Path
import live

LEPAS = dict(creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == "nt" else dict(start_new_session=True)


def hidup(u):
    try: return urllib.request.urlopen(u, timeout=2).status == 200
    except OSError: return False


def orca(*a):
    o = shutil.which(os.environ.get("ORCA_CLI_COMMAND") or "orca")
    if not o: return None
    r = subprocess.run([o, *a], capture_output=True, text=True, encoding="utf-8", errors="replace"); return r.stdout if r.returncode == 0 else None


if len(sys.argv) < 2 or not re.fullmatch(r"[A-Za-z0-9_-]+", sys.argv[1]): print('pakai: buka.py <proyek> ["Judul"]', file=sys.stderr); sys.exit(2)
n = sys.argv[1]; d = live.AKAR / n; d.mkdir(parents=True, exist_ok=True); f = d / "live.json"; port = os.environ.get("PANEL_PORT", "8377")
if not f.is_file(): f.write_text(json.dumps({"judul": (sys.argv[2:] or [n])[0], "versi": [], "persen": 0, "teks": "Mulai", "langkah": []}, ensure_ascii=False), encoding="utf-8")
u = f"http://127.0.0.1:{port}/viewer/index.html?m={n}"
(d / ".penerima").write_text(os.environ.get("ORCA_AGENT_SESSION_ID", ""))  # tujuan permintaan "Ubah" dari panel; kosong kalau AI-nya bukan chat Orca
if not hidup(u):
    # Proses terpisah, supaya server tidak ikut mati saat chat yang menyalakannya ditutup
    subprocess.Popen([sys.executable, str(live.AKAR / "viewer" / "server.py")], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **LEPAS)
    for _ in range(20):
        if hidup(u): break
        time.sleep(.3)
    else: print(f"server panel gagal jalan di port {port}", file=sys.stderr); sys.exit(1)
if re.search(rf"m={n}( |$)", orca("tab", "list") or "", re.M): print("panel sudah terbuka:", u)
elif orca("tab", "create", "--url", u, "--split", "right", "--focus") is not None: print("panel dibuka di samping chat:", u)
elif webbrowser.open(u): print("panel dibuka di browser:", u)
else: print("buka sendiri di browser:", u)
