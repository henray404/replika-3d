---
name: replika-3d
description: Alur kerja membuat model 3D yang mirip benda nyata (mobil, motor, laptop, HP, stik PS4, mouse, botol, sepatu, robot, perabot, produk apa pun yang bisa difoto). Juga untuk karakter fiksi atau desain baru yang belum ada wujudnya, dengan lembar tiga tampak dari agy, dan makhluk atau hewan realistis (naga, reptil, monster). Pakai setiap kali user minta model 3D dari benda, merek, karakter, atau foto yang sudah ada, atau bilang hasilnya "kurang mirip", "terlalu besar", "bulky", "bentuknya beda", "seperti mainan", "kurang realistis". Use when replicating a real-world object, vehicle, or product in 3D or when a replica does not look like the original. Berisi pilihan cara per jenis benda, urutan kerja dengan syarat lulus, dan alat siap pakai (unduh foto, kalibrasi kamera, ukur ke foto, render). Untuk part baru yang tidak meniru apa-apa, cukup skill sculta.
---

# Replika 3D benda nyata

Jangan pindah tahap sebelum lulus. Semua alat lewat satu perintah dari folder proyek:

```bash
R=~/.agents/skills/replika-3d/scripts/r3d
$R baru ~/Documents/3d/<proyek> "Judul" [hemat|cepat]   # sekali, di awal; lalu cd ke foldernya
$R unduh | kisi | jiplak | kamera | lembar | pas | ukur | cek | lihat | warna | akhir | coba | tahap <nama> | makhluk | potret
```

Di PowerShell pakai `r3d.cmd` di folder yang sama. Isi datanya lewat `proyek.json` (format dan arti perintah: `alat.md`). Jangan menyalin atau menulis ulang skripnya.

## Tahap 0: bedah permintaan
Tentukan jenisnya sebelum mencari referensi, dan sebutkan ke user dalam satu kalimat. Kalau ragu bendanya nyata atau tidak, cari dulu di web.

| Jenis | Tanda | Acuan bentuk |
|---|---|---|
| **Nyata** | Ada merek, tipe, atau foto benda aslinya | Foto asli dan ukuran resmi. Jangan pakai agy |
| **Fiksi atau desain baru** | Karakter, atau ide yang belum pernah dibuat | Baca `fiksi.md`: lembar tiga tampak, agy hanya kalau perlu |
| **Campuran** | Karakter fiksi berisi komponen nyata | Kulit luar lewat `fiksi.md`, tiap komponen dari datasheet |

Tanyakan juga ke dirimu: apakah ini **makhluk atau permukaan organik yang harus realistis**? Kalau ya, atau user bilang "realistis", wajib baca `makhluk.md` dan ikuti urutannya sejak putaran pertama. Jalur ini ditambahkan di atas jenis yang terpilih: bentuk naga tetap dari `fiksi.md`, permukaannya dari `makhluk.md`.

## Pilih mode
| Mode | Kapan | Cara kerja |
|---|---|---|
| **Hemat** (bawaan) | User tidak menyebut mode, atau minta "hemat" | Kerjakan sendiri berurutan. Jangan panggil subagent, kecuali draf Astra di bawah |
| **Cepat** | User minta "cepat" atau "pakai subagent" | Baca `subagent.md`, lalu bagi kerja ke paling banyak 3 subagent |

Tulis pilihannya saat `r3d baru` (tersimpan di `mode` pada `proyek.json`) dan sebutkan ke user di awal. Kalau alat subagent tidak tersedia, bilang ke user, lalu pakai hemat.
Syarat lulus di kedua mode sama.

## Draf atau hasil akhir
Pembagiannya: draf cepat oleh `gpt-6.3-astra` (effort medium, lewat Codex), hasil akhir oleh Claude. Dasarnya hanya satu percobaan naga per model: Astra 36 menit dan 28 ribu token keluaran, Claude Opus 5.6 68 menit dan 105 ribu token, dengan muka dan pangkal sayap Astra lebih lemah. Itu belum membuktikan hal yang sama untuk benda lain.
- **Pakai draf** kalau user minta draf atau desainnya belum pasti. Kalau desainnya sudah jelas, langsung hasil akhir, supaya tidak membayar dua kali.
- **Isi draf:** lembar desain, bentuk polos, kepala, satu render badan, dan satu render muka. Tanpa lima foto penuh, panggang tekstur, atau `coba.json`. Tunjukkan ke user, minta pilihannya, lalu berhenti.
- **Yang dilanjutkan Claude:** lembar, foto acuan, kamera, dan bentuk yang cocok. Muka, pangkal sayap, dan bahan diperiksa ulang dari awal, walaupun drafnya menulis lulus.

```bash
# di Orca
orca orchestration worker-start --agent codex --model gpt-6.3-astra --effort medium --worktree current --spec '<permintaan>'
# di luar Orca, dari folder proyek; tanpa "< /dev/null" ia menggantung, tanpa izin tulis dan jaringan r3d ditolak
codex exec -m gpt-6.3-astra -c model_reasoning_effort=medium --skip-git-repo-check -s workspace-write -c sandbox_workspace_write.network_access=true --add-dir "$(uv cache dir)" '<permintaan>' < /dev/null
```

Di permintaannya tulis folder proyek, isi draf di atas, dan "kamu pembuat drafnya, jangan memanggil agen lain". Agen yang sudah berjalan sebagai Astra, atau yang diminta membuat draf, mengerjakannya sendiri dan tidak memanggil Astra lagi.
Kalau Codex atau model itu tidak tersedia, agen yang sedang jalan mengerjakan semuanya sendiri.

