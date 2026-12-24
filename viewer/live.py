"""Kirim kabar ke panel 3D.
python3 live.py <proyek> <persen> "<teks>" [model.glb [model.step]]   (glb jadi versi baru)
Tiap versi baru ikut menyimpan salinan skrip proyek (versi/vN.zip), supaya panel bisa memulihkannya."""
import json, os, shutil, sys, time, zipfile
from contextlib import contextmanager
from pathlib import Path

def akar():
    """Folder berisi semua proyek. Folder viewer bisa berupa tautan ke clone, jadi clone-nya sendiri bukan akar."""
    if e := os.environ.get("PANEL_AKAR"): return Path(e)
    a, ini = Path(sys.argv[0]), Path(__file__).resolve().parent; C = [Path.home() / "Documents/3d"]
    if a.name in ("live.py", "buka.py", "server.py"): C[:0] = [Path(os.path.abspath(Path(d) / a)).parent.parent for d in (os.environ.get("PWD") or ".", ".")]  # PWD menyimpan jalur tautan, getcwd tidak
    for c in C:
        if (c / "viewer").is_dir() and (c / "viewer").resolve() == ini and not (c / "pasang.py").exists(): return c
    sys.exit(f"Folder proyek 3D tidak ditemukan dari {a}. Jalankan lewat ~/Documents/3d/viewer/, atau isi PANEL_AKAR dengan folder yang berisi viewer dan proyeknya")


AKAR = akar()
SUMBER = {".py", ".sculta", ".sh", ".json", ".toml", ".js", ".mjs", ".scad"}


def berkas_sumber(d): return [p for p in sorted(d.iterdir()) if p.is_file() and p.suffix in SUMBER and p.name != "live.json" and p.name[0] != "." and p.stat().st_size < 3_000_000]


def arsip(d, ke):
    b = berkas_sumber(d)
    if b:
        with zipfile.ZipFile(ke, "w", zipfile.ZIP_DEFLATED) as z: [z.write(p, p.name) for p in b]
    return bool(b)


def kunci(k):
    if os.name != "nt": import fcntl; return fcntl.flock(k, fcntl.LOCK_EX)
    import msvcrt
    while True:
        try: k.seek(0); return msvcrt.locking(k.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError: time.sleep(.05)


def ganti(t, f):
    """Windows menolak mengganti berkas yang sedang dibaca server, jadi dicoba lagi sampai 5 detik."""
    for i in range(100):
        try: return os.replace(t, f)
        except PermissionError:
            if os.name != "nt" or i == 99: raise
            time.sleep(.05)


@contextmanager
def buka(nama):
    """live.json dibaca dan ditulis sambil dikunci, karena AI dan server panel bisa menulis bersamaan."""
    d = AKAR / nama; f = d / "live.json"; d.mkdir(parents=True, exist_ok=True)
    with open(d / ".kunci", "w") as k:
        kunci(k)
        j = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"judul": nama, "langkah": [], "versi": []}
        yield d, j
        t = d / ".live.tmp"; t.write_text(json.dumps(j, ensure_ascii=False, indent=1), encoding="utf-8"); ganti(t, f)


def tambah(d, j, glb, teks, asal="ai", step=None, zip_lama=None):
    """Jadikan glb versi baru. zip_lama dipakai saat memulihkan, selain itu skrip yang sekarang diarsipkan."""
    V = d / "versi"; V.mkdir(exist_ok=True); v = f"v{len(j['versi']) + 1}"
    shutil.copy(glb, V / f"{v}.glb")
    if step: shutil.copy(step, V / f"{v}.step")
    if zip_lama: shutil.copy(zip_lama, V / f"{v}.zip")
    ada = bool(zip_lama) or arsip(d, V / f"{v}.zip")
    j["versi"].append(v); j.setdefault("info", {})[v] = {"teks": teks, "asal": asal, "sumber": ada, "step": bool(step)}
    return v


if __name__ == "__main__":
    nama, persen, teks, *model = sys.argv[1:]
    with buka(nama) as (d, j):
        (d / ".penerima").write_text(os.environ.get("ORCA_AGENT_SESSION_ID", ""))  # tujuan permintaan "Ubah" dari panel
        if model: tambah(d, j, model[0], teks, step=model[1] if len(model) > 1 else None)
        j.update(persen=int(persen), teks=teks); j.pop("galat", None)
