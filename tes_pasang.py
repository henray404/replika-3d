"""Tes pemasang di HOME sementara: python3 tes_pasang.py. Berkas asli di laptop ini tidak disentuh."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

SINI = Path(__file__).resolve().parent; T = Path(tempfile.mkdtemp()).resolve(); n = 0
AWAL = "<!-- replika-3d: awal"
KERJA = T / "clone"; shutil.copytree(SINI, KERJA, ignore=shutil.ignore_patterns(".git", ".manual", "__pycache__"))
ATURAN = (KERJA / "aturan.md").read_text(encoding="utf-8").strip()


def rumah(isi={}):
    """isi: jalur -> teks, atau Path tujuan tautan."""
    global n; n += 1; h = T / f"h{n}"; h.mkdir()
    for k, v in isi.items():
        p = h / k; p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(v, Path): os.symlink(h / v, p, target_is_directory=(h / v).is_dir())
        else: p.write_bytes(v.encode())
    return h


def pasang(h, *a, masuk="", kode=0, salin=False):
    e = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "CODEX_HOME")} | {"HOME": str(h), "USERPROFILE": str(h), "PATH": str(T), "PYTHONUTF8": "1"}
    tolak = "os.symlink=lambda *a,**k:exec('raise OSError');" if salin else ""  # meniru Windows tanpa izin membuat tautan
    r = subprocess.run([sys.executable, "-c", f"import os,runpy,sys;sys.argv=sys.argv[1:];{tolak}runpy.run_path(sys.argv[0],run_name='__main__')", str(KERJA / "pasang.py"), *a], input=masuk, env=e, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == kode, r.stdout + r.stderr; return r.stdout + r.stderr


def isi(p): return p.read_bytes().decode()
def jumlah(h, *f): return [isi(h / x).count(AWAL) if (h / x).exists() else 0 for x in f]


C, X, A = ".claude/CLAUDE.md", ".codex/AGENTS.md", ".agents/AGENTS.md"
try:
    for salin in (False, True):
        if not salin:
            try: os.symlink(T, T / "coba-tautan", target_is_directory=True); bisa = True
            except OSError: bisa = False; print("DILEWATI: tautan, sistem ini menolak membuatnya"); continue
        lama = {C: "# Punya user\r\nbaris dua\r\n", X: "tanpa baris baru di akhir"}; h = rumah(lama); s, u, v = h / ".claude/skills/replika-3d", h / ".agents/skills/replika-3d", h / "Documents/3d/viewer"
        o = pasang(h, "default", salin=salin); assert jumlah(h, C, X) == [1, 1] and "Gemini CLI" in o and "BELUM uv" in o, o
        assert all((p / "SKILL.md").is_file() for p in (s, u)) and (v / "live.py").is_file() and s.is_symlink() != salin and (h / "Documents/3d/dudukan-hp/model.glb").is_file()
        assert ATURAN in isi(h / X) and ATURAN.replace("\n", "\r\n") in isi(h / C) and all(isi(h / k).startswith(t) for k, t in lama.items())
        assert sorted(isi(p) for p in (h / ".replika-3d/cadangan").glob("*/*")) == sorted(lama.values())
        subprocess.run([sys.executable, str(v / "live.py"), "coba", "10", "Mulai"], check=True); assert (h / "Documents/3d/coba/live.json").is_file(), "panel menulis di luar ~/Documents/3d"
        e = os.environ | {"PWD": str(v)}; r = subprocess.run([sys.executable, "live.py", "nisbi", "10", "Mulai"], cwd=v, env=e, capture_output=True, text=True)
        assert r.returncode == 0 and (h / "Documents/3d/nisbi/live.json").is_file(), "jalur relatif dari folder tautan memakai akar yang salah: " + r.stderr
        kini = {k: isi(h / k) for k in lama}; pasang(h, "default", salin=salin); assert kini == {k: isi(h / k) for k in lama}, "ulang mengubah berkas"
        (h / C).write_bytes((isi(h / C) + "tambahan\r\n").encode())
        pasang(h, "manual", salin=salin); assert isi(h / C) == lama[C] + "tambahan\r\n" and isi(h / X) == lama[X]
        assert "disable-model-invocation: true" in isi(s / "SKILL.md") and (u / "scripts/r3d").is_file() and "implicit_invocation: false" in isi(u / "agents/openai.yaml")
        pasang(h, "default", salin=salin); assert jumlah(h, C, X) == [1, 1] and "disable-model" not in isi(s / "SKILL.md")
        (h / X).write_bytes((isi(h / X) + "sesudah").encode())
        pasang(h, "copot", salin=salin); assert isi(h / X) == lama[X] + "\nsesudah" and isi(h / C) == lama[C] + "tambahan\r\n" and not any(os.path.lexists(p) for p in (s, u, v))
        assert (KERJA / "skill/SKILL.md").is_file() and (KERJA / "viewer/live.py").is_file(), "clone ikut terhapus"
        print(f"lulus: default, ulang, manual, kembali ke default, copot ({'salinan' if salin else 'tautan'})")

    h = rumah({X: "a\n"}); pasang(h, masuk="2\n"); assert jumlah(h, X) == [0]; pasang(h, masuk="1\n"); assert jumlah(h, X) == [1] and not (h / ".claude").exists()
    pasang(h, kode=1); pasang(h, "salah", kode=1); print("lulus: pertanyaan, dan agent yang tidak ada dilewati")

    h = rumah({".claude/skills/replika-3d/SKILL.md": "buatan user"}); pasang(h, "default"); assert jumlah(h, C) == [1] and any("buatan user" in isi(p / "SKILL.md") for p in (h / ".replika-3d/cadangan").glob("*/*") if p.is_dir())
    pasang(h, "copot"); assert not (h / C).exists(); print("lulus: skill lama dicadangkan, berkas buatan pemasang dibersihkan")

    h = rumah({C: "utuh\n" + AWAL + ", diatur oleh pasang.py -->\nputus"}); lama = isi(h / C); pasang(h, "default", kode=1); assert isi(h / C) == lama and not (h / ".agents").exists()
    h = rumah({X: ""}); (h / X).write_bytes("é".encode("utf-16")); pasang(h, "default", kode=1); assert not (h / ".agents").exists(); print("lulus: penanda rusak dan bukan UTF-8 ditolak sebelum ada yang berubah")

    if bisa:
        susun = lambda t: rumah({A: t, C: "@~/.agents/AGENTS.md\npunya claude\n", ".claude/skills/replika-3d/SKILL.md": "x", X: Path(A), ".gemini/config/AGENTS.md": Path(A), ".agents/skills/replika-3d": Path(".claude/skills/replika-3d")})
        h = susun("# Aturan\n"); pasang(h, "default"); pasang(h, "default"); assert jumlah(h, A, C) == [1, 0] and (h / X).is_symlink() and (h / ".gemini/config/skills/replika-3d/SKILL.md").is_file()
        pasang(h, "copot"); assert isi(h / A) == "# Aturan\n" and (h / X).is_symlink() and not os.path.lexists(h / ".agents/skills/replika-3d")
        t = "# Aturan\n\n## Desain 3D\npunya user\n"; h = susun(t); o = pasang(h, "default"); assert jumlah(h, C) == [0] and isi(h / A) == t and "dibiarkan" in o
        assert "hapus sendiri" in pasang(h, "manual"); print("lulus: susunan tautan seperti di Mac, aturan masuk sekali, bagian tanpa penanda dibiarkan")
        h = rumah({A: "a\n", C: "c\n", X: "x\n"}); pasang(h, "default"); assert jumlah(h, A, C, X) == [1, 1, 1]
        (h / X).unlink(); os.symlink(h / A, h / X); (h / C).write_bytes((isi(h / C) + "@~/.agents/AGENTS.md\n").encode()); pasang(h, "default"); assert jumlah(h, A, C) == [1, 0]; print("lulus: blok ganda dirapikan sesudah berkas ditautkan")
finally: shutil.rmtree(T)
