# Karakter fiksi dan desain baru: lembar dari agy

Dibaca hanya kalau tahap 0 di `SKILL.md` menunjuk ke sini. Benda nyata tidak pernah memakai gambar AI sebagai acuan ukuran:
bentuknya karangan, tapi tetap bisa lolos pengukuran.

## Perlu agy atau tidak
| Keadaan | Tindakan |
|---|---|
| Sudah ada lembar tiga tampak dari user | Langsung `r3d lembar`, tanpa agy |
| Bentuknya sederhana dan bisa ditulis dengan ukuran (kotak, bracket, casing) | Langsung Sculta, tanpa agy |
| Karakter atau bentuk organik, dan belum ada tampak samping atau belakang | Buat lembar dengan agy |

Karakter milik pihak lain yang masih dilindungi hak cipta tidak ditiru, termasuk versi yang cuma diubah sedikit atau "buat uji saja".
Ambil sifat umumnya, lalu buat karakter baru dengan nama, siluet, dan warna sendiri. Bilang ini ke user di awal.
Karakter domain publik boleh, dengan acuan ilustrasi aslinya. Adaptasi film yang lebih baru biasanya masih dilindungi.

## Urutan
1. **Ukuran.** Tetapkan tinggi, lalu cek part dalam (baterai, papan, motor) muat. Part dalam dimodelkan dari datasheet, bukan dari gambar AI.
2. **Acuan karakter**, paling banyak 3 gambar: ilustrasi asli atau konsep yang sudah disetujui user.
3. **Prompt lembar** dari contoh di bawah, simpan sebagai `ref/prompt-lembar.txt`.
4. **Generate satu kali**, lihat hasilnya, lalu `r3d lembar <gambar>`. Kalau ditolak, perbaiki bagian prompt yang disebut lalu ulangi. Penolakan menyebut ketinggian dan sisi yang beda; salin ke prompt.
   Kalau tinggal satu bagian yang salah, jadikan lembar itu acuan dan minta satu perubahan saja (contoh di bawah).
   Kalau proporsi atau posenya yang salah, tulis prompt baru tanpa melampirkan lembar itu. Lembar yang salah sebagai acuan membuat proporsinya ikut terkunci.
   Berhenti setelah 3 gambar. Sesudah itu ada dua pilihan:
   - **Koreksi lokal**, kalau yang ditolak hanya satu atau dua bagian dan selisihnya paling besar 3% tinggi. Yang boleh: meregangkan, menggeser, atau menutup bagian itu di satu tampak supaya cocok dengan tampak lain.
     Tulis sebagai skrip di `ref/`, simpan gambar aslinya, lalu `r3d lembar` lagi sampai lolos. Batas alat tidak boleh dilonggarkan. **Wajib dilaporkan:** tampak mana, ketinggian berapa, dan berapa persen yang diubah.
   - **Berhenti dan tanya user**, kalau selisihnya lebih besar, ada di banyak bagian, atau tampaknya menggambarkan pose yang berbeda.
5. Lanjut ke tahap 3 (bentuk). Tahap 2 (kamera) dilewati karena sudah ditulis oleh `r3d lembar`.

## Isi prompt, dan alasannya
| Syarat | Kenapa |
|---|---|
| Satu gambar berisi depan, samping menghadap kiri, belakang | Tiga gambar terpisah cenderung jadi tiga benda yang berbeda |
| Tampak lurus, tanpa perspektif | Lebar di gambar sama dengan lebar di model |
| Tinggi mata, bahu, sambungan, dan tapak sejajar | Titik yang sama bisa dibaca di semua tampak |
| Latar putih polos, tanpa lantai dan bayangan | Garis luar dipisah otomatis. Bayangan terbaca sebagai benda |
| Cahaya rata, permukaan doff | Pantulan dan bayangan menyamarkan sambungan |
| Lengan dan kaki terpisah dari badan | Siluet yang menempel tidak bisa diukur per bagian |
| Panel tertutup, lampu mati, tanpa elektronik | Yang dijiplak hanya kulit luar |
| Jarak lebar antar tampak dan ke tepi | Pemotongan otomatis butuh celah |

