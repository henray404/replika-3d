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
| `kamera` | `kamera.json` (kamera dan titik 3D) dan `titik.json`. Isi kamera: log fokus piksel, 3 angka putaran, 3 angka geseran. `SALAH` (terbalik, fokus terlalu pendek) membuatnya keluar 1; `PERINGATAN` (hampir sebidang, terlalu jauh, jarak tidak terkunci) tidak. Periksa jaraknya di sana sebelum lanjut |
| `lembar <gambar>` | Untuk desain fiksi: `ref/depan.png`, `kiri.png`, `belakang.png`, lalu `kamera.json`, `titik.json`, dan `garis` otomatis. Menolak lembar yang tampaknya tidak cocok. Butuh `resmi` untuk Z. Menurunkan `p95_persen` sampai batasnya paling banyak 2% tinggi, dan menyimpan garis aslinya di `ref/garis-lembar.json` |
| `pas [foto...]` | Menyetel parameter `bentuk.py` ke garis foto acuan dan ukuran resmi, menulis `param.json`. Kemajuannya ditulis tiap 5 detik. Keluar 1 kalau masih ada yang belum pas. Lihat bagian "Pencocok otomatis" |
| `ukur` | tabel lulus/belum, `render/cek/*.png` (hijau foto, oranye model), `ringkas.json`. Kode keluar 1 kalau belum lulus atau modelnya berlubang (lihat "Lubang"). Untuk lembar desain: `LEMBAR DIUBAH` kalau ada titik lembar yang dibuang atau digeser, atau batasnya dilonggarkan; gagal selama `"alasan": {"<foto>" atau "batas": "..."}` di `proyek.json` belum diisi |
| `cek [--zebra] [foto...]` | `render/banding.jpg` atau `render/zebra.jpg` |
| `lihat [--zebra] [az,el[,zoom]...] [model]` | `render/lihat.jpg` atau `render/lihat_zebra.jpg` dari sudut bebas. az 0 = depan, 90 = sisi +X, 180 = belakang; el 90 = atas, -90 = bawah. Tanpa sudut: empat arah. Di PowerShell beri tanda kutip: `"30,25"` |
| `warna [foto...]` | `render/warna.jpg`: render kecil dengan bahan dan cahaya `akhir`, plus beda warna di kotak `warna` |
| `akhir [foto...]` | langsung kembali; selesai kalau `render/akhir.log` berisi SELESAI. Foto pertama jadi `preview.png` |
| `coba` | Menjalankan semua aksi `coba.json` di panel dengan Chrome terpisah: tabel hasil dan `render/coba/*.png`. Butuh panel aktif (`buka.sh`). Yang seharusnya bergerak tetapi diam ditulis `Tidak bergerak` dan dihitung gagal. Gagal juga: putaran di luar 50-150% dari yang diminta, tombol geser yang bergerak kurang dari separuh `batas`-nya, dan dorongan tanpa `lulus` yang menggeser induknya lebih dari 5 mm. Engsel yang sudah di sasaran dijalankan sesudah percobaan ke sudut lain |
| `makhluk <skrip.py> [...]` | Menjalankan skrip proyek dengan paket `makhluk`. Nama yang belum didefinisikan ditolak sebelum skrip mulai. Lihat `makhluk.md` |
| `potret [nama,...] [persen] [sampel] [adegan.json]` | `render/p_<nama>.png` dari `render/adegan.json`, bawaan 40 persen dan 48 sampel. Semua foto yang punya `acuan` dan sudah pernah dirender disandingkan di `render/sanding.jpg`; yang tidak dirender kali ini bertanda "render lama" |
| `tahap <nama>` | `waktu.jsonl`. Tahap referensi, kamera, bentuk, dan akhir dimulai otomatis oleh alatnya; `detail` dan `selesai` dipanggil sendiri |

Render dan `panggang` mengantre dengan render `r3d` dan Blender lain. Kuncinya lepas sendiri kalau prosesnya mati. Pekerjaan GPU selain Blender tidak terdeteksi, jadi cek sendiri.
Foto PNG atau WebP transparan diratakan ke latar polos oleh `unduh`, `kisi`, `jiplak`, dan `kamera`; aslinya di `ref/asli/`. Foto yang sudah ada di `kamera.json` tidak disentuh.
Part berulang (tombol, baut, lubang) tidak butuh alat sendiri: di Sculta pakai `at=[(x,y,z), ...]`, atau `inst(part, at=..., rot=...)`.

## Lubang
`ukur` gagal dengan tulisan `BERLUBANG` kalau:
- ada tepi jala terbuka selebar lebih dari 2x batas p95 yang terlihat dari luar. Stiker, tulisan, dan sisi terbuka yang tertutup part lain dilewati;
- ada permukaan `bentuk.py` yang tidak ada di model dan jaraknya lebih dari 2,5x batas p95, misalnya potongan tombol yang tembus. Ini hanya diperiksa kalau `param.json` ada.

Kalau bukaannya memang ada di benda asli, tulis di `proyek.json`: `"terbuka": ["Gelas", "bentuk"]` (awalan nama part; `"bentuk"` mematikan pemeriksaan kedua).

Batas p95 dihitung dari ukuran terbesar model di foto itu, jadi benda kecil di proyek besar tidak mendapat batas yang longgar.

## Pencocok otomatis
Syaratnya `titik.json` sudah ada, dari `r3d kamera` atau `r3d lembar`. Bentuknya tetap milik proyek, di `bentuk.py` (atau file di `"bentuk"` pada `proyek.json`):

```python
import numpy as np
PARAM = {"lebar": (70, 50, 90), "tebal": ([10, 12, 9], 5, 20)}   # nama: (awal, paling kecil, paling besar)
def sdf(p, x, y, z): ...        # mm, negatif di dalam; atau def jala(p): return trimesh.Trimesh
```

- Pilih `sdf` untuk bentuk organik. Pilih `jala` untuk bentuk kotak, termasuk STL hasil Sculta yang dibangun dari `p`.
- Boleh ditambah: argumen terakhir `pose` (isi `model` foto itu), `syarat(p)` berisi selisih mm yang harus nol (misalnya titik 3D pasti), dan `LEWATI = ["kaki"]` untuk awalan garis atau ukuran yang belum ada di bentuk ini.
- Permukaan `sdf` dihaluskan sendiri (`jalur halus`); lekuk tajam dibiarkan. Kalau ada garis foto yang keluar batas, `pas` mengulang dari awal dengan foto sebagai penentu (`jalur foto`), dan hasilnya bisa lebih bergelombang.
  Untuk `jala` tidak ada penghalusan. Keduanya diperiksa dengan `lihat --zebra`.
- Skrip pembangun model membaca `param.json`. `pas` berikutnya mulai dari angka di sana; hapus filenya untuk mulai dari `PARAM`.
- Foto ujian tidak dibaca. Hasil `pas` bukan bukti lulus: bangun modelnya, lalu `ukur`.
- Parameter yang "mentok di batas" berarti rentangnya kurang, atau bentuknya butuh parameter lain.
- `bentuk.py` hanya boleh mengimpor numpy, scipy, trimesh, pillow, dan opencv. Jangan menjalankan apa pun saat diimpor, karena tiap proses mengimpornya lagi.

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