## Pilih cara
| Benda | Cara |
|---|---|
| Kotak, mekanis (laptop, HP, casing, perabot) | Sculta |
| Organik, genggam (stik, mouse, botol, sepatu) | SDF di Python, dicocokkan ke foto, lalu marching cubes |
| Panel mengilap (mobil, motor, helm) | Kerangka kasar Catmull-Clark dicocokkan ke foto, lalu dipotong jadi panel. Jangan mesh rapat bebas: pantulannya bergelombang |
| Makhluk, kulit bersisik, organik realistis | `makhluk.md`: satu permukaan SDF, sisik dari perpindahan, bahan Cycles, HDRI. Jangan menempel keping sisik |

Baca bagian yang cocok di `cara.md` sebelum menulis kode. Cara yang sudah terbukti gagal juga ada di sana.

## Tahap
Angka dalam kurung adalah target menit untuk benda kotak / genggam / mobil. Ini sasaran, belum terbukti. Kalau lewat dua kali target, ganti pendekatan.

Untuk makhluk realistis, urutan dan syarat lulusnya ada di `makhluk.md`.

**1. Referensi (3 / 3 / 5).** Isi `resmi` untuk panjang, lebar, dan tinggi sebelum membuat bentuk apa pun.
Kumpulkan minimal 3 foto asli dari sudut berbeda, tiap foto dengan URL cadangan. Urutan kepercayaan: ukuran resmi, foto, gambar teknik.
Foto harus dari model dan tahun yang sama. Kalau terpaksa memakai varian lain, tulis di `"catatan"` foto itu dan jangan pakai untuk bagian yang berbeda.
Sisihkan 1 atau 2 foto sebagai `"peran": "ujian"`, jangan dipakai menyetel bentuk. Bersama-sama keduanya harus mengenai semua bagian utama (laptop: alas dan tutup).
**Lulus:** foto sudah dilihat satu per satu, varian bendanya benar, daftar ciri bentuk per bagian sudah ditulis.

**2. Kamera (2 / 5 / 7).** Tandai titik ciri dengan `kisi`, lalu `kamera`. Jangan dipangkas, karena semua ukuran sesudahnya bergantung ke sini.
**Lulus:** median tiap foto paling banyak 1% ukuran benda, dan titik yang disebut "terburuk" sudah dicek ulang di fotonya. Tidak ada `SALAH`, dan tiap `PERINGATAN` sudah diperiksa: median kecil tidak menjamin kameranya benar.

**3. Bentuk (4 / 7 / 12).** Bodi polos dulu, dengan ukuran resmi dikunci di kode bentuknya. Kirim ke panel sedini mungkin.
Jiplak garis luar per bagian (`jiplak` merapatkan titik kasar ke tepi), lalu `ukur` dan `cek`. Tanda `+` berarti kegemukan.
Jangan menyetel angka satu per satu: tulis parameternya di `bentuk.py`, lalu `pas` mencarinya dari foto acuan (format: `alat.md`). `lihat` menampilkan sisi yang tidak ada fotonya.
**Lulus:** ukuran luar dalam 2%, p95 tiap bagian di foto acuan dalam batas. Panel mengilap: `cek --zebra` mengalir tanpa patahan.

**4. Detail (4 / 10 / 12).** Jalankan `$R tahap detail`, lalu tambah sambungan, tombol, lampu, tulisan, dan bahan.
Kumpulkan semua beda yang terlihat di `banding.jpg`, perbaiki sekaligus langsung di skrip proyek, baru render lagi.
Sasaran GLB untuk panel: paling banyak 300 ribu segitiga dan 10 MB. Mesh rapat dari SDF disederhanakan dulu, lalu `ukur` lagi.
Periksa bahan dengan `warna` (beberapa detik) dan perbaiki sampai tidak ada warna yang salah.
**Lulus:** build tanpa error, tidak ada lekukan atau sambungan patah, dan `render/warna.jpg` sudah dilihat.

**5. Akhir (2 / 4 / 4).** `ukur` harus lulus semua: ukuran resmi dalam 0,5% dan foto ujian. Yang gagal diperbaiki, jangan cuma dilaporkan.
Jangan jalankan `akhir` sebelum `warna` lulus. Selama `akhir` berjalan di latar, kerjakan `coba.json` dan laporan; jangan diam menunggu.
Sesudah `akhir` selesai, jalankan `coba` dan lihat `preview.png`. Jangan render bersamaan dengan pekerjaan GPU lain.
Tutup dengan `$R tahap selesai`.

## Aturan
- Bukti kemiripan adalah p95 per bagian dalam mm. IoU dan rata-rata menutupi selisih. Batas bawaan 1,5% ukuran terpanjang; untuk benda di atas 1 meter pakai 0,5%.
- Kalau foto ujian gagal, cari penyebabnya di foto acuan. Foto ujian yang sudah dipakai menyetel harus diganti.
- Part yang tidak dihitung di ukuran resmi (spion, pelat, layar terbuka) didaftarkan di `tanpa`.
- Benda yang difoto dalam beberapa pose (tutup laptop, pintu) cukup satu proyek: tiap foto menunjuk `"model"` posenya sendiri.
- Kalau user bilang bentuknya salah, ukur dulu bagian itu. Jangan menyebut penyebab sebelum ada angkanya.
- Jangan menyaring output build dengan `tail`; error bisa tertutup dan render memakai model lama.

## Laporan
Ukuran akhir dan resmi, p95 per foto (acuan dan ujian dipisah), waktu per tahap dari `tahap selesai`, asumsi, dan yang masih beda dari aslinya.

Setelah mengubah skrip di `scripts/`, jalankan `uji.py` (perintahnya ada di awal file itu).
