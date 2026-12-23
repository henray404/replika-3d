"""Tulis ulang warna bahan di GLB dengan angka pecahan penuh.
trimesh membulatkan baseColorFactor ke 8 bit linear, sehingga warna gelap bergeser jadi ungu atau hijau.
Panggil sesudah export: warna("model.glb", {"nama bahan": "#17181a"}); nilai lain: (r, g, b) sRGB 0 sampai 1."""
import json
from pathlib import Path


def linear(w):
    if isinstance(w, str): w = [int(w.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in map(float, w[:3])]


def warna(file, bahan):
    b = Path(file).read_bytes(); n = int.from_bytes(b[12:16], "little"); j = json.loads(b[20:20 + n]); ada = {m.get("name"): m for m in j.get("materials", [])}
    if x := set(bahan) - set(ada): raise ValueError(f"bahan tidak ada di {file}: {sorted(x)}. Yang ada: {sorted(map(str, ada))}")
    for m in j.get("materials", []):
        if m.get("name") in bahan: p = m.setdefault("pbrMetallicRoughness", {}); p["baseColorFactor"] = [*linear(bahan[m["name"]]), p.get("baseColorFactor", [1, 1, 1, 1])[3]]
    t = json.dumps(j).encode(); t += b" " * (-len(t) % 4); sisa = b[20 + n:]
    Path(file).write_bytes(b"glTF" + (2).to_bytes(4, "little") + (20 + len(t) + len(sisa)).to_bytes(4, "little") + len(t).to_bytes(4, "little") + b"JSON" + t + sisa)
