# Percobaan di meja dan lantai

Simpan [contoh ini](contoh-dudukan-hp.json) sebagai `coba.json` di sebelah `live.json`. Data dibaca dengan GET setiap kali mode dibuka. Pakai nama part persis, tanpa regex atau ekspresi. Semua ukuran dalam mm, sudut dalam derajat, waktu dalam detik. X ke kanan, Y ke belakang, Z ke atas. Permukaan datar berada di Z = 0. Simulasi mengonversi ke SI.

## Benda

- `gabung` berisi daftar seperti `{"id":"alas","part":["alas","baut","mur"],"mu":0.6,"grid":64}`. Setiap part harus masuk tepat satu kelompok. Tanpa daftar, semua part menjadi satu benda bernama `model`. Semua kelompok memakai koordinat model asli dengan pergeseran Z yang sama untuk menempatkan titik terendah di permukaan. ID harus unik. ID `meja` sudah terpakai.
- `bahan` dipetakan menurut nama part, misalnya `{"alas":{"rho":1240,"isi":0.4}}`. Massa jenis dalam kg/m³ dan fraksi padat efektif 0,001–1 termasuk kulit cetak. Bawaan 1240 dan 0,4. Isi 1 untuk benda pejal. Gunakan mesh tertutup dengan arah segitiga konsisten.
- `benda` memuat alat uji tambahan, misalnya `{"id":"HP","jenis":"hp","ukuran":[78,160,9],"gram":230,"pos":[0,21.5,89],"sudut":-20,"mu":0.4}`. Posisi di pusat, sudut terhadap X. Ukuran HP berupa lebar, tinggi, tebal. Untuk `kotak` pakai X,Y,Z, untuk `bola` tiga diameter yang sama dan untuk `silinder` diameter, diameter, tinggi. Batas 30 benda.
- `mu` koefisien gesek 0–3, bawaan 0,5. Meja 0,35. MuJoCo mengambil nilai lebih besar pada prioritas sama. Benda tambahan diprioritaskan saat bertemu model atau meja.
- Kelompok atau benda boleh punya `sendi` terhadap dunia, misalnya `{"jenis":"engsel","sumbu":[1,0,0],"titik":[0,0,8],"batas":[-20,90],"gesekan":0.003}`. Titik dan sumbu lokal. Engsel memakai derajat dan N·m, `geser` memakai mm dan N. Tanpa sendi benda bergerak bebas.

## Kelompok dan sendi berantai

Contoh lengkap ada di [dudukan HP](contoh-dudukan-hp.json). Lihat [sumber dan asumsi](objek/SUMBER.md) untuk angka yang dipakai.

- Di dalam `gabung`, satu kelompok boleh memakai `"part":"*"` untuk semua part tersisa. Kelompok lain menyebut nama persis dari panel. Urutan tidak membatasi relasi induk dan anak.
- `gram` mengganti massa satu kelompok. Tensor inersia terhadap pusat massa dikalikan rasio massa target terhadap massa mesh. Pusat massa mengikuti bentuk kecuali ada `pusat:[x,y,z]` dalam mm pada koordinat model. Bila pusat diganti, distribusi relatif di sekitar pusat itu dianggap sama. Massa total adalah jumlah massa kelompok, jadi jangan mengisi massa produk lengkap pada tiap anak.
- `sendi.induk` menunjuk ID kelompok atau benda lain. Tanpa induk, sendi tertambat ke dunia seperti sebelumnya. Referensi hilang dan siklus ditolak. Titik engsel part GLB ditulis dalam koordinat model awal, lalu bergerak bersama induk. Gunakan induk GLB untuk part GLB. Tumbukan langsung antara induk dan anak dikecualikan oleh mesin, sehingga batas mekanis perlu ditentukan.
- `sendi.bidang` adalah nama part datar pada kelompok layar dengan sumbu engsel [-1,0,0]. Sudut dari arah tertutup −Y ke +Z dibaca dari normal segitiga terluas. `batas` dan sasaran `putar` adalah sudut absolut. Jika sudut awal di luar batas, data ditolak. Tanpa bidang, nilai awal tetap nol.
- `sendi.pegas` dan `sendi.redam` memakai N·m/rad dan N·m·s/rad pada engsel, atau N/m dan N·s/m pada geseran. Nilai bawaan nol.
- `sendi.roda` menggantikan batas sudut pada engsel roda bersumbu [1,0,0]. Tentukan `r` serta `lebar` dalam mm dan `rem` sebagai batas torsi tahan dalam N·m. Letakkan `titik` dan `pusat` di sumbu tengah roda. Inersia memakai silinder pejal, kontak memakai satu titik di bawah pusat ban. Tidak ada suspensi. Aksi parkir membandingkan rem semua roda dengan semua roda bebas.

## Aksi dan pengukuran

`aksi` berisi hingga 20 tombol. Isi `nama`, `id` sasaran, `jenis`, dan parameter berikut.

| jenis | parameter |
|---|---|
| taruh | `pos` baru, orientasi kembali ke awal |
| jatuh | `mm` tambahan tinggi dari posisi sekarang |
| dorong | `N`, `arah` dunia dan opsional `titik` lokal, bawaan di pusat massa. Meja 8 kg bergerak sepanjang Y dengan pegas balik |
| putar | `derajat` target engsel. `torsi` opsional membatasi motor dalam N·m. Pada engsel berpegas tanpa motor, tahan dengan torsi pegas selama `detik`, lalu lepas. |
| tepi | Lepas kelompok bebas dari keadaan diam di luar tepi meja. Permukaan bawah kolider mulai di Z = 0, lantai di Z = −740 mm. Tampilkan kecepatan vertikal tepat sebelum tumbukan, tanpa syarat lulus. |
| parkir | `rem` boolean. Mulai ulang pada kemiringan terpilih. Dengan `lulus.geser` dalam mm, laporkan apakah mobil tetap di tempat. |
| miring | `derajat` kemiringan meja terhadap X, positif menurunkan sisi depan |

