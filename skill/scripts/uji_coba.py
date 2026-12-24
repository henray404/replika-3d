"""Jalankan semua percobaan coba.json di panel asli dengan Chrome sendiri (tanpa jendela). Dipanggil lewat: r3d coba
Hasil: tabel di layar dan render/coba/*.png. Keluar 1 kalau ada yang gagal atau halamannya galat."""
import json, os, sys
from pathlib import Path
from urllib.parse import quote
from playwright.sync_api import sync_playwright

J = json.loads(Path("coba.json").read_text()); A = J["aksi"]; D = Path("render/coba"); D.mkdir(parents=True, exist_ok=True); gagal = []; galat = []
JALAN = """async([n,id,batas,geser,induk])=>{const{s}=uji.coba(),i=id&&id!=='meja'?s.id(id):0,j=i?s.m.body_jntadr[i]:-1,t=j<0?0:s.m.jnt_type[j],k=j<0?0:s.m.jnt_qposadr[j];
  const n0=i||1,p0=s.posisi(n0),q0=s.rot(n0),ni=induk?s.id(induk):0,pi=ni?s.posisi(ni):0,sudut=()=>s.d.qpos[k]*(t===3?180/Math.PI:1000),mula=t?sudut():0,b=[...document.querySelectorAll('.coba button')].find(b=>b.textContent===n);const e=geser&&[...document.querySelectorAll('.coba label')].find(l=>l.textContent.startsWith(geser[0]))?.querySelector('input');
  if(b)b.click();else if(e){e.value=geser[1];e.dispatchEvent(new Event('input'))}else return['tombol tidak ada','',0,0,null,0];let lo=1e9,hi=-1e9,h='',g=0,p=0,gi=0;const t0=performance.now();
  while(performance.now()-t0<batas){await new Promise(requestAnimationFrame);g=Math.max(g,s.posisi(n0).distanceTo(p0));p=Math.max(p,s.rot(n0).angleTo(q0)*180/Math.PI);if(ni)gi=Math.max(gi,s.posisi(ni).distanceTo(pi));if(t){const q=sudut();lo=Math.min(lo,q);hi=Math.max(hi,q)}h=s.hasil;if(h&&!h.endsWith('…')&&h!=='Belum menyentuh lantai')break}
  return[h.endsWith('…')?'tidak selesai':h,t?`sendi bergerak ${lo.toFixed(1)} sampai ${hi.toFixed(1)} ${t===3?'derajat':'mm'}`:'',g,p,t?[mula,lo,hi]:null,gi]}"""
WAJIB = ("putar", "jatuh", "taruh", "tepi")  # percobaan yang gunanya memang menggerakkan benda
def diam(a, geser, putar):
    """Percobaan yang seharusnya bergerak tetapi diam. Dorong, miring, dan parkir boleh diam hanya kalau "lulus" memeriksanya."""
    return (geser < .2 and putar < 1) and (a["jenis"] in WAJIB or not a.get("lulus"))


def jauh(a, sendi, gerak, induk):
    """Percobaan yang bergerak tetapi jauh dari yang diminta. gerak = [awal, terkecil, terbesar] sendi, induk = pergeseran benda induknya (mm)."""
    if not sendi or not gerak: return ""
    q, lo, hi = gerak
    if a["jenis"] == "putar" and abs(minta := a["derajat"] - q) > .3:
        dapat = hi - q if minta > 0 else q - lo
        if not .5 <= dapat / abs(minta) <= 1.5: return f"Berputar {dapat:.1f} dari {abs(minta):.1f} derajat yang diminta"
    if a["jenis"] == "dorong":
        if sendi["jenis"] == "geser" and (b := sendi.get("batas")) and hi - lo < .5 * (penuh := max(abs(x - q) for x in b)): return f"Bergeser {hi - lo:.2f} dari {penuh:.2f} mm langkahnya"
        if induk > 5 and not a.get("lulus"): return f"{sendi.get('induk')} ikut terdorong {induk:.0f} mm"
    return ""


def lawan(A, a):
    """Percobaan engsel yang sama ke sudut lain, misalnya "Tutup layar" untuk "Buka layar"."""
    return next((b for b in A if a["jenis"] == b["jenis"] == "putar" and b.get("id") == a.get("id") and abs(b["derajat"] - a["derajat"]) > 1), None)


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
        sl = [sl["nama"], a.get("derajat") or sl["max"] / 2] if sl else None; sendi = lambda a: next((x.get("sendi") or {} for x in J.get("gabung", []) + J.get("benda", []) if x["id"] == a.get("id")), {}); jalan = lambda a, sl=None: g.evaluate(JALAN, [a["nama"], a.get("id"), 1000 * (a.get("detik", .2) + a.get("tunggu", 1)) * 3 + 5000, sl, sendi(a).get("induk")]); h, gerak, *pindah, qs, induk = jalan(a, sl); sesudah = ""
        if diam(a, *pindah) and (b0 := lawan(A, a)): jalan(b0); sesudah = f" | sesudah {b0['nama']}"; h, gerak, *pindah, qs, induk = jalan(a, sl)  # posisi awalnya sudah di sasaran
        g.screenshot(path=str(D / f"{i + 1}.png"))
        buruk = h.startswith(("Gagal", "Terguling", "tombol tidak", "tidak selesai", "Bergeser")) or not h
        if diam(a, *pindah) and not buruk: buruk = True; h = f"Tidak bergerak ({h})"
        if not buruk and (x := jauh(a, sendi(a), qs, induk)): buruk = True; h = f"{x} ({h})"
        if a["jenis"] == "miring" and not a.get("derajat"): buruk = False  # sudutnya pilihan alat ini, jadi hanya dilaporkan
        gagal += [a["nama"]] if buruk else []; print(f"{a['nama'] + (f' {sl[1]:g}°' if sl and a['jenis'] == 'miring' else ''):24s} {h}{' | ' + gerak if gerak else ''}{sesudah}{'   <- PERIKSA' if buruk else ''}")
    b.close()
if galat: print("galat halaman:", *galat, sep="\n  ")
print("gambar: render/coba/"); sys.exit(bool(gagal or galat))
