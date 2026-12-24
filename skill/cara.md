# Cara membuat bentuk, per jenis benda

## Kotak dan mekanis: Sculta
Contoh jadi: `~/Documents/3d/dudukan-hp/`. Jadikan ukuran resmi parameter, lalu turunkan ukuran lain darinya.
Posisi tombol dan lubang diambil dari titik 3D di `kamera.json`, jangan ditebak dari satu foto.

Batas Sculta 0.4.7 (npm):
- `load()` file mesh tidak jalan di CLI. Pakai JS API `insertAsset` (contoh: `contoh/stick-ps4/ekspor.mjs` di folder skill ini).
- OBJ paling banyak 200.000 segitiga. Panggilan macro paling banyak 2.048.
- Membelah cangkang mesh padat dengan boolean bisa gagal di mode strict. Belah di SDF sebelum jadi mesh.
- Mesh dari SDF tidak menghasilkan STEP yang bisa diedit. Bilang ke user kalau mereka butuh STEP.

## Organik: SDF
Contoh skrip: `contoh/stick-ps4/` di folder skill ini (`bentuk.py`, `cocokkan.py`). Untuk dibaca; foto dan modelnya tidak ikut.
- Parameter sedikit: posisi, lebar, dan tebal per bagian. Penampang berubah mulus di sepanjang bagian.
- Jangan menebak angka satu per satu. Tulis `bentuk.py`, lalu `r3d pas` (format di `alat.md`).
  Ulangi dari nilai awal lain kalau hasilnya meragukan; kalau jawabannya sama, hasilnya stabil.
- Gagal: rantai bola atau kerucut disambung. Hasilnya barbel, dengan pinggang sempit dan ujung menggembung.

## Panel mengilap: kerangka kasar yang dicocokkan
Contoh skrip: `contoh/byd-seal/src/` di folder skill ini. Untuk dibaca; foto, data, dan modul pendukungnya tidak ikut. Pelajari `garis3d.py`, `bodi.py`, `ukir.py`, `bagian.py`, `rakit.py`; angka di dalamnya khusus BYD Seal.
1. **Kurva 3D.** Jiplak garis yang sama di 2 foto atau lebih, lalu hitung kurva 3D-nya dengan kamera dari `r3d kamera` (`garis3d.py`).
2. **Bodi dasar** (`bodi.py`). Setengah bodi, kerangka sekitar 500 titik, permukaan Catmull-Clark. `least_squares` menarik permukaan ke kurva dan siluet,
   dengan energi kelengkungan di sepanjang garis kerangka supaya mulus.
   Masukkan panjang, lebar, dan tinggi resmi sebagai syarat berbobot besar di titik terluar. Di BYD ini terlewat dan panjangnya kurang 51 mm.
3. **Periksa zebra** sebelum detail apa pun.
4. **Lekuk tajam** (garis bahu, lipatan kap) sebagai geseran searah normal (`ukir.py`). Jangan memaksa kerangka kasar mengikutinya.
   Rapatkan jala hanya di sekitar lekuk, kalau tidak bayangannya bergerigi.
5. **Potong jadi panel** (`bagian.py`): poligon di koordinat foto, tepi ditarik 1,7 mm dan dilipat ke dalam 14 mm.
   Dinding celah dibuat part gelap sendiri.
6. **Rakit** (`rakit.py`). Tiap kaca transparan diberi titik pusat sendiri, supaya urutan gambarnya benar di panel.

Gagal di BYD: mesh rapat yang semua titiknya bebas, dimuluskan dengan Laplacian. Zebra bergelombang, muncul duri, garis tengah tidak stabil, dan sekitar 7 menit terbuang.
Titik bebasnya terlalu banyak dibanding data foto, jadi galat jiplakan ikut terbentuk di permukaan. Kerangka kasar membatasi kebebasan itu.

## Makhluk dan organik realistis
Urutan, alat, dan syarat lulus: `makhluk.md`. Contoh memakai alatnya: `contoh/kepala-kadal/`.

Gagal:
- Keping sisik tempelan (pelat terpisah yang disebar di atas badan), walaupun palet dan normal map-nya sudah diperbaiki. Hasilnya tetap mainan, karena sela, lipatan, dan bayangannya tidak menyambung. Buang, jangan ditambal.
- Menilai kulit di bawah lampu datar atau HDRI mendung saja: semuanya tampak seperti batu.
- Membuat seluruh badan sebelum kepalanya lulus: kesalahan bahan terulang di semua bagian.

## Kesalahan proses yang sudah pernah terjadi
| Yang terjadi | Akibat | Pencegahan |
|---|---|---|
| Stik: mulai modeling tanpa referensi | v1 sampai v4 dirombak | Tahap 1 |
| Stik: gambar teknik dianggap paling benar | Ujung gagang gemuk 3-5 mm | Foto di atas gambar teknik |
| Stik: IoU 0,95 dipakai sebagai bukti mirip | Selisih 3-5 mm tidak kelihatan | p95 per bagian |
| Stik: foto dan render dijejerkan dari sudut berbeda | Selisih disangka efek sudut | `r3d cek` memakai kamera foto |
| Stik: pemisah latar otomatis di foto berbayang | Bayangan terbaca sebagai benda | Jiplak manual dengan `r3d kisi` |
| Stik dan G14: jiplak dengan SAM 2.1 small dari titik ciri | Meleset 10 mm atau lebih di 7 dari 14 foto | `r3d jiplak` dari titik kasar |
| BYD: foto penguji sama dengan foto acuan | Kemiripan di luar foto itu tidak terbukti | Foto berperan `ujian` |
| BYD: unduhan macet | 2 menit terbuang | `r3d unduh` dengan URL cadangan |
| BYD: 35 kali menulis file tambalan sementara | Waktu habis menulis kode pengubah kode | Edit skrip langsung, beberapa perbaikan sekaligus |
| MacBook: satu render 5,6 menit, kemungkinan berebut GPU | Sepertiga waktu kerja habis menunggu | Antrean `r3d akhir`, jalan di latar belakang |
