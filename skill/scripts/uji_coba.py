"""Jalankan semua percobaan coba.json di panel asli dengan Chrome sendiri (tanpa jendela). Dipanggil lewat: r3d coba
Hasil: tabel di layar dan render/coba/*.png. Keluar 1 kalau ada yang gagal atau halamannya galat."""
import json, os, sys
from pathlib import Path
from urllib.parse import quote
from playwright.sync_api import sync_playwright

J = json.loads(Path("coba.json").read_text()); A = J["aksi"]; D = Path("render/coba"); D.mkdir(parents=True, exist_ok=True); gagal = []; galat = []
JALAN = """async([n,id,batas,geser])=>{const{s}=uji.coba(),i=id&&id!=='meja'?s.id(id):0,j=i?s.m.body_jntadr[i]:-1,t=j<0?0:s.m.jnt_type[j],k=j<0?0:s.m.jnt_qposadr[j];
  const b=[...document.querySelectorAll('.coba button')].find(b=>b.textContent===n);const e=geser&&[...document.querySelectorAll('.coba label')].find(l=>l.textContent.startsWith(geser[0]))?.querySelector('input');
  if(b)b.click();else if(e){e.value=geser[1];e.dispatchEvent(new Event('input'))}else return['tombol tidak ada',''];let lo=1e9,hi=-1e9,h='';const t0=performance.now();
  while(performance.now()-t0<batas){await new Promise(requestAnimationFrame);if(t){const q=s.d.qpos[k]*(t===3?180/Math.PI:1000);lo=Math.min(lo,q);hi=Math.max(hi,q)}h=s.hasil;if(h&&!h.endsWith('…')&&h!=='Belum menyentuh lantai')break}
  return[h.endsWith('…')?'tidak selesai':h,t?`sendi bergerak ${lo.toFixed(1)} sampai ${hi.toFixed(1)} ${t===3?'derajat':'mm'}`:'']}"""
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--use-angle=metal"] if sys.platform == "darwin" else []); g = b.new_page(viewport=dict(width=900, height=1000)); g.on("pageerror", lambda e: galat.append(str(e)))
    g.goto(f"http://127.0.0.1:{os.environ.get('PANEL_PORT', 8377)}/viewer/index.html?m={quote(Path.cwd().name)}&uji"); g.wait_for_function("window.uji&&uji.part().length>0", timeout=60000); g.get_by_role("button", name="Coba", exact=True).click()
    g.wait_for_function("uji.coba||uji.galat", timeout=60000)
    if x := g.evaluate("uji.galat||''"): sys.exit(f"simulasi gagal dimuat: {x}")
    g.wait_for_timeout(1000); info = g.locator(".coba .info").text_content()
    if "rusak" in info: gagal.append("coba.json"); print("coba.json ditolak panel, yang berjalan percobaan bawaan:", info)
    for i, a in enumerate(A):
        if "coba.json" in gagal: break
        g.locator(".coba .bar.bawah button", has_text="Ulang").click(); g.wait_for_timeout(700)
        sl = next((x for x in J.get("slider", []) if x.get("aksi") == i and x["nilai"] == "derajat"), None)  # kemiringan tampil sebagai penggeser, bukan tombol
        sl = [sl["nama"], a.get("derajat") or sl["max"] / 2] if sl else None; h, gerak = g.evaluate(JALAN, [a["nama"], a.get("id"), 1000 * (a.get("detik", .2) + a.get("tunggu", 1)) * 3 + 5000, sl]); g.screenshot(path=str(D / f"{i + 1}.png"))
        buruk = h.startswith(("Gagal", "Terguling", "tombol tidak", "tidak selesai", "Bergeser")) or not h
        if a["jenis"] == "miring" and not a.get("derajat"): buruk = False  # sudutnya pilihan alat ini, jadi hanya dilaporkan
        gagal += [a["nama"]] if buruk else []; print(f"{a['nama'] + (f' {sl[1]:g}°' if sl and a['jenis'] == 'miring' else ''):24s} {h}{' | ' + gerak if gerak else ''}{'   <- PERIKSA' if buruk else ''}")
    b.close()
if galat: print("galat halaman:", *galat, sep="\n  ")
print("gambar: render/coba/"); sys.exit(bool(gagal or galat))
