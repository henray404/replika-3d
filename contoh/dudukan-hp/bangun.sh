#!/bin/sh -e
# Dipanggil panel 3D setelah ukuran.json berubah: hasilnya model.glb dan model.step
cd "$(dirname "$0")"
for P in python3 py python; do "$P" -c "" >/dev/null 2>&1 && break; done  # python3 di Windows bisa cuma pintasan ke Store
"$P" ../viewer/ukuran.py bodi.sculta > .bodi
mv .bodi bodi.sculta
sculta eval --strict --scene --out model.step bodi.sculta > build.log 2>&1 || { tail -1 build.log; exit 1; }
sculta eval --strict --scene --out model.glb bodi.sculta > build.log 2>&1 || { tail -1 build.log; exit 1; }
