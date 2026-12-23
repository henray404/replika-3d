"""Beda antar sistem operasi: kunci berkas, letak Blender, dan proses yang tetap hidup sesudah induknya selesai."""
import os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

WINDOWS = os.name == "nt"
KUNCI_GPU = Path(tempfile.gettempdir() if WINDOWS else "/tmp") / "r3d-gpu.lock"
LEPAS = dict(creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP) if WINDOWS else dict(start_new_session=True)

# Di Windows uv menghapus lingkungan sementaranya begitu perintah induk selesai, jadi proses latar memanggil uv sendiri
SAYA = [str(Path(__file__).with_name("r3d.cmd"))] if WINDOWS else [sys.executable, str(Path(__file__).with_name("proyek.py"))]


def kunci(k, tunggu=True):
    """Kunci berkas terbuka k sampai ditutup. False kalau sedang dipakai dan tidak boleh menunggu."""
    if not WINDOWS:
        import fcntl
        try: fcntl.flock(k, fcntl.LOCK_EX | (0 if tunggu else fcntl.LOCK_NB)); return True
        except BlockingIOError: return False
    import msvcrt
    while True:
        k.seek(0)
        try: msvcrt.locking(k.fileno(), msvcrt.LK_NBLCK, 1); return True
        except OSError:
            if not tunggu: return False
            time.sleep(.2)


def blender():
    """Pemasang Blender di Windows tidak menambah PATH, jadi dicari juga di Program Files (versi terbaru)."""
    ada = shutil.which("blender")
    if not ada and WINDOWS:
        F = Path(os.environ.get("ProgramFiles", r"C:\Program Files")).glob("Blender Foundation/Blender */blender.exe")
        ada = max(F, key=lambda p: [int(x) for x in p.parent.name.split()[-1].split(".") if x.isdigit()], default=None)
    return str(ada) if ada else sys.exit("Blender tidak ditemukan. Pasang dulu, atau tambahkan ke PATH")
