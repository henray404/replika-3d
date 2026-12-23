# Angka bahan

Dipakai di `bahan.js`. Kalau rentangnya lebar, yang dipakai sisi amannya: kekuatan rendah dan modulus rendah (lendutan jadi terbaca lebih besar).
"Dibaca" berarti lembar datanya saya buka sendiri pada 23 Des 2026.

| Bahan | Modulus E (MPa) | Poisson | Batas (MPa) | Antarlapis (MPa) | Massa jenis (g/cm³) | Sumber |
|---|---|---|---|---|---|---|
| PLA | 2200 (2200–2400) | 0,36 | 48 (luluh 50,8 ± 2,4 sampai 59,3) | 14 (17 ± 3; lembar 2018 menulis 37,6 ± 4 untuk spesimen tegak) | 1,24 | [1] [2], dibaca |
| PETG | 1400 (1400–1600) | 0,36 | 45 (luluh 47 ± 2 sampai 50) | 14 (18 ± 4; spesimen tegak 30 ± 5) | 1,27 | [3] [4], dibaca |
| ABS | 1600 (1608–1958) | 0,36 | 33 (33,9 patah sampai 39 luluh; 36,3 kuat tarik) | 21 (21,3 tegak) | 1,04 (sampai 1,10) | [5] [6], dibaca |
| Karet, TPU 95A | 56 (56–67) | 0,45 | 3,8 (tegangan lentur pada regangan 9,8%; patah tarik 6,4 di arah tegak) | 3,8 | 1,22 | [7], dibaca; massa jenis dari ringkasan pencarian lembar Ultimaker lama |
| Aluminium 6063-T5 | 69000 | 0,33 (dari E 69 dan G 26 GPa) | 110 (Rp0,2 minimum 110–130 menurut tebal) | – | 2,70 | [8], dibaca |
| Baja S235 | 210000 | 0,30 | 235 (tebal sampai 40 mm) | – | 7,85 | [9], E, Poisson, dan massa jenis dibaca; 235 dari ringkasan pencarian EN 1993-1-1 tabel 3.1 |
| Kayu pinus, searah serat | 6800 (6800–8500) | 0,33 | 34 (34–59, spesimen bersih tanpa mata kayu) | – | 0,39 | [10], eastern white pine, dibaca |
| Kayu pinus, melintang serat | 460 (0,068 × E) | 0,33 | 1,7 (1,7–2,1) | – | 0,39 | [10], rasio dari lodgepole pine |

Catatan:
- Poisson plastik: 0,36 ± 0,03 sampai 0,37 terukur pada ABS cetak [11]. Untuk PLA dan PETG saya tidak menemukan angka terukur, jadi dipakai angka yang sama. Pengaruhnya kecil: 0,30 sampai 0,40 mengubah lendutan sandaran dudukan-hp 4% dan tegangannya 1%.
- Poisson TPU juga tidak ada di lembar datanya. 0,45 adalah anggapan untuk bahan yang hampir tidak berubah volume.
- Karet tidak linear. Panel memberi tahu bahwa hasilnya kasar.
- Kayu sebenarnya berbeda di tiap arah. Panel memakai satu arah saja, jadi pilihannya dibuat dua.
- Massa jenis kayu: berat jenis 0,35 (volume pada kadar air 12%) × 1,12 = 0,39.

## Arah lapisan
Batas biasa diterapkan ke tegangan von Mises. Selain itu, tarikan tegak lurus lapisan dibandingkan dengan batas antarlapis. Faktor aman yang ditampilkan adalah yang terkecil dari keduanya.

## Isian
Pengali untuk modulus dan kekuatan seluruh part:

| Isian | E | Kekuatan | Asal |
|---|---|---|---|
| 100% | 1 | 1 | |
| 60% | 0,74 | 0,67 | PLA sarang lebah: 2025,72 / 2727,08 dan 32,94 / 49,11 MPa [12], dibaca |
| 40% | 0,67 | 0,62 | 1832,71 / 2727,08 dan 30,75 / 49,11 MPa [12], dibaca |
| 20% | 0,60 | 0,58 | **Perkiraan.** E diteruskan lurus dari 60 dan 40%. Kekuatan: 0,62 × 37,7 / 40,0, rasio 20% ke 40% dari [13] |

Pengaruh isian bergantung pada tebal part. Pada spesimen tipis dengan dinding tebal, isian 20 sampai 100% hampir sama kuat [13]. Kekakuan lentur turun kira-kira lurus dengan isian di atas 10% [14].
Massa cetakan dihitung sebagai kulit padat 1,2 mm ditambah isian di dalamnya.

## Sumber
1. Prusament PLA v1.0, 2018: https://cdn.shopify.com/s/files/1/1745/6181/files/PRUSA_PLA_TechSheet_ENG.pdf
2. Prusament PLA v1.1, 2022: https://www.matterhackers.com/r/xFvGl8
3. Prusament PETG: https://cdn.shopify.com/s/files/1/1745/6181/files/PETG_TechSheet_ENG.pdf
4. Prusament PETG v1.1: https://www.3dprintergear.com.au/assets/files/technical-data-sheet%20(1).pdf
5. BASF Ultrafuse ABS v5.2: https://www.farnell.com/datasheets/2913587.pdf
6. Ultimaker ABS: https://www.farnell.com/datasheets/2310520.pdf
7. UltiMaker TPU 95A v2.01: https://um-support-files.ultimaker.com/materials/2.85mm/tds/TPU-95A/TDS-TPU95A-V2.01-250915.pdf
8. Hydro EN AW-6063 rev. 4, 2023: https://hydro.com/globalassets/08-about-hydro/hydro-worldwide/austria/nenzing/alloy-data-sheets/hydro-en-aw-6063.pdf
9. Sifat baja EN 1993-1-1: https://cdn.eurocodeapplied.com/design/en1993/steel-design-properties
10. USDA Wood Handbook FPL-GTR-190 bab 5, tabel 5-1 dan 5-3a: https://charlespetersonflooring.com/wp-content/uploads/2014/04/chapter_05.pdf
11. ABS dan PC cetak, uji DIC: https://web.mae.ufl.edu/rapidpro/pages/3D%20Printing%20Paper%20Final%20Manuscript.pdf
12. Isian 40/60/100% PLA, Polymers 17, 1797: https://mdpi-res.com/d_attachment/polymers/polymers-17-01797/article_deploy/polymers-17-01797.pdf
13. Isian 10–100% PLA, Polymers 18, 3113: https://mdpi-res.com/d_attachment/polymers/polymers-18-03113/article_deploy/polymers-18-03113.pdf
14. Kekakuan lentur PLA menurut isian: https://par.nsf.gov/servlets/purl/10087301