Warna latar harus jauh dari warna benda. Untuk benda putih atau krem, minta latar abu-abu tua polos.
Jangan minta latar transparan: hasilnya sering berupa kotak-kotak palsu.

```
REFERENCES: image 1 = <isi> (authoritative for the character; ignore background and other subjects).
OUTPUT: one turnaround model sheet for 3D modelling, landscape 16:9. Exactly three full-body views of the SAME object in one row, equal scale, on one common ground line: left = exact FRONT, middle = exact LEFT SIDE profile facing left, right = exact BACK.
PROJECTION: orthographic, no perspective, camera at mid height, no tilt.
ALIGNMENT: <top, eyes, shoulders, seams, knees, soles> are at identical heights in all three views.
OBJECT: <bagian, jumlah, bentuk, proporsi>. Limbs straight with a clear gap from the body. All panels closed, lights off.
SURFACE: <warna>, matte, flat even lighting, crisp edges, no shadows, no reflections.
BACKGROUND: plain pure <white | dark grey>. Wide empty space between views; nothing touches another view or the image border.
DO NOT: text, labels, guide lines, extra views, open panels, electronics, props, people, animals.
```

### Pose duduk
Kaki yang menjulur ke depan sering keluar dari garis perut di tampak depan dan hilang di tampak belakang, jadi siluetnya ditolak. Ganti baris `ALIGNMENT` dan `OBJECT`:

```
ALIGNMENT: <top, eyes, shoulders, bottom of body, heels> are at identical heights in all three views. CRITICAL: the BACK outline is the exact mirrored copy of the FRONT outline: same height, same width, same contour.
OBJECT: <ciri>. Pose: sitting upright, no seat, no vehicle. Flat bottom of the body rests on the ground line. Two legs point straight forward, parallel, close together in front of the belly. In the front view both feet are drawn completely INSIDE the belly outline, with belly visible around and below them, so the back view shows no feet. Heels and bottom of the body are on the same ground line. Both arms bulge equally in the front and back views.
```

Untuk memperbaiki satu bagian pada lembar yang proporsinya sudah benar, lampirkan lembar terakhir sebagai image 1 dan pakai prompt ini saja:

```
REFERENCES: image 1 = the current turnaround sheet (authoritative for everything). Keep the whole sheet identical and make only the change below.
CHANGE: in the <LEFT (front)> view only, <bagian> between <a>% and <b>% of the height is <too wide | too low>. <Perubahan yang diminta>.
RESULT: the front outline equals the mirrored back outline. All three views have the same total height and stand on the same horizontal line.
```

## Memanggil agy
Jalankan di folder proyek, dengan `timeout` alat 120 detik:

```bash
agy --mode accept-edits --effort low --print-timeout 105s -p "Tell the image-generator subagent to call generate_image exactly ONCE, no retry or second version, AspectRatio 16:9, with ImagePaths in this order: <jalur absolut>, and to pass this prompt verbatim. Reply with only the absolute path of the saved image, or the exact error. Do not copy or convert it.

$(cat ref/prompt-lembar.txt)"
```

- Hasilnya tersimpan di `~/.gemini/antigravity-cli/brain/...`. Salin ke `ref/lembar-desain.jpg`.
- `503 No capacity`: server penuh, coba sekali lagi setelah 15 detik.
- `429` dengan reset berjam-jam: kuota habis. Berhenti, beri tahu user jam resetnya, jangan ganti akun sendiri.
- Kirim satu permintaan per waktu. Kuota bisa dipakai bersama orang lain.

## Batasnya
- Lulus `ukur` berarti "sesuai lembar desain". Jangan ditulis "mirip benda asli" di laporan, dan tidak ada foto ujian.
- Alat hanya memeriksa siluet, tinggi, dan garis tanah. Letak mata, kancing, dan sambungan dicocokkan sendiri di ketiga tampak.
- Tampak atas dan bawah tidak ada. Bentuknya asumsi, sebutkan ke user.
- Titik nol model: X tengah lebar, Y tengah kedalaman, Z = 0 di tanah.
