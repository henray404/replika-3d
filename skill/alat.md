# Format proyek.json dan alat r3d

Sumbu model dan titik, dalam mm: **X** ke kanan pada foto depan, **Y** ke belakang (depan benda = -Y), **Z** ke atas. Bidang simetri X = 0.
Ini sama dengan GLB standar (meter, Y ke atas, depan +Z) setelah dibuka di Blender. Model boleh `.glb` (meter) atau `.stl` (mm, Z ke atas).

```json
{
 "judul": "Contoh", "model": "model.glb",
 "ukuran": [{"nama": "panjang", "sumbu": "Y", "resmi": 4800, "tanpa": ["Pelat"]}],
 "batas": {"ukuran_persen": 0.5, "p95_persen": 1.5},
 "sumber": {"samping": ["https://situs-a/1.jpg", "https://situs-b/2.jpg"]},
 "titik3d": {"roda_depan": [null, -1460, 335], "roda_belakang": [null, 1460, 335], "logo": [0, null, null]},
 "foto": {
  "samping": {"file": "ref/samping.jpg", "peran": "acuan", "arah": [1, 0, 0.1],
              "titik": {"roda_depan": [815, 1281], "lampu": [654, 1036], "lampu-": [270, 325]},
              "garis": {"atap": [[1063, 930], [1107, 902]]}}
 }
}
```

- `model` di dalam satu foto atau satu `ukuran`: file untuk pose itu, misalnya `"model": "model_tutup.glb"`. Tanpa itu dipakai `model` utama.
  Titik di bagian yang bergerak diberi nama berbeda per pose, karena posisi 3D-nya berbeda.
- `fokus` di dalam foto: label bebas, misalnya `"fokus": "hp"`. Foto berlabel sama berbagi satu panjang fokus dalam piksel.
  Hanya untuk foto dari kamera dan zoom yang sama. Boleh dipotong di tengah, tidak boleh diubah ukurannya.
- `kasar` di dalam foto: jiplakan kasar per bagian, 3 titik atau lebih. `r3d jiplak` merapatkannya menjadi `garis`.
- `warna` di dalam foto: `{"nama": [x0, y0, x1, y1]}`, kotak piksel yang rata dan bebas pantulan, untuk `r3d warna`.
- `tanpa`: awalan nama part yang tidak dihitung di ukuran itu. Hanya berlaku untuk GLB.
- `titik3d`: angka pasti saja, `null` dicari. Minimal dua angka di sumbu yang sama, misalnya jarak sumbu roda. Angka kira-kira merusak kalibrasi.
- `arah`: vektor kasar dari benda ke kamera. Kiri/kanan dan depan/belakang harus benar, sisanya boleh meleset.
  Untuk foto dari tepat atas, putar dulu supaya sisi atas gambar = +Y.
- `titik`: piksel asli. Akhiran `-` = cerminan titik itu (X negatif). Isi 8 sampai 30 per foto, menyebar, dan sebagian besar terlihat di minimal 2 foto.
  Foto ujian butuh minimal 6 titik yang juga ada di foto acuan, atau yang ketiga angkanya pasti di `titik3d`.
- Satu file satu pandangan. Potong foto gabungan dulu, dengan benda di tengah potongan.
- `garis`: jiplakan garis luar per bagian. Tiap foto yang diuji butuh `garis`. Sesudah mengubahnya, jalankan `kamera` lagi, lalu `ukur`.
  Awali nama dengan bagian utamanya (`tutup_kiri`, `alas_depan`), supaya `ukur` bisa memperingatkan bagian yang tidak dikenai foto ujian.

| Perintah | Hasil |
|---|---|
| `unduh` | `ref/<nama>.jpg`, `ref/sumber.json`, `ref/lembar.jpg`. Batas 20 detik per URL, 6 sekaligus, lalu pindah ke URL berikutnya |
| `kisi <foto> x0 y0 x1 y1 [skala] [gamma]` | `ref/kisi.jpg` berlabel piksel asli. Naikkan gamma untuk tepi gelap di bayangan |
| `jiplak <foto> [radius] [bagian...]` | `garis` di `proyek.json` dan `ref/jiplak.jpg`. Lihat gambarnya; di bayangan bisa menempel ke tepi yang salah, ulangi bagian itu dengan radius kecil |
| `kamera` | `kamera.json` (kamera dan titik 3D) dan `titik.json`. Isi kamera: log fokus piksel, 3 angka putaran, 3 angka geseran. `SALAH` (terbalik, fokus terlalu pendek) membuatnya keluar 1; `PERINGATAN` (hampir sebidang, terlalu jauh) tidak |
| `lembar <gambar>` | Untuk desain fiksi: `ref/depan.png`, `kiri.png`, `belakang.png`, lalu `kamera.json`, `titik.json`, dan `garis` otomatis. Menolak lembar yang tampaknya tidak cocok. Butuh `resmi` untuk Z |
| `ukur` | tabel lulus/belum, `render/cek/*.png` (hijau foto, oranye model), `ringkas.json`. Kode keluar 1 kalau belum lulus |
| `cek [--zebra] [foto...]` | `render/banding.jpg` atau `render/zebra.jpg` |
| `warna [foto...]` | `render/warna.jpg`: render kecil dengan bahan dan cahaya `akhir`, plus beda warna di kotak `warna` |
| `akhir [foto...]` | langsung kembali; selesai kalau `render/akhir.log` berisi SELESAI. Foto pertama jadi `preview.png` |
| `coba` | Menjalankan semua aksi `coba.json` di panel dengan Chrome terpisah: tabel hasil dan `render/coba/*.png`. Butuh panel aktif (`buka.sh`) |
| `tahap <nama>` | `waktu.jsonl`. Tahap referensi, kamera, bentuk, dan akhir dimulai otomatis oleh alatnya; `detail` dan `selesai` dipanggil sendiri |

Render mengantre dengan render `r3d` dan Blender lain. Pekerjaan GPU selain Blender tidak terdeteksi, jadi cek sendiri.
Untuk pencocokan otomatis, `scripts/pas_foto.py` memakai `render/cek/<foto>.npz` dari `ukur`.

## Warna
Warna dari trimesh dibulatkan ke 8 bit linear, sehingga hitam bergeser jadi ungu atau hijau. Sesudah `scene.export("model.glb")`:

```python
import sys; from pathlib import Path; sys.path.insert(0, str(Path.home() / ".agents/skills/replika-3d/scripts"))
from warna_glb import warna
warna("model.glb", {"nama bahan": "#17181a"})   # sRGB; bahan yang tidak disebut tidak diubah
```

Batas `r3d warna`: cahaya foto, white balance, dan pantulan ikut terbaca, jadi angkanya petunjuk dan bukan syarat lulus.
- `terang` paling tidak bisa dipercaya. Yang berguna adalah urutannya: bahan yang lebih gelap di foto harus lebih gelap juga di render.
- `rona` di atas kira-kira 8 perlu dilihat, kecuali fotonya memang kekuningan atau kebiruan. Bandingkan dengan benda putih atau abu-abu di foto yang sama.
- Bahan mengilap dan logam memantulkan sekitarnya. Ambil kotak di daerah yang rata, dan bandingkan lebih dari satu foto.
