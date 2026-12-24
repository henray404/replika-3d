import { objek, beriNama, salin, ekspor } from './berkas.js';
import * as T from 'three';
import { OrbitControls } from 'a/controls/OrbitControls.js';
import { GLTFLoader } from 'a/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'a/environments/RoomEnvironment.js';

const $ = i => document.getElementById(i), V = $('v');
const m = (new URLSearchParams(location.search).get('m') || '').replace(/[^\w-]/g, ''), dir = `../${m}/`;
const diam = matchMedia('(prefers-reduced-motion:reduce)').matches;
const BIRU = new T.Color(0x3f75cb), AKSEN = new T.Color(0xe47350), BESAR = 1.6; // sisi terpanjang model di layar

const R = new T.WebGLRenderer({ antialias: true, alpha: true });
R.setPixelRatio(Math.min(devicePixelRatio, 2)); R.toneMapping = T.ACESFilmicToneMapping; R.localClippingEnabled = true; V.prepend(R.domElement);
const S = new T.Scene;
S.environment = new T.PMREMGenerator(R).fromScene(new RoomEnvironment, .03).texture; S.environmentIntensity = .6;
const sun = new T.DirectionalLight('#fff', 2.4); sun.position.set(-2, 4, 2); S.add(sun);
const cam = new T.PerspectiveCamera(32, 1, .01, 100), C = new OrbitControls(cam, R.domElement);
C.enableDamping = !diam; C.autoRotateSpeed = 1.6;
const clip = new T.Plane(new T.Vector3(-1, 0, 0), 9), ray = new T.Raycaster, AWAL = new T.Vector3(-.8, 2.1, 1.9);

let akar = null, part = [], lama = {}, t0 = 0, data = null, tampil = null, pilih = null, ikut = true, skala = 1, ukuran = new T.Vector3;
let mode = 'pilih', gaya = 'gambar', terbang = null, jangkar = null, sasaran = [], kisi = null;
const sembunyi = new Set, nama = n => n.replace(/_/g, ' ');

/* Garis kisi ikut bidang XZ model dan memudar di tepi. */
function buatKisi() {
  const c = document.createElement('canvas');
  c.width = c.height = 2048;
  const g = c.getContext('2d');
  g.translate(1024, 1024);
  for (let i = -960; i <= 960; i += 48) {
    g.strokeStyle = i ? '#00000020' : '#ce7359';
    g.lineWidth = i ? 1.4 : 2;
    g.beginPath();
    g.moveTo(i, -1024); g.lineTo(i, 1024);
    g.moveTo(-1024, i); g.lineTo(1024, i);
    g.stroke();
  }
  const pudar = g.createRadialGradient(0, 0, 320, 0, 0, 1024);
  pudar.addColorStop(0, '#fff'); pudar.addColorStop(1, 'transparent');
  g.globalCompositeOperation = 'destination-in';
  g.fillStyle = pudar; g.fillRect(-1024, -1024, 2048, 2048);
  const tx = new T.CanvasTexture(c);
  tx.colorSpace = T.SRGBColorSpace;
  tx.anisotropy = Math.min(8, R.capabilities.getMaxAnisotropy());
  if (kisi) { kisi.material.map.dispose(); kisi.material.map = tx; return }
  kisi = new T.Mesh(new T.PlaneGeometry(5, 5), new T.MeshBasicMaterial({
    map: tx, transparent: true, depthWrite: false, toneMapped: false
  }));
  kisi.rotation.x = -Math.PI / 2;
  kisi.renderOrder = -1;
  S.add(kisi);
}
buatKisi();

