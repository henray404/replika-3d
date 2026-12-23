# replika-3d

Alat untuk AI (Claude Code, Codex, dan lainnya) membuat model 3D yang mirip benda aslinya, dengan panel 3D di browser.

## Pasang

Pasang di sistem tempat AI-nya berjalan. Kalau AI-nya di Windows, pasang di Windows, jangan di WSL.

```
git clone https://github.com/henray404/replika-3d
cd replika-3d
python3 pasang.py        # Windows: py pasang.py
```

Pemasang bertanya satu hal. Pilihannya juga bisa langsung ditulis:

| Perintah | Hasil |
|---|---|
| `pasang.py default` | Tiap permintaan 3D otomatis memakai alur ini |
| `pasang.py manual` | Dipakai hanya kalau kamu menyebut skill `replika-3d` |
| `pasang.py copot` | Melepas semuanya. Proyek 3D tidak disentuh |

Pilihan bisa diganti kapan saja dengan menjalankan ulang. Berkas dan skill lama dicadangkan ke `~/.replika-3d/cadangan/`.
Di akhir, pemasang menyebut alat yang belum ada (uv, node, sculta, Blender, Chrome) beserta perintah pemasangannya.

## Perbarui

`git pull`. Jalankan `pasang.py` lagi kalau `aturan.md` berubah, atau kalau pemasang bilang berkasnya disalin.
Kalau folder clone dipindah, jalankan `pasang.py` lagi.

## Isi

- `skill/`: skill `replika-3d`, alat `r3d`, dan contoh skrip
- `viewer/`: panel 3D, dipasang di `~/Documents/3d/viewer`
- `aturan.md`: aturan 3D untuk instruksi global agent
- `contoh/dudukan-hp/`: contoh proyek lengkap, disalin ke `~/Documents/3d/`

## Windows

- Di PowerShell pakai `r3d.cmd` dan `py buka.py`. Di Git Bash, `r3d` dan `buka.sh` bisa dipakai.
- `r3d` memakai Python milik uv, diunduh otomatis kalau belum ada. Python lain di PATH tidak dipakai.
- Mengubah ukuran lewat panel menjalankan `bangun.sh`, jadi butuh Git for Windows.
- Antrean render hanya berlaku antar `r3d`. Blender yang dijalankan di luar `r3d` tidak terdeteksi.

Tes: `tes_pasang.py` untuk pemasang, `skill/scripts/uji.py` untuk alat ukur (memakai Blender).
