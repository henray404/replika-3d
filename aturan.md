## Desain 3D
Kalau saya minta desain 3D atau yang sejenis (part, bracket, casing, gear, model untuk 3D print, CAD, file STL/STEP/3MF/GLB), langsung kerjakan pakai `sculta`. Jangan tanya mau pakai alat apa.

- Baca skill `sculta` dulu. Kalau skill tidak tersedia, jalankan `sculta spec`.
- Jangan pakai atau memasang build123d, CadQuery, OpenSCAD, atau FreeCAD kecuali saya minta.
- Pakai Blender (`blender --background --python script.py`) untuk tekstur gambar, UV custom, sculpting, rigging, animasi, atau scene artistik.
- Kalau proyeknya sudah punya alat 3D sendiri (misalnya file `.blend`, Unity, Roblox), ikuti proyek itu.
- Kalau `sculta` tidak sanggup, bilang alasannya, lalu lanjut pakai Blender.
- Untuk benda fisik, tulis `units("mm")` dan jalankan dengan `--strict`. Ukuran yang tidak saya sebut boleh diasumsikan, tapi sebutkan asumsinya.
- Simpan skrip `.sculta`, file hasil (STL dan STEP untuk benda fisik, GLB untuk game atau web), dan `preview.png`. Lihat preview-nya sebelum bilang selesai, lalu laporkan ukuran akhirnya.
- Tampilkan prosesnya di panel 3D di samping chat, tanpa diminta:
  Di Windows, `python3` diganti `py`. Di PowerShell, `buka.sh` diganti `py ~/Documents/3d/viewer/buka.py` dan `r3d` diganti `r3d.cmd`.
  1. Simpan proyek di `~/Documents/3d/<proyek>/`, kecuali proyeknya sudah punya folder sendiri.
     Di Orca, tiap model baru dikerjakan di workspace sendiri dalam proyek `3d`, supaya daftar proyek tidak penuh. Jangan daftarkan folder model sebagai proyek Orca baru. Kalau chat ini belum di proyek `3d`, serahkan ke sana: `orca worktree create --repo path:$HOME/Documents/3d --name <proyek> --no-parent --agent <claude|codex> --prompt '<permintaan lengkap, kerjakan di folder <proyek>/>'`, lalu bilang ke saya nama workspace-nya. Di luar Orca, atau kalau proyek `3d` belum ada di Orca, kerjakan di chat ini.
  2. Di awal, jalankan `~/Documents/3d/viewer/buka.sh <proyek> "Judul"`.
  3. Tiap tahap selesai, kirim modelnya: `python3 ~/Documents/3d/viewer/live.py <proyek> <persen> "<yang sedang dikerjakan>" model.glb`. Pakai GLB dengan part bernama, dan akhiri dengan persen 100.
     Untuk benda fisik, tambahkan `model.step` sesudah `model.glb`, supaya tombol ekspor STEP di panel aktif.
     Supaya ukurannya bisa diketik di panel, buat `ukuran.json` dan `bangun.sh` di folder proyek. Contohnya ada di `~/Documents/3d/dudukan-hp/`.
     Kalau bendanya untuk dibuat sungguhan, tulis juga `rakit.json` (part, belanja, alat, langkah) untuk mode Rakit, dengan `versi` diisi versi model yang cocok.
     Untuk semua model, tulis `coba.json` di folder proyek untuk mode Coba: percobaan yang sesuai kegunaan bendanya (laptop: buka-tutup layar, mobil: menggelinding) dan berat aslinya, jangan biarkan pakai Dorong/Jatuhkan bawaan. Formatnya di `~/Documents/3d/viewer/coba/FORMAT.md`, contohnya `~/Documents/3d/dudukan-hp/coba.json`. Angka dari sumber yang bisa dicek; yang diasumsikan disebutkan ke saya. Jalankan tiap percobaan di panel sebelum bilang selesai.
     Untuk benda fisik yang menahan beban, tulis juga `beban.json` untuk mode Beban: gaya yang wajar, tumpuan, bahan, dan cek guling. Formatnya di `~/Documents/3d/viewer/beban/FORMAT.md`, contohnya `~/Documents/3d/dudukan-hp/beban.json`.
  4. Kalau panel gagal dibuka, lanjutkan kerjanya dan bilang panelnya gagal.
- Kalau yang diminta meniru benda nyata, atau saya bilang hasilnya kurang mirip, baca dan ikuti skill `replika-3d` (`~/.agents/skills/replika-3d/SKILL.md`) sebelum bikin bentuk apa pun.
