# Mode cepat: membagi kerja ke subagent

Hanya dibaca kalau mode cepat dipakai. Paling banyak 3 subagent berjalan bersamaan.

## Pembagian
| Mulai sesudah | Subagent | Hasil |
|---|---|---|
| Tahap 1 lulus | **Data**: berat, gesekan, dan bahan dari sumber yang bisa dibuka | `coba.json`, `beban.json` kalau menahan beban, `sumber-angka.md` |
| Tahap 2 lulus | **Jiplak**: garis luar per bagian, 2-3 foto acuan per subagent | `bagian/garis-<foto>.json` |
| Tahap 2 lulus | **Detail**: satu kelompok part per subagent (roda, lampu, keyboard, port) | `bagian/<kelompok>.sculta` atau `.py` |

Kerja sendiri, jangan dibagi: titik ciri dan kamera, bentuk bodi, penggabungan, render, dan keputusan lulus.
Jangan panggil subagent untuk kerja yang kamu perkirakan selesai kurang dari 2 menit. Membaca konteksnya saja makan waktu.
Mulai bodi begitu subagent jalan. Jangan menunggu mereka.

## Sebelum memanggil
Tulis `bagian/kontrak.md`, paling banyak 40 baris:
- sumbu, satuan, titik nol, dan ukuran resmi;
- titik 3D dari `kamera.json` yang dipakai tiap kelompok, sebagai angka;
- bidang atau permukaan bodi tempat tiap kelompok menempel, dan celahnya;
- nama part dan bahan yang harus dipakai.

Isi pesan ke subagent: jalur `bagian/kontrak.md`, foto yang perlu dilihat (paling banyak 3), satu file yang boleh ditulis, dan syarat selesainya.

## Aturan subagent
- Hanya menulis file miliknya. Jangan mengubah `proyek.json`, kontrak, atau file kelompok lain.
- Build paralel tidak boleh menulis file yang sama, termasuk file antara. Beri tiap build nama keluaran sendiri, misalnya `bagian/<kelompok>.glb`.
- Jangan membuka foto `ujian`, menjalankan `r3d`, atau merender. Cukup pastikan filenya bisa dibangun tanpa error.
- Jawab paling banyak 8 baris: file, ukuran luar, asumsi, dan yang belum yakin.

## Menggabungkan
1. Masukkan garis ke `proyek.json`, lalu `kamera` dan `ukur`.
2. Pasang tiap kelompok ke bodi, lalu `cek` sekali untuk semuanya.
3. Kelompok yang meleset kamu perbaiki sendiri. Jangan dikirim balik, kecuali harus dibuat ulang dari awal.
