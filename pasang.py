"""Pasang replika-3d untuk semua agent AI di laptop ini. Cukup Python 3.9 ke atas, tanpa paket lain.
pasang.py            bertanya dulu, lalu memasang
pasang.py default    skill, panel, dan aturan 3D di instruksi global: tiap permintaan 3D otomatis memakai alur ini
pasang.py manual     skill dan panel saja: dipakai hanya kalau skill-nya disebut
pasang.py copot      lepas semuanya
Boleh dijalankan ulang kapan saja, juga untuk berganti pilihan."""
import os, re, shutil, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parent
RUMAH = Path.home()
AWAL, AKHIR = "<!-- replika-3d: awal, diatur oleh pasang.py -->", "<!-- replika-3d: akhir -->"
BLOK = re.compile(r"(?:\r?\n)?" + re.escape(AWAL) + r".*?" + re.escape(AKHIR) + r"(?:\r?\n)?", re.S)
TANDA = ".salinan-replika-3d"  # ada di folder yang disalin, supaya bisa dikenali saat diperbarui atau dicopot
CADANGAN = RUMAH / ".replika-3d" / "cadangan" / time.strftime("%Y%m%d-%H%M%S")


# ---------- agent ----------
def daftar_agent():
    """nama -> (berkas instruksi global, mengenal impor @berkas, folder skill), None kalau agent-nya tidak ada di laptop ini."""
    H = RUMAH; ada = lambda perintah, *tanda: bool(shutil.which(perintah)) or any((H / t).exists() for t in tanda)
    ganti = H / ".codex/AGENTS.override.md"  # kalau berisi, Codex membaca ini dan mengabaikan AGENTS.md
    codex = ganti if ganti.is_file() and ganti.read_bytes().strip() else H / ".codex/AGENTS.md"
    gemini, agy, claude = ada("gemini", ".gemini/GEMINI.md"), ada("agy", ".gemini/config"), ada("claude", ".claude")
    # OpenCode memakai CLAUDE.md selama AGENTS.md miliknya belum ada
    oc = H / ".config/opencode/AGENTS.md"; oc = H / ".claude/CLAUDE.md" if claude and not oc.exists() else oc
    umum = H / ".agents/skills"
    return {
        "Claude Code": (H / ".claude/CLAUDE.md", True, H / ".claude/skills") if claude else None,
        "Codex": (codex, False, umum) if ada("codex", ".codex") else None,
        "Gemini CLI": (H / ".gemini/GEMINI.md", True, umum) if gemini else None,
        # Antigravity juga membaca ~/.gemini/GEMINI.md, jadi satu berkas cukup kalau Gemini CLI ada
        "Antigravity": (H / (".gemini/GEMINI.md" if gemini else ".gemini/config/AGENTS.md"), False, H / ".gemini/config/skills") if agy else None,
        "OpenCode": (oc, False, umum) if ada("opencode", ".config/opencode") else None,
        "agent lain (~/.agents/AGENTS.md)": (H / ".agents/AGENTS.md", False, umum) if (H / ".agents/AGENTS.md").is_file() else None,
    }


# ---------- instruksi global ----------
def asli(p): return Path(os.path.realpath(p))


def baca(p):
    if not p.is_file(): return ""
    try: s = p.read_bytes().decode("utf-8")
    except UnicodeDecodeError: sys.exit(f"{p} bukan UTF-8. Simpan ulang sebagai UTF-8 dulu. Belum ada yang diubah.")
    if s.count(AWAL) != s.count(AKHIR): sys.exit(f"Penanda replika-3d di {p} tidak berpasangan. Betulkan dulu. Belum ada yang diubah.")
    return s


def lepas(s):
    """Hapus blok. Baris baru disisakan kalau tanpa itu teks sebelum dan sesudahnya menyatu."""
    return BLOK.sub(lambda m: "\n" if m.start() and s[m.start() - 1] != "\n" and m.end() < len(s) else "", s)


def terbaca(p, impor, sisa=4):
    """Semua berkas yang ikut dibaca agent lewat p, sesudah tautan dan impor @berkas diikuti."""
    p = asli(p); hasil = [p]
    if impor and sisa:
        teks = re.sub(r"```.*?```|`[^`\n]*`", "", lepas(baca(p)), flags=re.S)
        for a in re.findall(r"(?:^|\s)@(\S+)", teks):
            q = Path(os.path.expanduser(a)); q = q if q.is_absolute() else p.parent / q
            if q.is_file(): hasil += [x for x in terbaca(q, True, sisa - 1) if x not in hasil]
    return hasil


