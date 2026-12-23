@echo off
rem r3d untuk PowerShell dan cmd. Di Git Bash pakai r3d. Daftar paketnya harus sama dengan r3d.
set PYTHONUTF8=1
uv run -q --no-project --with numpy --with scipy --with trimesh --with pillow --with opencv-python-headless python "%~dp0proyek.py" %*
