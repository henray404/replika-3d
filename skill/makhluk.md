# Makhluk dan permukaan organik realistis

Untuk naga, reptil, monster, hewan, dan benda organik lain yang harus tampak seperti foto. Wajib kalau user bilang "realistis", "seperti asli", atau "seperti foto".

Asal pelajarannya: naga pertama memakai sisik tempelan dan terlihat seperti mainan (28 menit). Mengulangnya dengan cara di bawah butuh 104 menit lagi.
Sasaran sekarang: realistis dalam satu kali kerja, sekitar 60 menit. Ini sasaran, belum terbukti. Catat waktu sebenarnya di laporan.

Contoh memakai alatnya: `contoh/kepala-kadal/kepala.py`. Ambil cara memanggilnya saja. Bentuk hewanmu dibuat dari nol, dari foto dan lembar desainnya sendiri.

## Urutan kerja
Jangan pindah langkah sebelum lulus. Angka dalam kurung adalah sasaran menit.

**1. Foto bahan dan lampu (8).** Sebelum menulis kode, kumpulkan foto dekat bahan aslinya: kulit, mata, gigi, cakar, selaput, dan elemennya (es, lava, batu).
Cari di Wikimedia Commons dengan kueri 2 sampai 3 kata dan jeda 15 detik; kueri panjang memberi hasil kosong lalu kena batas. Catat URL, pembuat, dan lisensinya.
Unduh satu HDRI lingkungan (polyhaven.com, CC0, 2k cukup) yang punya langit dan tanah. Lampu dan HDRI ini dipakai sampai akhir: menilai kulit di bawah lampu sementara menyesatkan.
**Lulus:** ada minimal satu foto dekat untuk tiap bahan, dan untuk tiap foto sudah ditulis tiga hal yang terlihat di sana (warna yang berubah, noda, pantulan).

**2. Lima kamera (3).** Tetapkan `foto.kamera()` untuk muka, mata, satu bagian khas (sayap atau tangan), bahu dan dada, dan seluruh badan. Beri `acuan` ke foto bahannya.
Kalau hewannya besar, isi `skala_asli`. Tanpa itu latarnya terlalu kabur dan hewannya terbaca sebagai miniatur.
**Lulus:** kelimanya sudah dirender dengan bentuk polos, dan bingkainya benar.

**3. Bentuk dasar dan p95 (12).** Tulis bentuk sebagai satu SDF `f(P)` yang menyambung. Kalau ada lembar desain, jalankan `ukur` pada jala polos ini.
**Lulus:** p95 dalam batas sebelum ada sisik. Sesudah bersisik, kesalahan bentuk mahal diperbaiki.

**4. Kepala sampai lulus (15).** Kerjakan kulit, mata, mulut, dan gigi hanya di kepala. Satu putaran harus di bawah 2 menit: `kasar` dulu, lalu `potret muka 40 24`.
Bandingkan `render/sanding.jpg` dengan foto, tulis semua yang membongkar CG dari tabel di bawah, perbaiki sekaligus.
**Lulus:** render muka dan mata tidak punya satu pun tanda di tabel. Jangan membuat badan sebelum ini.

**5. Badan, sayap, alas (12).** Pakai palet, ukuran sisik, dan lampu yang sudah lulus di kepala. Simpan jala kasar dengan `kulit.simpanan`.
**Lulus:** lima foto dirender kecil (`potret 40 24`) dan tabel di bawah sudah diperiksa untuk tiap foto.

**6. Render akhir dan panel (10).** `potret 100 96`, lalu bangun ulang kulitnya dengan jala rapat merata (`rapatkan(v0, t0, lambda P: np.full(len(P), .25))`) dan `panggang` ke `model.glb`. Jala untuk foto jarang di sisi yang membelakangi kamera, jadi teksturnya buram di sana. Jalankan `ukur` lagi pada model panel, dan lihat dari atas juga: daerah tanpa sumber tekstur menjadi hitam.
**Lulus:** paling banyak 300 ribu segitiga dan 20 MB, p95 tetap dalam batas.

## Yang membongkar CG
Kolom kanan menyebut apa yang sudah dikerjakan alat dan apa yang masih harus kamu jaga.