def atur_aturan(agent, pasang):
    """Tulis blok aturan supaya tiap agent membacanya tepat sekali, dan hapus blok di tempat lain."""
    baca_apa = {n: terbaca(b, i) for n, (b, i, _) in agent.items()}; semua = {p: baca(p) for B in baca_apa.values() for p in B}
    polos = lambda p: bool(re.search(r"^#+ *Desain 3D\b", lepas(semua[p]), re.M)); tujuan, kabar = [], []
    for n, B in sorted(baca_apa.items(), key=lambda x: len(x[1])):  # yang mengimpor berkas lain diputuskan belakangan
        x = next((p for p in B if polos(p)), None)
        if x:
            kabar.append(f'{n}: bagian "Desain 3D" tanpa penanda sudah ada di {x}, dibiarkan' + ("" if pasang else ". Selama masih ada, aturannya tetap berlaku otomatis; hapus sendiri kalau tidak mau"))
        elif pasang:
            x = next((p for p in B if p in tujuan), None)
            if not x: x = B[0]; tujuan.append(x)
            kabar.append(f"{n}: aturan 3D di {x}")
    aturan = (REPO / "aturan.md").read_text(encoding="utf-8").strip()
    for p, lama in semua.items():
        baru = lepas(lama)
        if p in tujuan:
            nl = "\r\n" if "\r\n" in lama else "\n"; blok = f"{AWAL}\n{aturan}\n{AKHIR}\n".replace("\n", nl); m = BLOK.search(lama)
            a, z = (lama[:m.start()], lepas(lama[m.end():])) if m else (lama, ""); baru = a + (nl if a else "") + blok + z
        if baru == lama: continue
        if p.exists(): cadangkan(p, salin=True)
        p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(baru.encode("utf-8"))
        # Berkas kosong milik OpenCode akan menutupi CLAUDE.md, jadi yang kosong dihapus kecuali ditunjuk tautan
        if not baru and not any(b.is_symlink() for b, *_ in agent.values() if asli(b) == p): p.unlink()
    return kabar


# ---------- tautan dan salinan ----------
def cadangkan(p, salin=False):
    q = CADANGAN / "_".join(p.relative_to(RUMAH).parts if RUMAH in p.parents else p.parts[1:]); q.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(p, q) if salin else shutil.move(str(p), str(q)); print(f"  cadangan: {q}")


def milik_kita(p): return REPO in asli(p).parents if p.is_symlink() else (p / TANDA).is_file()


def buang(p): p.unlink() if p.is_symlink() else shutil.rmtree(p)


def taruh(asal, ke):
    """Tautan ke clone; salinan kalau sistem menolak membuat tautan."""
    if asli(ke) == asal: return "tautan"
    if os.path.lexists(ke): buang(ke) if milik_kita(ke) else cadangkan(ke)
    ke.parent.mkdir(parents=True, exist_ok=True)
    try: os.symlink(asal, ke, target_is_directory=True); return "tautan"
    except OSError:
        shutil.copytree(asal, ke, ignore=shutil.ignore_patterns("__pycache__")); (ke / TANDA).write_text("dibuat pasang.py, aman dihapus\n"); return "salinan"


def skill_manual():
    """Skill dengan keterangan yang mencegah agent memakainya sendiri. Isinya tetap menunjuk ke clone."""
    d = REPO / ".manual" / "replika-3d"; shutil.rmtree(d, ignore_errors=True); (d / "agents").mkdir(parents=True); S = REPO / "skill"
    (d / "SKILL.md").write_text(f"""---
name: replika-3d
description: Alur kerja replika 3D. Pakai HANYA kalau user menyebut skill replika-3d dengan namanya. Permintaan 3D biasa tidak memakai skill ini.
disable-model-invocation: true
---

Baca `{S / 'SKILL.md'}` lalu ikuti. Berkas lain yang dirujuk di sana ada di folder yang sama.
Cara memakai panel 3D ada di `{REPO / 'aturan.md'}`.
""", encoding="utf-8")
    (d / "agents/openai.yaml").write_text("policy:\n  allow_implicit_invocation: false\n", encoding="utf-8")
    taruh(S / "scripts", d / "scripts"); taruh(S / "template", d / "template"); return d