const u = { cap: { value: 0 }, warna: { value: AKSEN.clone().convertLinearToSRGB() }, biru: { value: BIRU.clone().convertLinearToSRGB() } };
function siapkan(mesh) { // satu bahan per mesh: sorotan pilihan, dan muka dalam diberi warna rata supaya hasil potong tampak pejal
  const b = mesh.material = mesh.material.clone(), s = b.userData.sorot = { value: 0 };
  b.side = T.DoubleSide; b.clippingPlanes = [clip]; b.userData.asal = { transparent: b.transparent, opacity: b.opacity, depthWrite: b.depthWrite };
  b.onBeforeCompile = h => {
    Object.assign(h.uniforms, { uSorot: s, uCap: u.cap, uWarna: u.warna, uBiru: u.biru });
    h.fragmentShader = 'uniform float uSorot,uCap;uniform vec3 uWarna,uBiru;\n' + h.fragmentShader.replace('#include <dithering_fragment>',
      '#include <dithering_fragment>\ngl_FragColor.rgb=mix(gl_FragColor.rgb,uBiru*(.95+.12*dot(gl_FragColor.rgb,vec3(.3,.6,.1))),uSorot);if(!gl_FrontFacing&&uCap>.5)gl_FragColor=vec4(uWarna*.85,1.);');
  };
  b.customProgramCacheKey = () => 'panel';
}
const tiap = (p, f) => p.o.traverse(x => x.isMesh && f(x));
let antre = 0;
const bertekstur = b => ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'emissiveMap'].some(k => b[k]);
async function garisTepi() { // dicicil per part supaya panel tidak macet
  const n = ++antre, simpanan = new Map;
  for (const p of part) { const M = []; tiap(p, x => M.push(x)); for (const x of M) {
    if (n !== antre) return; if (x.userData.tepi || bertekstur(x.material)) continue; // tekstur sudah membawa garisnya sendiri
    x.geometry.computeBoundingBox(); if (Math.max(...x.geometry.boundingBox.getSize(titik)) < Math.max(...ukuran) * .05) continue; // huruf dan simbol kecil jadi ruwet kalau digarisi
    let g = simpanan.get(x.geometry); if (!g) { await new Promise(r => setTimeout(r)); simpanan.set(x.geometry, g = new T.EdgesGeometry(x.geometry, 32)) }
    const c = x.material.color, terang = .3 * c.r + .6 * c.g + .1 * c.b;
    const e = x.userData.tepi = new T.LineSegments(g, new T.LineBasicMaterial({ color: terang < .08 ? 0x909090 : 0x202020, transparent: true, opacity: terang < .08 ? .5 : .7, clippingPlanes: [clip] }));
    e.raycast = () => { }; e.visible = gaya !== 'nyata'; x.add(e);
  } }
}
function pasangGaya() {
  for (const p of part) tiap(p, x => { const b = x.material, a = b.userData.asal, t = gaya === 'tembus'; if (b.transparent !== (t || a.transparent)) b.needsUpdate = true;
    b.transparent = t || a.transparent; b.opacity = t ? .16 : a.opacity; b.depthWrite = t ? false : a.depthWrite; if (x.userData.tepi) x.userData.tepi.visible = gaya !== 'nyata' });
}
function sorot(p, titik) {
  if (pilih) tiap(pilih, x => x.material.userData.sorot.value = 0);
  pilih = p; if (p) tiap(p, x => x.material.userData.sorot.value = .95);
  jangkar = p && titik ? titik.clone() : null; $('menu').hidden = !jangkar; if (jangkar) isiAngka(p); if (p) $('menu').firstElementChild.textContent = nama(p.nama);
}
function urut(n) { const l = data.langkah || [], i = l.findIndex(x => new RegExp(x.part).test(n)); return i < 0 ? l.length : i }
function mainkan(semua) {
  let k = 0; const berubah = p => semua || lama[p.nama] !== p.sidik, jeda = Math.min(Math.max(9000 / part.filter(berubah).length, 90), 650);
  part.sort((a, b) => urut(a.nama) - urut(b.nama) || a.nama.localeCompare(b.nama));
  for (const p of part) { p.aksi = lama[p.nama] && !semua ? 'Ubah' : 'Pasang'; p.mulai = berubah(p) && !diam ? k++ * jeda + 350 : -1e9 } t0 = performance.now();
}
let pemuatan = 0;
async function muat(v) {
  const urutan=++pemuatan;
  const g = (await new GLTFLoader().loadAsync(dir + 'versi/' + v + '.glb')).scene; if(urutan!==pemuatan)return; tutupBeda(); sorot(null); bersihUkur(); tutupMinta();
  const b = new T.Box3().setFromObject(g,true), tg = b.getCenter(new T.Vector3), pertama = !akar; b.getSize(ukuran); skala = BESAR / Math.max(...ukuran);
  if (akar) { S.remove(akar); akar.traverse(o => { o.geometry?.dispose(); o.material?.dispose() }) }
  akar = new T.Group; akar.scale.setScalar(skala); g.position.sub(tg); akar.userData.tengah = tg; akar.add(g); S.add(akar); akar.updateMatrixWorld(true);
  part = beriNama(objek(g)).map(o => {
    const b = new T.Box3().setFromObject(o), d = b.getCenter(new T.Vector3).divideScalar(skala); let n = 0;
    o.traverse(x => { if (x.isMesh) { siapkan(x); n += x.geometry.attributes.position.count } });
    d.y = d.y * 3 + (/body|cangkang_atas/.test(o.name) ? 0 : Math.sign(d.y || 1) * ukuran.y * .8);
    return { o, nama: o.name, p0: o.position.clone(), d, sidik: n + b.min.toArray().concat(b.max.toArray()).map(x => x.toFixed(4)).join() };
  });
  mainkan(pertama); lama = Object.fromEntries(part.map(p => [p.nama, p.sidik])); pasangGaya(); garisTepi();
  const mm = x => +((x * 1000).toFixed(2)); $('ukuran').textContent = `${mm(ukuran.x)} × ${mm(ukuran.z)} × ${mm(ukuran.y)}`; $('jumlah').textContent = part.length;
  tampil=v; if(halaman!=='editor') pindah(halaman); isiVersi(); bacaAngka(); isiDaftar(); if (pertama) { const [p, t] = bingkai(AWAL); cam.position.copy(p); C.target.copy(t) }
}

/* ---------- kabar dari AI (live.json) ---------- */
let putus = false; // data lama tetap dipakai saat live.json gagal dibaca, supaya tombol tidak mati
async function cek() {
  try {
    const d = await (await fetch(dir + 'live.json?' + Date.now(), { cache: 'no-store' })).json(), ganti = putus || JSON.stringify(d) !== JSON.stringify(data); if (ganti && data && !$('kabar').dataset.pulih && !$('kabar').querySelector('button:not(.tutup)')) $('kabar').hidden = true; data = d; putus = false;
    if (ganti) {
      $('judul').textContent = document.title = d.judul; $('teks').textContent = d.teks; $('lt').textContent = d.persen < 100 ? `Tahap, ${d.persen}%` : 'Tahap';
      $('progres').firstChild.style.width = d.persen + '%'; document.body.classList.toggle('selesai', d.persen >= 100);
      if (!d.galat || d.galat!==galatDitutup) {
        $('galat').hidden=!d.galat; $('galat').firstElementChild.textContent=d.galat||'';
        galatDitutup=null;
      }
      const akhir = d.versi.at(-1), sel = ikut ? akhir : $('versi').value; $('versi').replaceChildren(...d.versi.map(v => new Option([v,d.info?.[v]?.teks].filter(Boolean).join(' · '), v))); $('versi').value = sel; $('riwayat').hidden = $('ulang').hidden = !akhir; isiVersi();
      if (sel && sel !== tampil) await muat(sel); else if(sel) bacaAngka()
    }
  } catch (e) { $('teks').textContent = 'Panel terputus: ' + e.message; putus = true }
  setTimeout(cek, 1000);
}
$('versi').onchange = async e => { ikut = e.target.value === data.versi.at(-1); try { await muat(e.target.value) } catch(x) { $('versi').value=tampil; kabar(x.message) } };
$('ulang').onclick = () => mainkan(true);

/* ---------- laci alat ---------- */
$('reset').onclick = () => { buka(null); awal() };
const tombol = [...document.querySelectorAll('[data-buka]')];
// Sisakan ruang untuk model saat membaca detail versi atau mengekspor.
function sisakanRuang() {
  const laci=['l-versi','l-file'].map($).find(x=>!x.hidden);
  if(!laci){
    if(cam.view?.enabled){cam.zoom=1;cam.clearViewOffset()}
    return;
  }
  const w=V.clientWidth,h=V.clientHeight;
  if(!w||!h)return;
  const samping=w>850, atas=laci.offsetTop+laci.offsetHeight;
  cam.zoom=samping?Math.min(1,(w-290)/h):Math.max(.35,Math.min(1,(h-atas-60)/Math.min(w,h)));
  cam.setViewOffset(w,h,samping?142:0,samping?0:-(atas-60)/2,w,h);
}
const tata=new ResizeObserver(sisakanRuang);
for(const el of [V,$('l-versi'),$('l-file')])tata.observe(el);
function buka(n) {
  if(n==='file') syarat();
  if(n) { $('kabar').hidden=true; if(jangkar)sorot(null); tutupMinta(); bersihUkur() }
  if(bayang || !$('l-versi').hidden) tutupBeda();
  for (const t of tombol) { const x = t.dataset.buka === n && t.ariaExpanded !== 'true'; t.ariaExpanded = x; $('l-' + t.dataset.buka).hidden = !x } }
