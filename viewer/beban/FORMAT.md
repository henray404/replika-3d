# beban.json

Taruh di folder proyek, sejajar dengan `live.json`. Satuan mm, N, gram, MPa. X ke kanan, Y ke belakang, Z ke atas, sama dengan skrip sculta. Contoh lengkap: `contoh-dudukan-hp.json`.
Panel hanya membaca file ini. Perubahan di panel tidak ditulis balik. Satu isian yang salah membuat seluruh file ditolak dengan pesan.

```json
{"skenario": [
  {"nama": "Ditekan jempol", "part": "^sandaran$", "bahan": "PLA",
   "tumpuan": [{"nama": "Baut", "jenis": "jepit", "titik": [22, 5.8, 24], "lebar": 9.6}],
   "gaya": [{"nama": "Jempol", "titik": [0, 34.9, 104], "arah": "tekan", "N": 20, "lebar": 15}],
   "batasLendutan": 5, "faktorAman": 2},
  {"nama": "Guling", "jenis": "guling", "benda": [{"nama": "HP", "gram": 230, "pusat": [0, 23, 85]}]}
]}
```

## Uji beban
| Isian | Arti | Bawaan |
|---|---|---|
| `nama`, `catatan` | teks bebas | |
| `part` | pola nama (regex, maks. 80 huruf), dipakai part pertama yang cocok | wajib |
| `bahan` | `PLA` `PETG` `ABS` `karet` `aluminium` `baja` `kayu` `kayu_lintang` | `PLA` |
| `lapisan` | arah tegak lurus lapisan cetak: `rebah` (sisi terlebar di bed), `x`, `y`, `z`, atau `[x,y,z]` | `rebah` |
| `isian` | 100, 60, 40, 20 | 100 |
| `beratSendiri` | hitung berat part | `false` |
| `batasLendutan` | mm | 2 |
| `faktorAman` | paling kecil yang diterima | 2 |
| `tumpuan` | maks. 20 | `[]` |
| `gaya` | maks. 40 | `[]` |

Tumpuan dan gaya memakai `titik` di permukaan, lalu salah satu dari:
- `lebar`: lingkaran bergaris tengah sekian mm (bawaan 10). Untuk lubang baut, titiknya boleh di tengah lubang.
- `muka: true`: seluruh muka yang menyambung.
- `kotak: [[x,y,z],[x,y,z]]`: bagian muka searah `titik` yang ada di dalam kotak.

`jenis` tumpuan: `jepit` tidak bisa bergerak, `tumpu` hanya menekan (boleh bergeser dan terangkat, tanpa gesekan).
`arah` gaya: `tekan`, `tarik` (tegak lurus permukaan), `bawah`, `atas`, `kiri`, `kanan`, `depan`, `belakang`, atau `[x,y,z]`. Besarnya `N` atau `kg`.

## Cek guling
| Isian | Arti | Bawaan |
|---|---|---|
| `jenis` | `"guling"` | |
| `part` | `[{"pola": "^baut_", "bahan": "baja"}]`, sisanya PLA | `[]` |
| `isian` | isian semua part cetak | 100 |
| `benda` | benda tambahan: `nama`, `gram`, `pusat` | `[]` |
| `tinggiDorong` | tinggi Z dorongan | puncak model |
| `dorongMinimal`, `sudutMinimal` | batas lulus dalam N dan derajat | tanpa batas |

Kalau file ini tidak punya cek guling, panel menambahkannya sendiri.