# ---------- alat ----------
def cek_alat():
    w, mac = os.name == "nt", sys.platform == "darwin"; pilih = lambda m, win, lin: m if mac else win if w else lin
    P = [Path(os.environ[v]) for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA") if os.environ.get(v)] if w else []
    di = lambda pola: any(any(p.glob(pola)) for p in P)
    A = [("uv", shutil.which("uv"), pilih("brew install uv", "winget install --id astral-sh.uv -e", "curl -LsSf https://astral.sh/uv/install.sh | sh")),
         ("node", shutil.which("node"), pilih("brew install node", "winget install --id OpenJS.NodeJS.LTS -e", "pasang nodejs dan npm dari pengelola paket distro")),
         ("sculta", shutil.which("sculta"), "npm install -g sculta-3d"),
         ("Blender", shutil.which("blender") or di("Blender Foundation/Blender */blender.exe"), pilih("brew install --cask blender", "winget install --id BlenderFoundation.Blender -e", "sudo snap install blender --classic")),
         ("Chrome (untuk r3d coba)", shutil.which("google-chrome") or di("Google/Chrome/Application/chrome.exe") or mac and Path("/Applications/Google Chrome.app").exists(), pilih("brew install --cask google-chrome", "winget install --id Google.Chrome -e", "https://www.google.com/chrome/"))]
    if w: A.append(("Git Bash (untuk bangun.sh)", shutil.which("git"), "winget install --id Git.Git -e"))
    print("\nAlat yang dibutuhkan (tidak dipasang otomatis):")
    for n, ada, cara in A: print(f"  {'ada  ' if ada else 'BELUM'} {n}" + ("" if ada else f": {cara}"))
    print("  Playwright dan paket Python lain diunduh uv sendiri saat pertama dipakai.")


def main(a):
    if len(a) > 1 or a and a[0] not in ("default", "manual", "copot"): sys.exit(__doc__)
    if not a:
        print("1. Default: tiap permintaan 3D otomatis memakai alur ini\n2. Manual: hanya kalau skill replika-3d disebut")
        try: a = [{"": "default", "1": "default", "2": "manual"}[input("Pilih 1 atau 2 [1]: ").strip()]]
        except (KeyError, EOFError): sys.exit("Tidak dipasang. Pilih 1 atau 2, atau jalankan: pasang.py default|manual|copot")
    mode = a[0]; semua = daftar_agent(); agent = {n: x for n, x in semua.items() if x}
    kabar = atur_aturan(agent, mode == "default")
    # ~/.agents/skills selalu diisi: perintah di SKILL.md menunjuk ke sana, dan agent lain membacanya
    folder = list(dict.fromkeys([x[2] for x in agent.values() if x[2] != RUMAH / ".agents/skills"] + [RUMAH / ".agents/skills"]))
    tempat = [f / "replika-3d" for f in folder]; panel = RUMAH / "Documents/3d/viewer"
    if mode == "copot":
        for p in [q for q in [*tempat, panel] if milik_kita(q)]:  # didata dulu, karena tautan bisa saling menunjuk
            if os.path.lexists(p): buang(p); print("dilepas:", p)
        shutil.rmtree(REPO / ".manual", ignore_errors=True); print(*kabar, sep="\n")
        print("Aturan 3D bertanda sudah dihapus. Proyek di ~/Documents/3d dan cadangan di ~/.replika-3d tidak disentuh."); return
    asal = skill_manual() if mode == "manual" else REPO / "skill"; cara = {}
    for ke in tempat: cara[ke] = taruh(asal, ke)
    cara[panel] = taruh(REPO / "viewer", panel)
    if mode == "default": shutil.rmtree(REPO / ".manual", ignore_errors=True)
    contoh = RUMAH / "Documents/3d/dudukan-hp"
    if not contoh.exists(): shutil.copytree(REPO / "contoh/dudukan-hp", contoh)
    print(f"Terpasang, mode {mode}.")
    for k, c in cara.items(): print(f"  {c}: {k}")
    for k in kabar: print(" ", k)
    x = [n for n, v in semua.items() if not v and "~" not in n]
    if x: print("  dilewati, tidak ada di laptop ini:", ", ".join(x))
    if "salinan" in cara.values(): print("  Tautan tidak bisa dibuat, jadi disalin. Sesudah git pull, jalankan pasang.py lagi.")
    cek_alat()


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