| Tanda | Cara mencegah |
|---|---|
| Gigi terlalu panjang, bersih, dan seragam | `organ.deret_gigi` membatasi 7% panjang kepala, mencampur ukuran, dan memberi noda, aus, dan sumbing. Jangan menaikkan `batas` tanpa foto |
| Cakar licin | `organ.cakar`: lapisan memanjang, goresan silang, ujung aus, tanah di pangkal. Jangan pakai `tanduk` untuk cakar |
| Es seperti susu | `organ.pecahan` bersama `organ.isi_es`; retakan memakai bahan `retak`. Turunkan `beku`, jangan menambah hamburan. Es butuh latar terang dan gelap di belakangnya supaya terbaca bening |
| Pantulan mata satu titik rapi | Bahan `kornea` memantulkan HDRI. Jangan menambah lampu khusus mata. Pakai HDRI yang punya cakrawala |
| Salju terlalu halus | `organ.tanah(jenis="salju")`, bahan `salju`, dan `butir`-nya masuk ke `tabur` |
| Sisik terlalu besar, hewannya terkesan kecil | `kulit.periksa_sisik(S, panjang_kepala)`: median paling banyak 4,5% panjang kepala. Kecilkan lagi di sendi, kelopak, dan leher |
| Warna selaput rata | `organ.selaput`: gelap di dekat tulang, bercak, parut, dan urat. Beri lampu dari belakang supaya warna tembusnya terlihat |
| Cahaya di sela sisik seperti garis | `kulit.elemen("api")` membuat celah dengan lebar dan suhu yang berubah. `kuat` di atas 0,7 kembali terlihat seperti jaring |
| Latar polos, terbaca sebagai patung | `foto.adegan` memakai HDRI sebagai latar, dengan `organ.tanah` sampai jauh. Latar dua warna hanya kalau user minta foto studio |
| Satu warna per sisik | `kulit.cat` memberi bercak yang tidak mengikuti batas sisik. Isi `hangat` dan `bercak` di palet walaupun hewannya biru; tanpa bercak, kulitnya terbaca seperti tanah liat |
| Kulit kering seperti batu | Lampu `kunci` menyamping, HDRI lebih lemah, dan `lapis` 0,3 |

Cara yang gagal ada di `cara.md` bagian "Makhluk".

## Alat
Skrip proyek mengimpor alatnya, lalu dijalankan lewat `r3d`. Jangan menamai skripmu `makhluk.py`.

```bash
$R makhluk naga.py [argumen]          # paket Python disiapkan sendiri; nama yang salah ketik ditolak sebelum mulai
$R potret muka,mata 40 24             # nama foto, persen ukuran, sampel; tanpa nama = semua
```

```python
from makhluk import kulit as K, organ as O, foto as F, panggang as G
FOTO = dict(muka=F.kamera(dari, ke, lensa=90, f=11, skala_asli=20, acuan="acuan/iguana.jpg"))
v0, t0 = K.simpanan("kepala", kunci, lambda: K.jala_kasar(f, lo, hi, .5)); n0 = K.normal(v0, t0)
v, t = K.rapatkan(v0, t0, F.rapat(FOTO.values(), 1.4, permukaan=(v0, n0)))   # rapat hanya di depan kamera
v = K.proyeksikan(f, v, .4, 2); N = K.normal(v, t)
P, S = K.sebar(v0, t0, ukur); P = K.tertibkan(P, S, v0, n0); K.periksa_sisik(S, panjang_kepala)
H, A = K.tumbuhkan(v, N, K.Sisik(P, S, arah_tumbuh(P)), ukur)
warna, kasar = K.cat(v, N, A, palet, perut)
warna, kasar, lebih = K.elemen("api", v, N, A, warna, kasar, kuat=.5, daerah=daerah)   # "es", "api", atau None
K.simpan("bagian/kulit.npz", v + N * H[:, None], t, warna=warna, kasar=kasar, alur=A["alur"], **lebih)
F.adegan("render/adegan.json", [F.part("Kulit", "bagian/kulit.npz", "kulit")], FOTO, "hdri/langit.hdr")
```

| Berkas | Isi |
|---|---|
| `kulit.py` | jala dari SDF, titik sisik, perpindahan, warna berlapis, elemen |
| `organ.py` | gigi, cakar, tanduk, mata, garis air mata, selaput, pecahan es atau batu lava, tanah |
| `foto.py` | kamera dan lampu, kerapatan jala menurut kamera, `adegan.json` |
| `adegan.py` | bahan Blender; daftar bahan, atribut, dan `par` ada di awal berkas |
| `panggang.py` | jala ringan, atlas UV, normal, warna, bayangan sela, pijar, GLB |

- `skala` di `cat` dan `elemen` = panjang kepala / 60 mm. Di bahan `kulit`, isi `par` `skala` dengan angka yang sama.
- Daerah khusus (mulut, kelopak, bibir) diatur lewat `kuat` di `tumbuhkan`: kecilkan sisiknya, lalu gelapkan dan basahi.
- Mata: bola, kornea, dan `garis_air` di tepi kelopak. Tanpa garis air, matanya terlihat seperti kelereng.
- Memori: 2 juta titik di depan kamera sudah cukup. Render semua bagian dengan jala rapat memenuhi 16 GB.
- `panggang.tebalkan` wajib untuk model panel. Tanpa itu siluetnya lebih kurus daripada model penuh.
- Batu yang sangat bergelombang jangan lewat `bungkus` (bisa lebih dari 5 menit). Pakai uv dari kisinya sendiri.