tombol.forEach(t => { t.ariaExpanded = false; t.onclick = () => buka(t.dataset.buka) });
const radio = (id, f) => $(id).onclick = e => { const b = e.target.closest('[data-n]'); if (!b) return; for (const x of $(id).children) x.ariaChecked = x === b; f(b.dataset.n) };
let sumbu = 'x'; radio('sumbu', n => { sumbu = n; potong() }); radio('gaya', n => { gaya = n; pasangGaya() }); radio('mode', n => { if(n==='edit'){setMode(mode); mulaiEdit()} else setMode(n) });
function potong() { // 0 = utuh; bidang bergerak dari sisi kanan, depan, atau atas
  const v = +$('potong').value, h = ukuran[sumbu] * skala / 2 * (1 + +$('urai').value * 1.8) + .01; $('npotong').textContent = v ? Math.round(v * 100) + '%' : 'utuh';
  clip.normal.set(0, 0, 0)[sumbu] = -1; clip.constant = v ? h - v * 2 * h : 99; u.cap.value = v ? 1 : 0;
}
$('potong').oninput = potong; $('urai').oninput = () => { $('nurai').textContent = Math.round($('urai').value * 100) + '%'; potong() }; $('putar').onchange = e => C.autoRotate = e.target.checked;
function isiDaftar() { // part bernomor (baut_1, baut_2) jadi satu baris
  const G = new Map; for (const p of part) { const k = p.nama.replace(/_\d+$/, ''); G.set(k, [...G.get(k) || [], p]) }
  $('daftar').replaceChildren(...[...G].map(([k, P]) => {
    const d = document.createElement('div'), c = document.createElement('input'), b = document.createElement('button'); c.type = 'checkbox'; c.checked = P.some(p => !sembunyi.has(p.nama)); c.ariaLabel = 'Tampilkan ' + nama(k);
    c.onchange = () => { P.forEach(p => c.checked ? sembunyi.delete(p.nama) : sembunyi.add(p.nama)); segar() }; b.textContent = nama(k) + (P.length > 1 ? ` (${P.length})` : '');
    b.onclick = () => { buka(null); setMode('pilih'); sorot(P[0], new T.Box3().setFromObject(P[0].o).getCenter(new T.Vector3)) }; d.append(c, b); return d;
  })); $('semua').hidden = !sembunyi.size;
}
const segar = () => { if (pilih && sembunyi.has(pilih.nama)) sorot(null); isiDaftar() };
$('semua').onclick = () => { sembunyi.clear(); segar() };
$('m-sembunyi').onclick = () => { sembunyi.add(pilih.nama); segar() };
$('m-sendiri').onclick = () => { for (const p of part) p === pilih ? sembunyi.delete(p.nama) : sembunyi.add(p.nama); segar() };

/* ---------- pandangan ---------- */
function terbangKe(pos, tgt = new T.Vector3) { if (diam) { cam.position.copy(pos); C.target.copy(tgt) } else terbang = { a: cam.position.clone(), b: pos, c: C.target.clone(), d: tgt, t: performance.now() } }
function bingkai(arah) { // jarak kamera terdekat yang memuat semua part yang tampil, dilihat dari arah itu
  const b = new T.Box3; for (const p of part) if (!sembunyi.has(p.nama)) b.expandByObject(p.o); if (b.isEmpty()) b.set(new T.Vector3(-.5, -.3, -.4), new T.Vector3(.5, .3, .4));
  const c = b.getCenter(new T.Vector3), z = arah.clone().normalize(), x = new T.Vector3(0, 1, 0).cross(z).normalize(), y = z.clone().cross(x), tv = Math.tan(cam.fov * Math.PI / 360), th = tv * cam.aspect; let d = 0;
  for (let i = 0; i < 8; i++) { const q = new T.Vector3(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).sub(c); d = Math.max(d, q.dot(z) + 1.16 * Math.max(Math.abs(q.dot(x)) / th, Math.abs(q.dot(y)) / tv)) }
  return [z.multiplyScalar(d).add(c), c];
}
const awal = () => terbangKe(...bingkai(AWAL)), pas = () => terbangKe(...bingkai(cam.position.clone().sub(C.target)));
$('awal').onclick = awal; $('pas').onclick = pas;
for (const b of document.querySelectorAll('[data-a]')) b.onclick = () => { const a = new T.Vector3(...b.dataset.a.split(',').map(Number)); if (a.y) a.z = .001; terbangKe(...bingkai(a)) };
const KP = 'pandangan:' + m; let simpanan = []; try { simpanan = JSON.parse(localStorage[KP] || '[]') } catch { }
function isiSimpanan() {
  localStorage[KP] = JSON.stringify(simpanan); $('simpanan').replaceChildren(...simpanan.map((s, i) => {
    const d = document.createElement('div'), b = document.createElement('button'), x = document.createElement('button'); b.textContent = 'Pandangan ' + s.no; x.textContent = 'Hapus'; x.ariaLabel = 'Hapus pandangan ' + s.no;
    b.onclick = () => { terbangKe(new T.Vector3(...s.p), new T.Vector3(...s.t)); $('urai').value = s.u; $('potong').value = s.k; $('sumbu').querySelector(`[data-n=${s.s}]`).click(); $('urai').oninput(); sembunyi.clear(); s.h.forEach(n => sembunyi.add(n)); segar() };
    x.onclick = () => { simpanan.splice(i, 1); isiSimpanan() }; d.append(b, x); return d }));
}
$('simpan').onclick = () => { simpanan.push({ no: 1 + Math.max(0, ...simpanan.map(s => s.no)), p: cam.position.toArray(), t: C.target.toArray(), u: $('urai').value, k: $('potong').value, s: sumbu, h: [...sembunyi] }); isiSimpanan() };
isiSimpanan();

