#!/bin/sh -e
# Buka panel 3D di samping chat: buka.sh <proyek> ["Judul"]. Isinya di buka.py; di PowerShell: py buka.py <proyek> "Judul"
D="$(cd "$(dirname "$0")" && pwd)"
for P in python3 py python; do "$P" -c "" >/dev/null 2>&1 && exec "$P" "$D/buka.py" "$@"; done
echo "Python tidak ditemukan" >&2; exit 1