`detik` menentukan lama gaya (bawaan 0,2). Hasil dibaca sekali setelah durasi itu ditambah `tunggu` (bawaan 1). Aksi baru menggantikan pengukuran sebelumnya. `lulus` menggabungkan persyaratan berikut dengan logika DAN.

- `id` benda yang diukur, bawaan sasaran aksi.
- `tegak` sudut maksimum sumbu Z benda dari normal meja. `geser` jarak XY maksimum dari posisi awal aksi relatif terhadap meja.
- `antiGuling:true` memakai sudut puncak normal benda terhadap normal meja sepanjang percobaan. Benda terguling saat sudut mencapai 90°. Gunakan sendiri dengan `id` alas.
- `celah` ID acuan. Titik lokal `titik` pada benda yang diukur harus berada dalam kotak `min` hingga `max` dalam koordinat acuan.

Pengujian roda berhenti pada akhir waktu ukur agar mobil tetap terlihat. Mengganti tanjakan mengatur ulang posisi dan menunggu tombol rem. Dorong mobil kembali ke bidang datar dengan roda bebas. Percobaan tepi mengaktifkan lantai di bawah meja dan kamera mengikuti benda.

Hasil umum menampilkan perpindahan dalam mm dan kemiringan dalam derajat. Tanpa syarat hanya angka yang ditampilkan. Semua hasil merupakan perkiraan akhir, bukan jaminan kekuatan atau riwayat puncak gaya.

`slider` berisi hingga 10 pengatur seperti `{"nama":"Berat","benda":"HP","nilai":"gram","min":120,"max":350,"langkah":5}`. Perubahan massa memulai ulang simulasi. Untuk aksi ganti `benda` dengan `aksi` berupa indeks mulai 0 dan pilih `nilai` berupa `N`, `mm` atau `derajat`. Langkah bawaan 1. Slider miring bekerja langsung menggantikan tombol, rentangnya perlu mencakup nol.

## Model besar

Meja berukuran 1.300 × 800 mm dengan pusat di X = Y = 0. Bila kotak batas GLB melewati ±650 mm pada X atau ±400 mm pada Y, atau tingginya melebihi puncak dinding 1.340 mm, model memakai lantai. Koordinat XY tetap sesuai skrip. Gambar dan bidang kontak berada di Z = 0. Pada mode lantai, ID `meja` menjadi acuan statis tanpa tepi. Arahkan gaya ke model karena dorongan ke lantai tidak menggerakkannya. Resolusi bawaan tumbukan di lantai 64 sel sepanjang sisi terpanjang.

Tanpa panduan yang valid, model kecil tetap mendapat dorongan 2 N selama 0,1 detik, jatuh 100 mm dan batas kemiringan 35°. Di lantai, gunakan massa simulasi m (kg), berat W = m × 9,81 (N), ukuran X, Y, H (mm) serta L = maksimum X dan Y.

- **Dorong** memberi 0,65 W selama 0,2 detik ke arah +X di pusat massa. Dengan koefisien gesek bawaan 0,5, kelebihan gaya sekitar 0,15 W cukup untuk menggeser benda. Batas geser 2% L.
- **Jatuhkan** mengangkat benda setinggi nilai terkecil dari 100 mm, 5% H dan 1.000.000 / W mm. Rumus terakhir membatasi energi potensial tambahan pada 1.000 joule agar benda berat hanya diangkat sedikit. Batas geser 1% L.
- Batas kemiringan kedua aksi adalah nilai terkecil dari 35° dan arctan(0,1 × min(X,Y) / H) dalam derajat. Ini membatasi pergeseran lateral puncak karena kemiringan hingga kira-kira 10% sisi alas yang lebih pendek. Nilai diperiksa satu detik setelah interval aksi. Seretan interaktif di lantai dibatasi setara percepatan 15 m/s².
- Angka ini parameter percobaan bawaan. Aksi eksplisit dari `coba.json` tetap dipakai. Massa berbasis mesh bisa jauh dari massa asli, terutama bila part bertumpuk atau benda berongga dimodelkan pejal. Hasil simulasi benda tegar tidak menentukan kekuatan material.

## Integrasi

Impor `bukaCoba` dari `./coba/coba.js`, berikan `{wadah,model:salin(g),versi,dir,m,post,diam,uji}` dan panggil `tutup()` ketika berpindah mode. Wadah harus punya tinggi. Modul memakai importmap dan variabel panel, memuat CSS sendiri dan mengambil alih geometri salinan. `dir` berakhir dengan garis miring. `uji.coba()` menyediakan mesin, ruang dan konfigurasi, termasuk `config.bodies[i].data` dengan volume dan luas mesh (`volume`, `luas`) serta kotak gabungan (`vol`, `area`). Grid 8–128 sel pada sisi terpanjang. Cek fitur lebih tipis dari satu sel. Bahan dan massa model dihitung dari mesh asli.

Buka [demo](contoh.html) melalui server HTTP yang melayani folder 3d, atau [stick](contoh.html?stik). Demo memakai penerima lokal palsu untuk /ubah. Modul panel mengirim PNG, catatan dan keadaan ringkas ke fungsi post milik panel. Proyek tanpa data atau dengan data rusak mendapat dorong dan jatuhkan.