/* ---------- pilih, ukur, ubah ---------- */
function tembak(x, y) {
  const w = V.clientWidth, h = V.clientHeight; ray.setFromCamera(new T.Vector2(x / w * 2 - 1, 1 - y / h * 2), cam);
  const k = ray.intersectObjects(part.filter(p => p.o.visible).map(p => p.o)).find(k => clip.distanceToPoint(k.point) >= 0); if (!k) return null;
  let o = k.object; while (o && !part.some(p => p.o === o)) o = o.parent; return { ...k, p: part.find(p => p.o === o) };
}
const layar = t => { const q = t.clone().project(cam); return [(q.x + 1) / 2 * V.clientWidth, (1 - q.y) / 2 * V.clientHeight] };
// Titik di layar -> mm di sumbu skrip model (Z ke atas). GLB memakai Y ke atas, jadi (x, y, z) -> (x, -z, y). Geser urai dikurangi dulu.
const keMm = (t, p) => { const q = t.clone().divideScalar(skala).sub(p.o.position).add(p.p0).add(akar.userData.tengah); return [q.x * 1000, -q.z * 1000, q.y * 1000] };
let titikUkur = [], jalur = [];
function bersihUkur() { titikUkur = []; $('gukur').style.display = 'none'; $('jarak').hidden = true }
function setMode(n) { buka(null); mode = V.dataset.mode = n; C.enabled = n !== 'ubah'; for (const x of $('mode').children) x.ariaChecked = x.dataset.n === n; bersihUkur(); tutupMinta(); if (n !== 'pilih') sorot(null) }
function tempel(k, x, y) { // tarik ke sudut segitiga terdekat kalau jaraknya di bawah 10 piksel
  const a = k.object.geometry.attributes.position; let t = k.point, d = 10;
  for (const i of [k.face.a, k.face.b, k.face.c]) { const q = k.object.localToWorld(new T.Vector3().fromBufferAttribute(a, i)), [u, v] = layar(q), j = Math.hypot(u - x, v - y); if (j < d) { d = j; t = q } } return t.clone();
}
const D = R.domElement; let turun = null;
D.addEventListener('pointerdown', e => {
  if(!$('l-versi').hidden || !$('l-file').hidden){buka(null);turun=null;return}
  buka(null); turun = [e.offsetX, e.offsetY]; terbang = null; if (mode === 'ubah') { tutupMinta(); D.setPointerCapture(e.pointerId); jalur = [turun] } });
