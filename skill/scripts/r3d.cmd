@echo off
rem r3d untuk PowerShell dan cmd. Di Git Bash pakai r3d. Daftar paketnya harus sama dengan r3d.
setlocal
set PYTHONUTF8=1
rem python di PATH dan venv yang sedang aktif sering milik aplikasi lain, jadi uv memakai Python-nya sendiri
set UV_PYTHON_PREFERENCE=only-managed
set VIRTUAL_ENV=
uv run -q --no-project --with numpy --with scipy --with trimesh --with pillow --with opencv-python-headless python "%~dp0proyek.py" %*
