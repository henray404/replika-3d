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
4. **Generate satu kali**, lihat hasilnya, lalu `r3d lembar <gambar>`. Kalau ditolak, perbaiki bagian prompt yang disebut lalu ulangi. Berhenti setelah 3 gambar.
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