D.addEventListener('pointermove', e => { if (mode === 'ubah' && turun) { jalur.push([e.offsetX, e.offsetY]); gambarJalur() } });
D.addEventListener('pointercancel', () => { turun = null; tutupMinta() });
D.addEventListener('pointerup', e => {
  if (!turun) return; const [x, y] = [e.offsetX, e.offsetY], geser = Math.hypot(x - turun[0], y - turun[1]); turun = null;
  if (mode === 'ubah') { const X = jalur.map(p => p[0]), Y = jalur.map(p => p[1]); return Math.max(...X) - Math.min(...X) + Math.max(...Y) - Math.min(...Y) > 24 ? lingkari() : tandai(tembak(x, y)) }
  if (geser > 4) return; const k = tembak(x, y);
  if (mode === 'pilih') return sorot(k?.p || null, k?.point);
  if (k) { if (titikUkur.length > 1) bersihUkur(); titikUkur.push(tempel(k, x, y)) }
});
const gambarJalur = tutup => $('garis').setAttribute('d', jalur.length ? 'M' + jalur.map(p => p.map(n => n.toFixed(1)).join()).join('L') + (tutup ? 'Z' : '') : '');
function dalam(x, y) { let d = false; for (let i = 0, j = jalur.length - 1; i < jalur.length; j = i++) { const [a, b] = jalur[i], [c, e] = jalur[j]; if (b > y !== e > y && x < (c - a) * (y - b) / (e - b) + a) d = !d } return d }
function lingkari() {
  gambarJalur(true); const X = jalur.map(p => p[0]), Y = jalur.map(p => p[1]), a = Math.min(...X), b = Math.max(...X), c = Math.min(...Y), d = Math.max(...Y), H = new Map;
  for (let i = 0; i < 12; i++) for (let j = 0; j < 12; j++) { const x = a + (b - a) * (i + .5) / 12, y = c + (d - c) * (j + .5) / 12; if (!dalam(x, y)) continue; const k = tembak(x, y); if (k) H.set(k.p, [...H.get(k.p) || [], k.point]) }
  sasaran = [...H].sort((p, q) => q[1].length - p[1].length).map(([p, t]) => ({ nama: p.nama, titik_mm: keMm(t.reduce((s, q) => s.add(q), new T.Vector3).divideScalar(t.length), p) }));
  sorot(H.size === 1 ? H.keys().next().value : null);
  bukaMinta((a + b) / 2, c, d);

}
function tandai(k) { jalur = []; if (!k) return tutupMinta(); sorot(k.p); sasaran = [{ nama: k.p.nama, titik_mm: keMm(k.point, k.p) }]; bukaMinta(...layar(k.point)) }
let targetForm;
function letakMinta() {
  const f = $('minta');
  if (f.hidden || !targetForm) return;
  const [x, atas, bawah] = targetForm;
  const tinggi = f.offsetHeight;
  const diAtas = atas >= tinggi + 92 || atas > V.clientHeight - bawah;
  const y = diAtas ? atas : bawah;
  // Saat satu titik dipilih, sisakan ruang untuk seluruh permukaan part.
  const jarak = atas === bawah ? Math.min(96, V.clientWidth * .16) : 32;
  const [kiri, awal] = taruh(f, x - f.offsetWidth / 2, diAtas ? y - tinggi - jarak : y + jarak);
  const garis = $('penghubung');
  garis.setAttribute('x1', x); garis.setAttribute('y1', y);
  garis.setAttribute('x2', Math.max(kiri + 16, Math.min(kiri + f.offsetWidth - 16, x)));
  garis.setAttribute('y2', diAtas ? awal + tinggi : awal);
}
new ResizeObserver(letakMinta).observe($('minta'));
function bukaMinta(x, y, bawah = y) {
  targetForm = [x, y, bawah];
  $('kena').textContent = sasaran.length ? sasaran.slice(0, 4).map(s => nama(s.nama)).join(', ') + (sasaran.length > 4 ? ` dan ${sasaran.length - 4} lagi` : '') : 'Coretan tidak mengenai part mana pun.';
  const f = $('minta'); f.hidden = false; letakMinta(); $('teks-ubah').focus({ preventScroll: true });
}
function taruh(el, x, y) {
  x = Math.max(10, Math.min(x, V.clientWidth - el.offsetWidth - 10));
  y = Math.max(56, Math.min(y, V.clientHeight - el.offsetHeight - 60));
  el.style.transform = `translate(${x}px,${y}px)`;
  return [x, y];
}
function tutupMinta() { if (!$('minta').hidden && pilih && !jangkar) sorot(null); $('minta').hidden = true; jalur = []; sasaran = []; gambarJalur() }
$('batal').onclick = tutupMinta;
$('m-ubah').onclick = () => { const p = pilih, t = jangkar; setMode('ubah'); tandai({ p, point: t }) };
function potret() { // gambar model + coretan, lebar maksimal 1400 px
  R.render(S, cam); const w = V.clientWidth, h = V.clientHeight, s = Math.min(1400 / w, R.getPixelRatio()), c = document.createElement('canvas'); c.width = w * s; c.height = h * s;
  const g = c.getContext('2d'); g.fillStyle = getComputedStyle(V).backgroundColor; g.fillRect(0, 0, c.width, c.height); g.drawImage(D, 0, 0, c.width, c.height); g.scale(s, s);
  g.strokeStyle = '#ef602b'; g.lineWidth = 3; g.lineJoin = 'round'; if (jalur.length) g.stroke(new Path2D($('garis').getAttribute('d'))); return c.toDataURL('image/png');
}
$('teks-ubah').onkeydown = e => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) $('minta').requestSubmit() };
$('minta').onsubmit = async e => {
  e.preventDefault(); const teks = $('teks-ubah').value.trim(), b = e.target.querySelector('.utama'); if (!teks) return $('teks-ubah').focus(); b.disabled = true;
  try {
    const r = await fetch('/ubah', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ m, teks, versi: tampil, part: sasaran, gambar: potret() }) }), j = await r.json().catch(() => ({}));
    if (!r.ok) throw Error(j.galat || 'server panel perlu dinyalakan ulang');
    $('teks-ubah').value = ''; setMode('pilih'); kabar(j.terkirim ? 'Terkirim ke chat AI. Versi barunya nanti muncul di sini.' : 'Tersimpan, tapi belum sampai ke AI. Salin pesannya lalu tempel di chat.', j.terkirim ? null : j.pesan);
  } catch (x) { kabar('Gagal mengirim: ' + x.message + '. Tulisanmu masih ada.') } b.disabled = false;
};
function kabar(t, salin) {
  delete $('kabar').dataset.pulih; $('kabar').textContent = t;
  const tutup = document.createElement('button'); tutup.className='tutup'; tutup.textContent='×'; tutup.ariaLabel='Tutup'; tutup.onclick=()=>$('kabar').hidden=true; $('kabar').prepend(tutup); $('kabar').hidden = false; if (salin) { const b = document.createElement('button'); b.textContent = 'Salin pesan'; b.onclick = async () => { await navigator.clipboard.writeText(salin); b.textContent = 'Sudah disalin' }; $('kabar').append(b) }
}
addEventListener('keydown', e => {
  if ($('studio').open || halaman!=='editor') return;
  if (e.key === 'Tab' && !e.shiftKey && e.target.matches('[data-buka][aria-expanded=true]')) {
    const kontrol = $('l-' + e.target.dataset.buka).querySelector('button:not([hidden]):not(:disabled), input:not([hidden]), select');
    if (kontrol) { e.preventDefault(); kontrol.focus() }
  }
  if (e.key === 'Escape') {
    const kembali = tombol.find(t => t.ariaExpanded === 'true') || $('mode').firstElementChild;
    kembali.focus(); buka(null); setMode('pilih'); sorot(null); $('kabar').hidden = true }
  if (e.target.matches('[role=radio]') && /^Arrow/.test(e.key)) {
    e.preventDefault();
    const grup = [...e.target.parentElement.children];
    const arah = /Right|Down/.test(e.key) ? 1 : -1;
    const b = grup[(grup.indexOf(e.target) + arah + grup.length) % grup.length];
    b.focus(); b.click(); return;
  }
  if (/TEXTAREA|SELECT|INPUT/.test(e.target.tagName) || e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.key === '4') awal(); if (e.key === 'f') pas(); if (e.key === 'E') buka('urai');
});

/* ---------- mulai terbentuk: kotak yang berganti ukuran sebelum versi pertama ada ---------- */
const kotak = new T.LineSegments(new T.EdgesGeometry(new T.BoxGeometry(1, 1, 1)), new T.LineBasicMaterial({ color: AKSEN, toneMapped: false })); S.add(kotak);
const BENTUK = [[.9, .3, .6], [.45, .8, .45], [1.1, .22, .8], [.6, .6, .6], [.35, .5, 1]];
cam.position.copy(AWAL); skala = BESAR / .16; ukuran.set(.16, .06, .1);
/* ---------- kursor AI ---------- */
const kur = $('kursor'), pos = { x: 0, y: 0 }, titik = new T.Vector3; let tKur = 0;
function kursor(t) {
  const w = V.clientWidth, h = V.clientHeight, q = part.filter(p => p.mulai >= 0), i = q.findLastIndex(p => t - t0 >= p.mulai - 350), p = q[i], pasang = p && t - t0 < q.at(-1).mulai + 900; let x = w / 2, y = h / 2;
  if (p) [x, y] = layar(new T.Box3().setFromObject(p.o).getCenter(titik)); else if (kotak.visible) [x, y] = layar(titik.copy(kotak.scale).multiplyScalar(.5).add(kotak.position));
  if (!pasang && !diam) { x += Math.sin(t / 900) * 7; y += Math.cos(t / 1300) * 5 }
  const a = diam || !tKur ? 1 : 1 - Math.exp((tKur - t) / 110); tKur = t; pos.x += (Math.min(Math.max(x, 8), w - 30) - pos.x) * a; pos.y += (Math.min(Math.max(y, 8), h - 50) - pos.y) * a;
  kur.style.transform = `translate(${pos.x}px,${pos.y}px)`; kur.className = pos.x > w - 250 && pos.x > w / 2 ? 'kiri' : '';
  const s = pasang ? `${p.aksi} ${nama(p.nama)} (${i + 1}/${q.length})` : data?.teks || ''; if (kur.lastChild.textContent !== s) kur.lastChild.textContent = s;
  kur.style.opacity = pasang || data?.persen < 100 ? 1 : 0;
}

