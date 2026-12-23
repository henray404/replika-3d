"""Isi angka dari ukuran.json ke skrip Sculta: python3 ukuran.py bodi.sculta > model.sculta   (dijalankan di folder proyek)
Baris "NAMA = 12.5" di skrip diganti nilainya kalau NAMA ada di ukuran.json. Skrip Python cukup membaca ukuran.json sendiri."""
import json, re, sys
U = {u["nama"]: u["nilai"] for u in json.load(open("ukuran.json", encoding="utf-8"))["ukuran"]}; s = open(sys.argv[1], encoding="utf-8").read()
for n, v in U.items():
    s, k = re.subn(rf"(?m)^({re.escape(n)}\s*=\s*)-?[\d.]+", lambda m: m[1] + repr(v), s)
    if k != 1: sys.exit(f"{n}: ditemukan {k} baris di {sys.argv[1]}, harusnya 1")
sys.stdout.reconfigure(encoding="utf-8", newline="\n"); sys.stdout.write(s)
