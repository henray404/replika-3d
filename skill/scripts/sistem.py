"""Beda antar sistem operasi: kunci berkas, letak Blender, dan proses yang tetap hidup sesudah induknya selesai."""
import contextlib, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

WINDOWS = os.name == "nt"
ANTRE = []  # detik menunggu GPU, dicatat terpisah dari kerja alat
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


@contextlib.contextmanager
def gpu(batas):
    """Satu kerja berat bergantian (render, dan panggang tekstur): menunggu r3d lain, lalu Blender latar belakang lain paling lama `batas` detik.
    Kuncinya milik sistem operasi, jadi lepas sendiri kalau prosesnya mati. Jangan memanggil r3d lain dari dalamnya."""
    t = time.time()
    with open(KUNCI_GPU, "a") as k:
        if not kunci(k, False): print("menunggu render atau panggang r3d lain", flush=True); kunci(k)
        def sibuk():
            try: P = subprocess.run(["ps", "-axo", "args="], capture_output=True, text=True).stdout.splitlines() if os.name == "posix" else []
            except OSError: return False  # sandbox Codex melarang ps; kunci di atas tetap berlaku
            return any(c.split(" ")[0].lower().endswith("blender") and (" -b" in c or " --background" in c) for c in P)
        while sibuk():
            if time.time() - t > batas: print("PERINGATAN: Blender lain masih jalan, render ini bisa lambat", flush=True); break
            time.sleep(2)
        ANTRE.append(round(time.time() - t, 1)); yield ANTRE[-1]


def blender():
    """Pemasang Blender di Windows tidak menambah PATH, jadi dicari juga di Program Files (versi terbaru)."""
    ada = shutil.which("blender")
    if not ada and WINDOWS:
        F = Path(os.environ.get("ProgramFiles", r"C:\Program Files")).glob("Blender Foundation/Blender */blender.exe")
        ada = max(F, key=lambda p: [int(x) for x in p.parent.name.split()[-1].split(".") if x.isdigit()], default=None)
    return str(ada) if ada else sys.exit("Blender tidak ditemukan. Pasang dulu, atau tambahkan ke PATH")