/* ---------- putaran gambar ---------- */
new ResizeObserver(() => { const w = V.clientWidth, h = V.clientHeight; if(!w||!h)return; R.setSize(w, h); cam.aspect = w / h; cam.fov = w / h < 1.2 ? Math.min(32 * 1.2 / (w / h), 75) : 32; cam.updateProjectionMatrix(); letakMinta() }).observe(V);
function gambarEditor(t) {
  if ($('studio').open || halaman!=='editor') return;
  const ur = +$('urai').value;
  for (const p of part) { const k = Math.min(Math.max((t - t0 - p.mulai) / 520, 0), 1); p.o.visible = k > 0 && !sembunyi.has(p.nama); p.o.position.copy(p.p0).addScaledVector(p.d, ur * .9); p.o.position.y += Math.pow(1 - k, 3) * .05 }
  if (kisi) kisi.position.y = -ukuran.y * skala / 2 - .003 - ur * ukuran.y * skala * 1.6;
  if (kotak.visible = !akar && data?.persen < 100) { const i = diam ? 0 : t / 1500 % BENTUK.length, a = BENTUK[i | 0], b = BENTUK[(i + 1 | 0) % BENTUK.length], f = diam ? 0 : T.MathUtils.smoothstep(i % 1, .55, 1); kotak.scale.set(...a.map((x, j) => x + (b[j] - x) * f)); kotak.position.y = -ukuran.y * skala / 2 + kotak.scale.y / 2 }
  if (terbang) { const k = Math.min((t - terbang.t) / 450, 1), e = 1 - Math.pow(1 - k, 3), r = T.MathUtils.lerp(terbang.a.distanceTo(terbang.c), terbang.b.distanceTo(terbang.d), e); C.target.lerpVectors(terbang.c, terbang.d, e);
    cam.position.lerpVectors(terbang.a.clone().sub(terbang.c), terbang.b.clone().sub(terbang.d), e).setLength(r).add(C.target); if (k === 1) terbang = null }
  C.update(); const jr = cam.position.length(); cam.near = Math.max(.01, (jr - 2.5) * .8, jr * .04); cam.far = jr + 12; cam.updateProjectionMatrix(); // rentang sempit supaya muka yang berdekatan tidak belang
  $('mulai').hidden = !kotak.visible;
  R.render(S, cam); kursor(t);
  const e = cam.matrixWorldInverse.elements; $('kubus').firstElementChild.style.transform = `matrix3d(${[e[0], -e[1], e[2], 0, -e[4], e[5], -e[6], 0, e[8], -e[9], e[10], 0, 0, 0, 0, 1].map(x => x.toFixed(5))})`;
  if (jangkar) {
    const [x,y]=layar(jangkar), menu=$('menu'), ruang=y-menu.offsetHeight-60;
    const sela=Math.min(ruang,Math.max(30,V.clientHeight*.19));
    taruh(menu,x-menu.offsetWidth/2,ruang>20?y-menu.offsetHeight-sela:y+22);
  }
  if (titikUkur.length) {
    const [a, b] = [layar(titikUkur[0]), layar(titikUkur.at(-1))], g = $('gukur'); g.style.display = 'block'; for (const l of g.querySelectorAll('line')) { l.x1.baseVal.value = a[0]; l.y1.baseVal.value = a[1]; l.x2.baseVal.value = b[0]; l.y2.baseVal.value = b[1] }
    g.children[2].setAttribute('transform', `translate(${a})`); g.children[3].setAttribute('transform', `translate(${b})`);
    if (titikUkur.length > 1) { $('jarak').hidden = false; $('jarak').textContent = (titikUkur[0].distanceTo(titikUkur[1]) / skala * 1000).toFixed(1).replace('.', ',') + ' mm'; taruh($('jarak'), (a[0] + b[0]) / 2 + 8, (a[1] + b[1]) / 2 + 8) }
  }
}
/* Permintaan dari editor berbagi kontrak server yang sama dengan panel. */
let galatDitutup, daftarAngka=[], tokenAngka=0;
$('galat').lastElementChild.onclick=()=>{galatDitutup=data.galat;$('galat').hidden=true};
async function post(path, params, isi) {
  const r=await fetch(path+(isi?'?'+new URLSearchParams({m,...params}):''),{
    method:'POST',headers:{'Content-Type':isi?'application/octet-stream':'application/json'},
    body:isi||JSON.stringify({m,...params})
  });
  const j=await r.json();
  if(!r.ok) throw Error(j.galat||'Server tidak bisa memproses file.');
  return j;
}
function aksi(btn,fn) {
  btn.onclick=async e=>{
    e.preventDefault();
    btn.disabled=true;
    try {await fn()} catch(x){kabar(x.message)}
    finally {btn.disabled=false}
  };
}
function pesanAI(j) {
  kabar(j.terkirim?'Terkirim ke chat AI.':'Belum terkirim. Salin pesan ini ke chat.',j.terkirim?null:j.pesan);
}
async function bacaAngka() {
  const id=++tokenAngka;
  let nilai=[];
  try {
    // Hindari 404 untuk proyek lama yang tidak punya berkas ukuran.
    const daftar=await (await fetch(dir,{cache:'no-store'})).text();
    if(/href="ukuran\.json"/i.test(daftar)||!daftar.includes('Directory listing')) {
      const r=await fetch(dir+'ukuran.json',{cache:'no-store'});
      if(r.ok) nilai=(await r.json()).ukuran||[];
    }
  } catch { nilai=[] }
  if(id!==tokenAngka)return;
  daftarAngka=nilai;
  if(jangkar)isiAngka(pilih);
}
function isiAngka(p) {
  const form=$('angka');
  form.replaceChildren();
  const daftar=daftarAngka.filter(u=>!u.part?.length || u.part.some(s=>{
    try{return new RegExp(s).test(p.nama)}catch{return false}
  }));
  if(!daftar.length) {
    const info=document.createElement('p');
    info.textContent='Minta AI menyesuaikan ukuran lewat Ubah.';
    form.append(info);return;
  }
  for(const u of daftar) {
    const label=document.createElement('label'), input=document.createElement('input');
    Object.assign(input,{type:'number',name:u.nama,value:u.nilai,min:u.min,max:u.maks,required:true,step:'any'});
    input.dataset.asal=u.nilai;
    label.append(u.label,input,u.satuan||'mm'); form.append(label);
  }
  const btn=document.createElement('button');
  btn.textContent='Terapkan';btn.className='utama';
  form.append(btn);
  if(tampil!==data.versi.at(-1)||data.info?.[tampil]?.sumber===false) {
    const info=document.createElement('p');
    info.textContent='Ukuran memakai skrip terakhir. Edit manual bisa hilang saat dibangun ulang.';
    form.prepend(info);
  }
  form.onsubmit=async e=>{
    e.preventDefault();
    const nilai=Object.fromEntries([...form.querySelectorAll('input')].filter(x=>+x.dataset.asal!==x.valueAsNumber).map(x=>[x.name,x.valueAsNumber]));
    if(!Object.keys(nilai).length)return kabar('Belum ada ukuran yang berubah.');
    btn.disabled=true;
    try{
      const j=await post('/ukuran',{nilai});
      sorot(null);
      if(j.jalan){ikut=true;kabar('Ukuran sedang diterapkan…')}
      else pesanAI(j);
    }catch(err){kabar(err.message)}finally{btn.disabled=false}
  };
}
function isiVersi(){
  const info=data.info?.[tampil], i=data.versi.indexOf(tampil);
  if(!$('l-file').hidden)syarat();
  $('riwayat').textContent=(tampil||'Versi')+' ⌄';
  $('keterangan').textContent=info ? [info.asal==='ai'?'Dari AI':'Dari panel',info.sumber?'skrip tersimpan':'model saja',info.step?'STEP tersedia':''].filter(Boolean).join(' · ') : 'Versi lama tanpa catatan.';
  $('versi').title=info?.teks||tampil||'';
  $('banding').disabled=i<1;
  $('pulih').disabled=i<0||tampil===data.versi.at(-1);
}
aksi($('pulih'),async()=>{
  const v=tampil;
  if(!confirm('Pulihkan '+v+' sebagai versi baru?'+(data.info?.[v]?.sumber?'':' Hanya model yang kembali, skrip tetap.')))return;
  const j=await post('/pulih',{versi:v});
  ikut=true;buka(null);
  kabar(j.sumber?'Model dan skrip dipulihkan.':'Hanya model yang kembali. Skripnya belum dipulihkan.');
  $('kabar').dataset.pulih=j.versi;
});
const asli=async v=>(await new GLTFLoader().loadAsync(dir+'versi/'+v+'.glb')).scene;
const warnaBeda={Baru:'#3584e2',Berubah:'#e87732',Hilang:'#ad61bc'};
let pembanding=0, bayang=null;
function tutupBeda(){
  pembanding++;
  if(bayang){
    bayang.removeFromParent();bayang.traverse(x=>{if(x.isMesh){x.geometry.dispose();x.material.dispose()}});
    bayang=null;
  }
  for(const p of part)tiap(p,x=>{
    if(x.userData.sebelum){x.material.dispose();x.material=x.userData.sebelum;delete x.userData.sebelum}
  });
  $('beda').hidden=true;$('banding').textContent='Lihat yang berubah';
}
function sama(a,b) {
  const meshes=o=>{const r=[];o.traverse(x=>{if(x.isMesh)r.push(x)});return r};
  const A=meshes(a),B=meshes(b);
  return A.length===B.length && A.every((x,i)=>{
    const y=B[i];
    if(!x.matrixWorld.equals(y.matrixWorld)||x.material.color?.getHex()!==y.material.color?.getHex())return false;
    for(const attr of ['position','index','color']){
      const u=attr==='index'?x.geometry.index:x.geometry.attributes[attr];
      const v=attr==='index'?y.geometry.index:y.geometry.attributes[attr];
      if(!u&&!v)continue;
      if(!u||!v||u.count!==v.count||u.itemSize!==v.itemSize)return false;
      for(let j=0;j<u.count;j++)for(let k=0;k<u.itemSize;k++)if(u.getComponent(j,k)!==v.getComponent(j,k))return false;
    }
    return true;
  });
}
aksi($('banding'),async()=>{
  if(!$('beda').hidden)return tutupBeda();
  const id=++pembanding, v=data.versi[data.versi.indexOf(tampil)-1];
  const [lama,sekarang]=await Promise.all([asli(v),asli(tampil)]);
  if(id!==pembanding)return;
  sorot(null);
  lama.updateMatrixWorld(true); sekarang.updateMatrixWorld(true);
  const sebelum=new Map(beriNama(objek(lama)).map(o=>[o.name,o]));
  const hasil=[];
  for(const o of beriNama(objek(sekarang))) {
    const old=sebelum.get(o.name);sebelum.delete(o.name);
    if(old&&sama(old,o))continue;
    const jenis=old?'Berubah':'Baru';
    hasil.push([jenis,o.name]);
    tiap(part.find(p=>p.nama===o.name),x=>{
      x.userData.sebelum=x.material;
      x.material=x.material.clone(); x.material.color.set(warnaBeda[jenis]);x.material.map=null;
      x.material.userData.sorot={value:0};
    });
  }
  bayang=new T.Group();bayang.position.copy(akar.userData.tengah).negate();
  for(const [key,o] of sebelum){
    hasil.push(['Hilang',key]);
    o.traverse(x=>{
      if(!x.isMesh)return;
      const h=new T.Mesh(x.geometry,new T.MeshBasicMaterial({color:warnaBeda.Hilang,transparent:true,opacity:.36,depthWrite:false,side:T.DoubleSide}));
      h.applyMatrix4(x.matrixWorld);bayang.add(h);
    });
  }
  akar.add(bayang);
  const box=$('beda');box.hidden=false;box.replaceChildren(hasil.length?'Dibanding '+v:'Tidak ada perubahan part.');
  for(const [jenis,n] of hasil){
    const row=document.createElement('p');row.style.setProperty('--warna',warnaBeda[jenis]);
    row.textContent=jenis+' · '+nama(n);box.append(row);
  }
  $('banding').textContent='Tutup perbandingan';
});

