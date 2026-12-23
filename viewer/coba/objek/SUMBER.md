# Angka untuk percobaan

## Yang bisa diperiksa

| Acuan | Angka yang dipakai |
|---|---|
| [Apple, MacBook Air 13 inci M5, Size and Weight](https://support.apple.com/en-ie/126320) | 1,23 kg untuk laptop utuh |
| [Sony, Wireless Controller DUALSHOCK 4 CUH-ZCT2](https://www.playstation.com/en-gb/ps4/tech-specs/) | Sekitar 210 g |
| [BYD SEAL, halaman 2, kolom AWD](https://www.byd.com/material/byd-site/america-public/flyer/seal-flyer-en-20230626.pdf#page=2) | Massa kosong 2.185 kg. Varian dipilih karena model memakai emblem 3.8S |
| [College Physics, tabel 1, gesekan karet dan beton](https://pressbooks.bccampus.ca/douglasphys1107/chapter/4-6-friction/) | Statis 1,0 dan kinetis 0,7 saat kering. Statis 0,7 dan kinetis 0,5 saat basah. Simulasi menyederhanakan keduanya menjadi satu koefisien 0,7 untuk ban. |
| [Alps Alpine, RKJXK/RKJXV, hlm. 1–2](https://www.mouser.com/catalog/specsheets/Alps%20Alpine_02-12-2026_0900766b8152c284.pdf) | Pembanding untuk analog, hingga 23° per arah pada RKJXV. Identitas komponen pada stik ini belum diverifikasi. |

## Asumsi yang dipakai

Tidak ditemukan angka pabrikan yang bisa diverifikasi untuk titik berat ketiga produk, torsi engsel MacBook, gesekan alas laptop dan stik pada kayu, pembagian massa komponen, atau torsi rem mobil. Semua gaya uji, durasi, ambang penilaian, serta parameter di bawah adalah pilihan simulasi. Hasilnya tidak menjamin keamanan barang atau kendaraan.

- **MacBook.** Asumsi alas 910 g, layar 320 g, gesek alas 0,55. Pusat massa dihitung dari mesh tiap kelompok. Pada v5 hasilnya mendekati (−0,05, −2,38, 3,59) dan (0, 161,65, 92,72) mm di sumbu GLB setelah konversi ke Z atas. Poros (0, 105,1, 4,5) mm mengikuti skrip model. Lengan layar sekitar 105 mm memberi momen gravitasi maksimum 0,32 × 9,81 × 0,105 ≈ 0,33 N·m. Dipilih gesekan total 0,38 N·m supaya layar dapat bertahan, redaman 0,004 N·m·s/rad dan batas penggerak 0,85 N·m supaya bisa mengatasi gravitasi dan gesekan. Rentang 0–135° sama dengan pengatur sudut di panel. Senggolan 3 N selama 0,08 s pada pusat massa layar, dorongan 10 N selama 0,12 s pada alas. Terguling jika normal atas alas mencapai horizontal (90°) sewaktu diuji. Mengangkat satu sisi saja belum dihitung sebagai terguling.
- **Stik.** Asumsi badan 206 g dan analog kiri 4 g, gesek pada meja 0,38. Pusat massa mesh v11 sekitar (0,51, 5,14, −20,46) dan (−25,4, −1,2, −3,81) mm. Analog dimiringkan pada satu sumbu dengan batas ±20°, pegas 0,03 N·m/rad, redaman 0,00025 N·m·s/rad. Menahan 18° perlu 9,42 mN·m. Dorongan 1,5 N selama 0,12 s. Percobaan tepi melepas stik dari keadaan diam tepat di luar bibir meja, tanpa kecepatan mendatar. Lantai di −740 mm mengikuti gambar ruang. Hanya kecepatan vertikal menjelang kontak pertama yang diukur.
- **BYD.** Asumsi empat roda masing-masing 25 kg dan sasis 2.085 kg. Pusat massa sasis dari mesh (0, 59,4, 621,56) mm. Pusat roda, lebar 240 mm dan jari-jari gulir 341 mm mengikuti ukuran ban pada GLB v4. Inersia roda memakai silinder pejal karena mesh ban dekoratif terbuka. Kontak satu titik tiap roda, tanpa suspensi, hambatan gulir atau hambatan udara. Rem ideal empat roda dibatasi 5.000 N·m per roda agar selip ban yang menentukan ambang pada tanjakan. Gaya 1.200 N selama 0,7 s pada pusat massa sasis mewakili dorongan mekanis. Mobil dianggap tetap di tempat jika perpindahan tidak lebih dari 10 mm setelah 1,2 s. Toleransi ini memisahkan gerak nyata dari kelenturan numerik kontak.