function syarat(){
  const step=data?.info?.[tampil]?.step;
  for(const btn of $('ekspor').children) btn.disabled=!tampil || (btn.textContent==='STEP'&&!step);
  $('syarat').textContent='STL dan 3MF dalam mm, Z ke atas. Part tersembunyi tidak ikut.'+
    (step?' STEP berisi model asli lengkap.':' STEP belum tersedia untuk versi ini.');
}
for(const btn of $('ekspor').children)aksi(btn,async()=>{
  const jenis=btn.textContent.toLowerCase(), v=tampil;
  let isi;
  $('finder').hidden=true;$('tersimpan').textContent='Menyiapkan '+btn.textContent+'…';
  try {
    if(jenis==='step'){
      const r=await fetch(dir+'versi/'+v+'.step');if(!r.ok)throw Error('File STEP tidak ditemukan.');
      isi=await r.arrayBuffer();
    } else {
      const g=await asli(v), daftar=beriNama(objek(g)).filter(o=>!sembunyi.has(o.name));
      if(!daftar.length)throw Error('Tampilkan setidaknya satu part.');
      isi=await ekspor(salin(g,1000,true,daftar),jenis);
    }
    const j=await post('/simpan',{nama:m.slice(0,70)+'-'+v+'.'+jenis,ke:'ekspor'},isi);
    $('tersimpan').textContent=j.nama;$('finder').hidden=false;
    aksi($('finder'),()=>post('/tunjuk',{nama:j.nama}));
  }catch(e){$('tersimpan').textContent=e.message}
});
async function studio(file){
  const v=tampil, p=pilih?.nama;
  buka(null);sorot(null);tutupMinta();bersihUkur();
  try{
    const {bukaStudio}=await import('./studio.js');
    await bukaStudio({file,v,p,asli,post,disimpan(j,teks){
      ikut=true;
      kabar(j.versi+' tersimpan.');
      if(!teks)return;
      const btn=document.createElement('button');btn.className='aksi-ai';btn.textContent='Minta AI samakan skripnya';
      $('kabar').append(btn);
      aksi(btn,async()=>{
        if(tampil!==j.versi){
          btn.textContent='Menunggu '+j.versi+'…';
          for(let i=0;i<60 && tampil!==j.versi;i++)await new Promise(r=>setTimeout(r,100));
          if(tampil!==j.versi){btn.textContent='Buka '+j.versi+' dan coba lagi';return}
        }
        pesanAI(await post('/ubah',{versi:j.versi,teks:('Samakan skrip dengan '+j.versi+'. '+teks).slice(0,2000),part:[],gambar:potret()}));
      });
    }});
  }catch(e){kabar(e.message)}
}
function mulaiEdit(){if(!tampil)return kabar('Tunggu model pertama.');studio()}
$('m-edit').onclick=mulaiEdit;
$('ambil').onclick=()=>$('berkas').click();
$('berkas').onchange=e=>{const file=e.target.files[0];if(file)studio(file);e.target.value=''};
addEventListener('dragover',e=>{e.preventDefault();if(halaman!=='editor')return;if(!$('studio').open)document.body.classList.add('seret')});
addEventListener('dragleave',e=>{if(!e.relatedTarget)document.body.classList.remove('seret')});
addEventListener('drop',e=>{e.preventDefault();if(halaman!=='editor')return;document.body.classList.remove('seret');const f=e.dataTransfer.files[0];if(f&&!$('studio').open)studio(f)});

// Modul tambahan memasang tampilannya sendiri ke wadah bersama.
const daftarMode = [
  {nama:'Editor', ikon:'M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10'},
  {nama:'Coba', ikon:'M9 3h6M10 3v6L4 19q-1 2 2 2h12q3 0 2-2L14 9V3M8 13h8', modul:'./coba/coba.js'},
  {nama:'Beban', ikon:'M12 2v11M8 9l4 4 4-4M3 17q9 5 18 0M3 21h18', modul:'./beban/beban.js'},
  {nama:'Rakit', ikon:'M14 4a6 6 0 0 0-7 7L2 16a3 3 0 0 0 5 5l6-6a6 6 0 0 0 7-7l-4 4-4-4z', modul:'./rakit.js', wadah:'rakit', status:'isi-rakit'}
];
let halaman='editor', aktif=null, giliran=0;
for(const item of daftarMode){
  const id=item.nama.toLowerCase(), btn=document.createElement('button');
  btn.id='ke-'+id;
  btn.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+item.ikon+'"/></svg>';
  btn.append(item.nama);
  btn.onclick=()=>{if(halaman!==id||(!aktif&&id!=='editor'))pindah(id)};
  $('ruang-mode').append(btn);
  item.id=id;item.btn=btn;
}
async function pindah(id){
  const editor=id==='editor', versi=tampil;
  if(!editor&&!versi)return kabar('Tunggu model pertama dulu.');
  const nomor=++giliran, item=daftarMode.find(x=>x.id===id);
  aktif?.tutup();aktif=null;
  halaman=id;
  if(!editor)buka(null);
  V.inert=!editor;
  document.body.classList.toggle('di-luar-editor',!editor);
  for(const x of daftarMode)x.btn.ariaPressed=x===item;
  R.setAnimationLoop(editor?gambarEditor:null);
  const umum=$('wadah-mode'),wadah=item.wadah?$(item.wadah):umum;
  umum.replaceChildren();umum.hidden=editor||wadah!==umum;
  $('rakit').hidden=wadah!==$('rakit');
  if(editor)return;
  wadah.ariaLabel=item.nama;
  const status=item.status?$(item.status):wadah;
  status.textContent='Menyiapkan '+item.nama+'…';
  try{
    const [mod,g]=await Promise.all([import(item.modul),asli(versi)]);
    // Klik lain atau model baru membatalkan hasil pemuatan yang terlambat.
    if(nomor!==giliran)return;
    beriNama(objek(g));
    status.replaceChildren();
    aktif=mod['buka'+item.nama]({wadah,model:salin(g),versi,terbaru:data.versi.at(-1),dir,m,post,diam,
      uji:window.uji,gambar:potret});
  }catch(e){
    if(nomor===giliran)status.textContent=item.nama+' belum bisa dibuka. '+e.message;
  }
}
pindah('editor');
cek();
if (new URLSearchParams(location.search).has('uji')) window.uji = { T, cam, C, layar, part: () => part, tembak, keMm, clip, skala: () => skala };
