import * as T from 'three';
import {OrbitControls} from 'a/controls/OrbitControls.js';
import {RoomEnvironment} from 'a/environments/RoomEnvironment.js';
import {las,petak,terdekat,massa} from './jala.js';
import {BAHAN,ISIAN,rapat} from './bahan.js';
import {guling,namaArah} from './guling.js';
import {bacaBeban,ARAH,VEKTOR,LAPISAN,NORMAL} from './data.js';

const KG=9.80665, SVG='http://www.w3.org/2000/svg';
const fmt=(x,n=3)=>x.toLocaleString('id',{maximumSignificantDigits:n}), rapi=x=>+x.toFixed(2), kira2=(x,min)=>x<min?'< '+fmt(min):'≈ '+fmt(x);
const nm=s=>s.replaceAll('_',' ');
function el(tag,isi={},...anak) { const e=document.createElement(tag); for (const [k,v] of Object.entries(isi)) k==='kelas'?e.className=v:k==='teks'?e.textContent=v:k in e?e[k]=v:e.setAttribute(k,v); e.append(...anak.filter(x=>x!=null)); return e }
const sv=(tag,a={})=>{ const e=document.createElementNS(SVG,tag); for (const k in a) e.setAttribute(k,a[k]); return e };
// Skala warna: biru gelap (kecil) ke merah (besar)
const WARNA=[[.13,.24,.55],[.1,.5,.75],[.25,.72,.6],[.93,.85,.33],[.93,.5,.16],[.75,.1,.1]];
const warna=x=>{ x=Math.max(0,Math.min(.9999,x))*(WARNA.length-1); const i=x|0, f=x-i; return WARNA[i].map((a,k)=>a+(WARNA[i+1][k]-a)*f) };
const GRADASI='linear-gradient(90deg,'+WARNA.map(c=>`rgb(${c.map(x=>Math.round(x*255))})`)+')';
const BATAS='Hanya satu part. Sambungan, benturan, dan kelelahan bahan tidak dihitung.';

export function bukaBeban({wadah,model,versi,dir,m,post,diam,uji,sumber='beban.json'}) {
  const akar=el('div',{kelas:'beban'}), panggung=el('div',{kelas:'bb-panggung'}), laci=el('aside',{kelas:'bb-laci'}), hasilEl=el('div',{kelas:'bb-hasil'}), aturEl=el('div'), tab=el('div',{kelas:'bb-skenario',role:'group',ariaLabel:'Skenario'}), alat=el('div',{kelas:'bb-alat'}), petunjuk=el('div',{kelas:'bb-petunjuk',hidden:true,role:'status'}), coret=sv('svg',{class:'bb-coret'}), lapis=el('div');
  hasilEl.setAttribute('aria-live','polite'); panggung.append(coret,lapis,tab,alat,petunjuk); laci.append(hasilEl,aturEl); akar.append(panggung,laci); wadah.append(akar);
  const nama=model.children.map(o=>o.name), objek=n=>model.children.find(o=>o.name===n);
  let daftar=[], aktif=0, terpilih=null, modeAlat='', tutup=false, info='', besarkan=true, jeda=false, tunda, adaFile=false;
  const sk=()=>daftar[aktif];

  // ---------- panggung ----------
  const R=new T.WebGLRenderer({antialias:true,alpha:true}), dunia=new T.Scene(), cam=new T.PerspectiveCamera(30,1,1,1e5), C=new OrbitControls(cam,R.domElement);
  R.toneMapping=T.ACESFilmicToneMapping; R.setPixelRatio(Math.min(2,devicePixelRatio)); panggung.prepend(R.domElement);
  const pm=new T.PMREMGenerator(R), ruang=new RoomEnvironment(), pantulan=pm.fromScene(ruang,.03); ruang.dispose(); pm.dispose();
  dunia.environment=pantulan.texture; dunia.environmentIntensity=.65; dunia.environmentRotation.x=Math.PI/2;
  const lampu=new T.DirectionalLight(0xffffff,2); lampu.position.set(-2,-2,4); dunia.add(lampu,model); cam.up.set(0,0,1); C.enableDamping=!diam;
  const kotak=new T.Box3().setFromObject(model,true), pusat=kotak.getCenter(new T.Vector3()), diag=kotak.getSize(new T.Vector3()).length()||1;
  const kisi=new T.GridHelper(diag*2.4,24,0xce7359,0xd4d4d4); kisi.rotation.x=Math.PI/2; kisi.position.set(pusat.x,pusat.y,kotak.min.z-diag*.002); kisi.material.transparent=true; kisi.material.opacity=.55; dunia.add(kisi);
  const hantu=new T.MeshStandardMaterial({color:0x8d9097,transparent:true,opacity:.13,depthWrite:false}), arsir=buatArsir(), hiasan=new T.Group(); dunia.add(hiasan);
  const asal=new Map(); model.traverse(x=>{ if (x.isMesh) asal.set(x,x.material) });
  let terbang=null, jala3D=null, dekat=false;
  function lihat(tujuan,jarak,arah) {
    const a=arah||cam.position.clone().sub(C.target).normalize(), p=tujuan.clone().addScaledVector(a,jarak);
    if (diam) { cam.position.copy(p); C.target.copy(tujuan) } else terbang={a:cam.position.clone(),b:p,c:C.target.clone(),d:tujuan.clone(),t:performance.now()};
  }
  const jauh=()=>diag/2/Math.sin(cam.fov*Math.PI/360)/Math.min(1,cam.aspect)*.95;
  function ukuran() { const w=panggung.clientWidth,h=panggung.clientHeight; if (!w||!h) return; R.setSize(w,h); cam.aspect=w/h; cam.updateProjectionMatrix() }
  const amati=new ResizeObserver(ukuran); amati.observe(panggung); ukuran();
  const ARAH_AWAL=new T.Vector3(-.75,-1,.55).normalize(); cam.position.copy(pusat).addScaledVector(ARAH_AWAL,jauh()); C.target.copy(pusat);
  function buatArsir() { const c=document.createElement('canvas'); c.width=c.height=32; const g=c.getContext('2d'); g.fillStyle='#ffffffd0'; g.fillRect(0,0,32,32); g.strokeStyle='#3b3b40'; g.lineWidth=6; for (const d of [-32,0,32]) { g.beginPath(); g.moveTo(d,32); g.lineTo(d+32,0); g.stroke() }
    const t=new T.CanvasTexture(c); t.wrapS=t.wrapT=T.RepeatWrapping; t.colorSpace=T.SRGBColorSpace; return new T.MeshBasicMaterial({map:t,transparent:true,side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:-4,polygonOffsetUnits:-4,toneMapped:false}) }

  // ---------- geometri part ----------
  const simpanSup=new Map(), simpanJala=new Map();
  function sup(n) { if (!simpanSup.has(n)) { const r=[], v=new T.Vector3(); const o=objek(n); o.updateWorldMatrix(true,true); o.traverse(x=>{ if (!x.isMesh) return; const p=x.geometry.attributes.position, i=x.geometry.index; for (let q=0;q<(i||p).count;q++) { v.fromBufferAttribute(p,i?i.getX(q):q).applyMatrix4(x.matrixWorld); r.push(v.x,v.y,v.z) } }); simpanSup.set(n,new Float64Array(r)) } return simpanSup.get(n) }
  function jala(n) { if (!simpanJala.has(n)) simpanJala.set(n,las(sup(n))); return simpanJala.get(n) }
  function vektor(s,g) {
    let a=g.arah; if (a==='tekan'||a==='tarik') { const n=terdekat(jala(s.part),g.titik).normal; a=n.map(x=>a==='tekan'?-x:x) } else if (typeof a==='string') a=VEKTOR[a];
    const l=Math.hypot(...a); return a.map(x=>x/l);
  }
  const newton=g=>g.besar*(g.unit==='kg'?KG:1);

  // ---------- hitungan ----------
  let pekerja=null, jalan=null, urut=0, dikirim='';
  const lengkap=s=>s.jenis==='beban'&&s.tumpuan.length&&(s.gaya.some(g=>g.besar>0)||s.berat);
  function tugas(s) {
    return {nama:s.part,teliti:!!s.teliti,bahan:BAHAN[s.bahan],isian:s.isian,faktorIsian:BAHAN[s.bahan].cetak?ISIAN[s.isian]:ISIAN[100],berat:s.berat,
      lapisan:BAHAN[s.bahan].cetak?NORMAL[s.lapisan]||s.lapisan:null,tumpuan:s.tumpuan.map(({titik,radius,kotak,jenis})=>({titik,radius,kotak,jenis})),
      gaya:s.gaya.filter(g=>g.besar>0).map(g=>({titik:g.titik,radius:g.radius,kotak:g.kotak,F:vektor(s,g).map(x=>x*newton(g))}))};
  }
  function hentikan() { pekerja?.terminate(); pekerja=null; dikirim=''; if (jalan) jalan.progres=null; jalan=null }
  function mulai(s) {
    if (jalan) hentikan();
    let q; try { q=tugas(s) } catch (e) { s.galat=e.message; return segar() }
    if (!pekerja) { pekerja=new Worker(new URL('./pekerja.js',import.meta.url),{type:'module'}); pekerja.onmessage=terima; pekerja.onerror=e=>{ e.preventDefault(); const x=jalan; hentikan(); if (x) { x.galat='Mesin hitung berhenti. Coba lagi, atau pakai part yang lebih sederhana.'; x.selesai=true } segar() } }
    s.id=++urut; s.kunci=JSON.stringify([q.nama,q]); s.progres=0; s.galat=''; s.selesai=false; s.hasil=null; jalan=s;
    if (dikirim!==s.part) { q.soup=sup(s.part).slice(); dikirim=s.part }
    pekerja.postMessage({...q,id:s.id},q.soup?[q.soup.buffer]:[]); segar();
  }
  function terima({data:d}) {
    const s=jalan; if (!s||d.id!==s.id||tutup) return;
    if (d.progres!==undefined) { s.progres=d.progres; const p=hasilEl.querySelector('progress'); if (p&&s===sk()) p.value=d.progres; return }
    if (d.awal) { s.awal=d.awal; s.gambar=d.gambar; if (s===sk()) { pasangHasil(); segar() } return }
    s.progres=null; s.selesai=true; jalan=null;
    if (d.galat) { s.galat=d.galat; s.awal=s.gambar=null; if (dikirim&&/belum terkirim/.test(d.galat)) dikirim=''; if (s===sk()) pasangHasil() } else s.hasil=d.hasil;
    segar(); berikut();
  }
  // Skenario lain dihitung bergantian sesudah yang sedang dibuka, supaya tanda merahnya muncul.
  function berikut() { if (jalan||jeda||tutup) return; const s=[sk(),...daftar].find(x=>x&&lengkap(x)&&!x.selesai&&!x.berhenti); if (s) mulai(s) }
  function berubah(gambarUlang=true) {
    const s=sk(); s.diubah=!!s.dariFile; s.selesai=false; s.galat=''; s.berhenti=false; jeda=false;
    if (jalan) hentikan();
    if (gambarUlang) { s.awal=s.gambar=s.hasil=null; pasangHasil() }
    segar(); clearTimeout(tunda); tunda=setTimeout(berikut,450);
  }
  // Tegangan yang tidak mantap di tepi jepitan tidak dipakai menilai; di sudut part tetap dipakai supaya aman.
  function nilai(s) {
    if (s.jenis==='guling') { const g=s.guling; if (!g) return {}; if (!g.stabil&&!s.dariFile) return {ragu:true}; return {gagal:!g.stabil||s.batasDorong!==undefined&&g.gaya<s.batasDorong||s.batasSudut!==undefined&&g.sudut<s.batasSudut} }
    const h=s.hasil||s.awal; if (!h) return {gagal:false,ragu:!!s.galat};
    const fa=1/Math.max(h.puncak.pakai,1e-9), lendut=h.lendut>s.batas, lemah=fa<s.aman; return {fa,lendut,lemah,gagal:!!s.hasil&&(lendut||lemah),ragu:!!s.hasil&&!h.puncak.mantap};
  }

  // ---------- gambar hasil ----------
  function pasangHasil() {
    if (jala3D) { jala3D.removeFromParent(); jala3D.geometry.dispose(); jala3D.material.dispose(); jala3D=null }
    hiasan.children.slice().forEach(x=>{ x.removeFromParent(); x.geometry.dispose(); if (x.material!==arsir) x.material.dispose() });
    const s=sk(); if (!s) return;
    const uji=s.jenis==='beban';
    model.children.forEach(o=>{ const ini=!uji||o.name===s.part; o.visible=!(uji&&ini&&s.gambar); o.traverse(x=>{ if (x.isMesh) x.material=ini?asal.get(x):hantu }) });
    if (uji&&s.gambar) {
      const g=new T.BufferGeometry(), {v,t,nilai:n}=s.gambar, maks=s.awal.puncak.mises||1, w=new Float32Array(v.length), c=new T.Color();
      for (let i=0;i<n.length;i++) { c.setRGB(...warna(n[i]/maks),T.SRGBColorSpace); w[3*i]=c.r; w[3*i+1]=c.g; w[3*i+2]=c.b }
      g.setAttribute('position',new T.BufferAttribute(v.slice(),3)); g.setAttribute('color',new T.BufferAttribute(w,3)); g.setIndex(new T.BufferAttribute(t,1));
      jala3D=new T.Mesh(g,new T.MeshStandardMaterial({vertexColors:true,flatShading:true,roughness:.75,toneMapped:false})); dunia.add(jala3D);
      const x=.07*s.awal.besarPart/Math.max(s.awal.lendut,1e-12), p=10**Math.floor(Math.log10(Math.max(x,1))); s.kali=x<1.5?1:Math.min(1000,Math.floor(x/p)*p); lengkung();
    }
    if (uji) for (const t of s.tumpuan) try {
      const a=petak(jala(s.part),t), P=[...a.segitiga], n=new T.Vector3(...a.normal), u=new T.Vector3(Math.abs(n.z)<.9?0:1,0,Math.abs(n.z)<.9?1:0).cross(n).normalize(), v=n.clone().cross(u), uv=[], q=new T.Vector3();
      for (let i=0;i<P.length;i+=3) { q.set(P[i],P[i+1],P[i+2]); uv.push(q.dot(u)/diag*45,q.dot(v)/diag*45) }
      const g=new T.BufferGeometry(); g.setAttribute('position',new T.Float32BufferAttribute(P,3)); g.setAttribute('uv',new T.Float32BufferAttribute(uv,2)); hiasan.add(new T.Mesh(g,arsir)); t.salah='';
    } catch (e) { t.salah=e.message }
    if (!uji&&s.guling?.kaki) {
      const g=s.guling, z=g.lantai+diag*.003, P=[...g.kaki,g.kaki[0]].map(p=>new T.Vector3(...p,z)); hiasan.add(new T.Line(new T.BufferGeometry().setFromPoints(P),new T.LineBasicMaterial({color:0x2a67c4})));
      const sisi=g.sisi; if (sisi) { const t=new T.Mesh(new T.CylinderGeometry(diag*.006,diag*.006,Math.hypot(sisi.b[0]-sisi.a[0],sisi.b[1]-sisi.a[1]),8),new T.MeshBasicMaterial({color:0xc62b1f})); t.position.set((sisi.a[0]+sisi.b[0])/2,(sisi.a[1]+sisi.b[1])/2,z); t.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),new T.Vector3(sisi.b[0]-sisi.a[0],sisi.b[1]-sisi.a[1],0).normalize()); hiasan.add(t) }
      const bola=new T.Mesh(new T.SphereGeometry(diag*.013),new T.MeshBasicMaterial({color:0x8a4b12,depthTest:false,transparent:true})); bola.position.set(...g.pusat); bola.renderOrder=5; hiasan.add(bola);
      hiasan.add(new T.Line(new T.BufferGeometry().setFromPoints([new T.Vector3(...g.pusat),new T.Vector3(g.pusat[0],g.pusat[1],z)]),new T.LineBasicMaterial({color:0x8a4b12,depthTest:false,transparent:true})));
    }
  }
  function lengkung() { const s=sk(); if (!jala3D||!s?.gambar) return; const {v,geser}=s.gambar, k=besarkan?s.kali:1, a=jala3D.geometry.attributes.position; for (let i=0;i<v.length;i++) a.array[i]=v[i]+k*geser[i]; a.needsUpdate=true; jala3D.geometry.computeBoundingSphere() }
  function geserDi(s,p) { // titik label ikut bentuk yang melentur
    if (!s.gambar) return p; s.dekat ||= new WeakMap(); let i=s.dekat.get(p); const {v,geser}=s.gambar;
    if (i===undefined||i.g!==s.gambar) { let b=1/0,q=0; for (let j=0;j<v.length;j+=3) { const d=(v[j]-p[0])**2+(v[j+1]-p[1])**2+(v[j+2]-p[2])**2; if (d<b) { b=d; q=j } } s.dekat.set(p,i={q,g:s.gambar}) }
    const k=besarkan?s.kali:1; return p.map((x,a)=>x+k*geser[i.q+a]);
  }

  // ---------- label dan panah ----------
  let tanda=[];
  function susunTanda() {
    coret.replaceChildren(); lapis.replaceChildren(); tanda=[]; const s=sk(); if (!s) return;
    const label=(teks,kelas,x)=>{ const b=el('button',{kelas:'bb-label '+kelas,teks,title:teks,ariaPressed:String(terpilih===x)}); b.onclick=()=>pilihItem(x); lapis.append(b); return b };
    const panah=(x,arah,titik,geserkan)=>{ const g=sv('g'); if (terpilih===x) g.dataset.aktif=''; for (const k of ['pegang','alas','batang']) g.append(sv('line',{class:k})); g.append(sv('path',{d:'M0 0L-7 -14L7 -14Z'})); if (geserkan) { const c=sv('circle',{r:10}); g.append(c,sv('path',{class:'naikturun',d:'M0 -6.5L3.5 -1.8H-3.5ZM0 6.5L3.5 1.8H-3.5Z'})); seret(g,c,x) } coret.append(g); return {g,arah,titik} };
    if (s.jenis==='beban') {
      for (const g of s.gaya) { let a; try { a=vektor(s,g) } catch { a=[0,0,-1] } let n=[0,0,1]; try { n=terdekat(jala(s.part),g.titik).normal } catch {} tanda.push({x:g,...panah(g,a,()=>geserDi(s,g.titik),true),keluar:a.reduce((t,v,k)=>t+v*n[k],0)>.3,label:label(g.nama+' '+fmt(g.besar)+' '+g.unit,'',g)}) }
      for (const t of s.tumpuan) { const tali=sv('line',{class:'tali'}); coret.append(tali); tanda.push({x:t,tali,titik:()=>geserDi(s,t.titik),label:label(t.nama+(t.jenis==='jepit'?' (dijepit)':' (bertumpu)'),'tumpuan',t)}) }
    } else {
      const g=s.guling; if (g?.arah) tanda.push({x:s,...panah(s,[...g.arah,0],()=>[pusat.x-g.arah[0]*(kotak.max.x-kotak.min.x)*.02,pusat.y,g.tinggi]),label:label('Dorong '+fmt(g.gaya,2)+' N','',s)});
      if (g) { const tali=sv('line',{class:'tali'}); coret.append(tali); tanda.push({x:g,tali,titik:()=>g.pusat,label:label('Pusat massa','pusat',g)}) }
      for (const b of s.benda) { const tali=sv('line',{class:'tali'}); coret.append(tali); tanda.push({x:b,tali,titik:()=>b.pusat,label:label(b.nama+' '+fmt(b.gram)+' g','tumpuan',b)}) }
    }
    for (const t of tanda) { t.w=t.label.offsetWidth; t.h=t.label.offsetHeight }
  }
  const layar=p=>{ const v=new T.Vector3(...p).project(cam); return [(v.x+1)/2*panggung.clientWidth,(1-v.y)/2*panggung.clientHeight] };
  function taruhTanda() {
    const W=panggung.clientWidth,H=panggung.clientHeight, atur=(l,a,b)=>{ l.setAttribute('x1',a[0]);l.setAttribute('y1',a[1]);l.setAttribute('x2',b[0]);l.setAttribute('y2',b[1]) }, isi=[];
    for (const t of tanda) {
      const p3=t.titik(), p=t.q=layar(p3); let x,y;
      if (t.g) {
        const q=layar(p3.map((v,k)=>v+t.arah[k]*diag*.1)), dx=q[0]-p[0],dy=q[1]-p[1], l=Math.hypot(dx,dy)||1, penuh=Math.hypot(...layar([0,1,2].map(k=>C.target.getComponent(k))).map((v,k)=>v-layar([0,1,2].map(i=>C.target.getComponent(i)+new T.Vector3().setFromMatrixColumn(cam.matrixWorld,0).getComponent(i)*diag*.1))[k]))||1;
        const L=Math.max(34,Math.min(1,l/penuh)*Math.min(82,H*.22)), d=[dx/l,dy/l], ujung=t.keluar?p.map((v,k)=>v+d[k]*L):p, pangkal=t.keluar?p:p.map((v,k)=>v-d[k]*L), pegang=t.keluar?p.map((v,k)=>v+d[k]*(L+13)):pangkal, leher=ujung.map((v,k)=>v-d[k]*11);
        const [a,b,c]=t.g.children; atur(a,pangkal,ujung); atur(b,pangkal,leher); atur(c,pangkal,leher); t.g.children[3].setAttribute('transform',`translate(${ujung}) rotate(${Math.atan2(d[1],d[0])*180/Math.PI-90})`);
        for (const e of [...t.g.children].slice(4)) e.setAttribute('transform',`translate(${pegang})`);
        [x,y]=pegang; const kanan=pegang[0]>=ujung[0]; x+=kanan?16:-16-t.w; y-=t.h/2; if (x<4||x+t.w>W-4||Math.abs(d[0])<.25&&(x<50||x+t.w>W-50)) { x=pegang[0]-t.w/2; y=pegang[1]+(pegang[1]>p[1]?14:-14-t.h) }
      } else { t.p=p; x=p[0]+(p[0]>W/2?22:-22-t.w); y=p[1]+16 }
      isi.push({t,x:Math.max(4,Math.min(W-t.w-4,x)),y});
    }
    isi.sort((a,b)=>a.y-b.y);
    for (let i=0;i<isi.length;i++) for (let j=0;j<i;j++) { const a=isi[i],b=isi[j]; if (a.x<b.x+b.t.w+3&&b.x<a.x+a.t.w+3&&a.y<b.y+b.t.h+3&&b.y<a.y+a.t.h+3) a.y=b.y+b.t.h+3 }
    for (const {t} of isi) { const p=t.p||t.q, luar=p[0]<-20||p[1]<-20||p[0]>W+20||p[1]>H+20; t.label.style.visibility=luar?'hidden':''; if (t.tali) t.tali.style.visibility=luar?'hidden':'' }
    for (const {t,x,y} of isi) { const v=Math.max(46,Math.min(H-t.h-54,y)); t.label.style.transform=`translate(${x}px,${v}px)`; if (t.tali) atur(t.tali,t.p,[x+(t.p[0]>x+t.w/2?t.w:0),v+t.h/2]) }
  }
  const sinar=new T.Raycaster();
  function tembak(e,n) { const r=R.domElement.getBoundingClientRect(); sinar.setFromCamera(new T.Vector2((e.clientX-r.left)/r.width*2-1,1-(e.clientY-r.top)/r.height*2),cam); const k=sinar.intersectObjects(n?[objek(n)]:model.children,true)[0]; return k&&k.point.toArray().map(rapi) }
  function seret(g,knop,x) { // batang panah: pindah di permukaan. Bulatan: ubah besar gaya.
    g.onpointerdown=e=>{
      e.preventDefault(); e.stopPropagation(); g.setPointerCapture(e.pointerId); const besar=e.target===knop, y=e.clientY, awal=x.besar; let ada=false; const s=sk();
      g.onpointermove=k=>{
        if (!ada&&Math.hypot(k.clientX-e.clientX,k.clientY-e.clientY)<4) return; ada=true;
        if (besar) { x.besar=+Math.max(0,awal*2**((y-k.clientY)/45)).toPrecision(2); const t=tanda.find(t=>t.x===x); t.label.textContent=x.nama+' '+fmt(x.besar)+' '+x.unit; t.w=t.label.offsetWidth }
        else { const p=tembak(k,s.part); if (p) { x.titik=p; const t=tanda.find(t=>t.x===x); t.arah=vektor(s,x); t.titik=()=>x.titik } }
      };
      g.onpointerup=g.onpointercancel=()=>{ g.onpointermove=g.onpointerup=g.onpointercancel=null; if (ada) { terpilih=x; berubah(!besar) } else pilihItem(x) };
    };
  }
  function pilihItem(x) { terpilih=terpilih===x?null:x; segar(); aturEl.querySelector('[data-aktif]')?.scrollIntoView({block:'nearest'}) }
  let turun=null;
  R.domElement.onpointerdown=e=>turun=[e.clientX,e.clientY];
  R.domElement.onpointerup=e=>{
    if (!turun||Math.hypot(e.clientX-turun[0],e.clientY-turun[1])>5||!modeAlat) return; const s=sk(), p=tembak(e,s.part);
    if (!p) return beritahu(s.part?'Klik di '+nm(s.part)+'.':'Klik di modelnya.');
    const lebar=Math.max(2,Math.min(15,rapi(diag*.06)));
    if (modeAlat==='gaya') s.gaya.push(terpilih={nama:'Gaya '+(s.gaya.length+1),titik:p,arah:'tekan',besar:10,unit:'N',radius:lebar/2});
    else if (modeAlat==='tumpuan') s.tumpuan.push(terpilih={nama:'Tumpuan '+(s.tumpuan.length+1),titik:p,jenis:'jepit',radius:Math.max(3,Math.round(diag*.05))});
    else s.benda.push(terpilih={nama:'Benda '+(s.benda.length+1),gram:100,pusat:p});
    setAlat(''); berubah();
  };
  function setAlat(x) { modeAlat=x; x?panggung.dataset.alat=x:delete panggung.dataset.alat; beritahu(x==='gaya'?'Klik tempat gayanya bekerja.':x==='tumpuan'?'Klik bagian yang ditahan.':x?'Klik tempat bendanya.':''); gambarAlat() }
  function beritahu(t) { petunjuk.textContent=t; petunjuk.hidden=!t }
  function gambarAlat() {
    const s=sk(), b=(k,t)=>{ const e=el('button',{teks:t,ariaPressed:String(modeAlat===k)}); e.onclick=()=>setAlat(modeAlat===k?'':k); return e }, awal=el('button',{teks:'Awal',title:'Posisi awal'}); awal.onclick=()=>lihat(pusat,jauh(),ARAH_AWAL);
    alat.replaceChildren(awal,...!s?[]:s.jenis==='beban'?[b('gaya','Tambah gaya'),b('tumpuan','Tambah tumpuan')]:[b('benda','Tambah benda')]);
  }
  const tekan=e=>{ if (e.key==='Escape'&&modeAlat) setAlat('') }; addEventListener('keydown',tekan);

  // ---------- laci ----------
  const dua=(a,b,kelas='')=>el('div',{kelas:'bb-dua '+kelas},a,b), kecil=t=>el('small',{teks:t}), tombol=(teks,fn,kelas='')=>{ const b=el('button',{teks,kelas,type:'button'}); b.onclick=fn; return b };
  const barisIsi=(t,e)=>el('label',{kelas:'bb-baris'},el('span',{teks:t}),e);
  function pilihan(isi,nilai,fn) { const e=el('select'); for (const [k,t] of isi) e.add(new Option(t,k)); e.value=nilai; e.onchange=()=>fn(e.value); return e }
  function angka(nilai,lo,hi,fn,kosong) { const e=el('input',{type:'number',min:lo,max:hi,step:'any',value:nilai??''}); e.onchange=()=>{ const x=e.valueAsNumber; if (kosong&&e.value==='') return fn(undefined); if (!Number.isFinite(x)||x<lo||x>hi) { e.value=nilai??''; return } fn(x) }; return e }
  function segar() { if (tutup) return; gambarTab(); gambarHasil(); gambarAtur(); susunTanda() }
  function gambarTab() {
    const geser=tab.scrollLeft;
    tab.replaceChildren(...daftar.map((s,i)=>{ const n=nilai(s), b=el('button',{ariaPressed:String(i===aktif)},n.gagal||n.ragu?el('i',{kelas:n.gagal?'':'ragu',title:n.gagal?'Tidak lolos':'Belum pasti',role:'img',ariaLabel:n.gagal?'Tidak lolos':'Belum pasti'}):null,el('span',{teks:s.nama}),s.diubah?kecil('diubah'):null); b.onclick=()=>buka(i); return b }));
    const t=tombol('+',()=>{ daftar.push(baru()); buka(daftar.length-1) }); t.title=t.ariaLabel='Uji baru'; tab.append(t); tab.scrollLeft=geser;
  }
  function buka(i) { if (dekat) { dekat=false; lihat(pusat,jauh(),ARAH_AWAL) } aktif=i; terpilih=null; info=''; setAlat(''); if (sk().jenis==='guling') hitungGuling(); pasangHasil(); segar(); tab.children[i]?.scrollIntoView({block:'nearest',inline:'nearest'}); clearTimeout(tunda); if (lengkap(sk())&&!sk().selesai&&jalan!==sk()) { if (jalan) hentikan(); berikut() } }
  function gambarHasil() {
    const s=sk(); hasilEl.replaceChildren(); if (!s) return;
    if (info) hasilEl.append(el('p',{kelas:'bb-info',teks:info}));
    if (s.jenis==='guling') return hasilGuling(s);
    const h=s.hasil||s.awal, n=nilai(s);
    if (s.progres!=null) hasilEl.append(el('progress',{max:1,value:s.progres,ariaLabel:'Menghitung'}),el('div',{kelas:'bb-aksi'},tombol('Batal',()=>{ hentikan(); s.berhenti=jeda=true; segar() })));
    if (s.galat) hasilEl.append(el('p',{kelas:'bb-salah',teks:s.galat}));
    if (!lengkap(s)) hasilEl.append(el('p',{teks:!s.tumpuan.length&&!s.gaya.length?'Tambah gaya dan tumpuan di '+nm(s.part)+' untuk mulai.':!s.tumpuan.length?'Belum ada tumpuan. Tambah bagian yang ditahan.':'Belum ada gaya.'}));
    else if (!s.selesai&&s.progres==null&&jeda) hasilEl.append(el('div',{kelas:'bb-aksi'},tombol('Hitung',()=>{ s.berhenti=jeda=false; mulai(s) },'biru')));
    if (!h) { if (!adaFile) hasilEl.append(minta()); return }
    const p=h.puncak, kira=()=>el('span',{kelas:'tanda',teks:'Perkiraan'}), lebih=n.fa>100;
    hasilEl.append(dua(el('b',{teks:'Lendutan '+kira2(h.lendut,.001)+' mm'}),kira(),n.lendut?'merah':''),dua(kecil('Geseran terbesar'),kecil('Batas '+fmt(s.batas)+' mm')),
      dua(el('b',{teks:'Faktor aman '+(lebih?'> 100':'≈ '+fmt(n.fa,2))}),kira(),n.lemah?'merah':''),dua(kecil('Batas bahan ÷ tegangan'),kecil('Minimal '+fmt(s.aman))));
    const isi=Math.min(1,p.pakai), pita=el('div',{kelas:'bb-pita'}), i=el('i'), b=el('b'); i.style.width=isi*100+'%'; i.style.background=GRADASI; b.style.left=`calc(${isi*100}% - 3px)`; pita.append(i,b);
    hasilEl.append(el('div',{kelas:'bb-aksi'},tombol('Jelaskan hasil ini',jelaskan,'biru')),dua(kecil(p.antarlapis?'Tarikan antarlapis':'Tegangan puncak'),kecil(p.antarlapis?'Batas antarlapis':'Batas bahan')),dua(el('span',{teks:kira2(p.tegangan,.01)+' MPa'}),el('span',{teks:fmt(p.batas)+' MPa'})),pita,
      el('div',{kelas:'bb-aksi'},tombol('Cari titik lemah',()=>{ const q=new T.Vector3(...geserDi(s,[...p.titik])), nn=new T.Vector3(...terdekat(jala(s.part),p.titik).normal), arah=nn.lerp(cam.position.clone().sub(C.target).normalize(),.35).normalize(); lihat(q,jauh()*.38,arah); dekat=true }),s.hasil&&!s.teliti?tombol('Lebih teliti',()=>{ s.teliti=true; s.selesai=false; jeda=s.berhenti=false; mulai(s) }):null));
    const cek=el('input',{type:'checkbox',checked:besarkan,role:'switch'}); cek.onchange=()=>{ besarkan=cek.checked; lengkung(); segar() };
    hasilEl.append(el('label',{kelas:'bb-besar'},el('span',{teks:'Besarkan lengkungan'}),el('output',{teks:'×'+fmt(s.kali)}),cek));
    if (s.hasil) {
      if (h.tepi) hasilEl.append(el('p',{kelas:'bb-info',teks:'Tepat di tepi tumpuan atau tepi gaya, tegangannya terus naik saat hitungan dirapatkan, jadi tidak bisa dipegang. Angka di atas diambil di luar '+fmt(h.tepi.jarak,2)+' mm dari tepi itu.'}));
      if (!p.mantap) hasilEl.append(el('p',{kelas:'bb-info',teks:'Tegangan puncaknya belum mantap: berubah '+fmt(Math.abs(p.naik)*100,2)+'% saat hitungan dirapatkan. Biasanya karena sudut tajam. Anggap angkanya kasar, atau bulatkan sudutnya.'}));
      if (h.lendut<1e-4) hasilEl.append(el('p',{kelas:'bb-info',teks:'Part hampir tidak bergerak. Mungkin gayanya jatuh tepat di bagian yang ditahan.'}));
      if (h.lepas) hasilEl.append(el('p',{teks:'Sebagian tumpuan terlepas karena part terangkat sedikit di sana.'}));
    }
    const m=BAHAN[s.bahan]; if (m.catatan) hasilEl.append(el('p',{teks:m.catatan}));
    if (h.lendut>.1*h.besarPart) hasilEl.append(el('p',{kelas:'bb-info',teks:'Lengkungannya terlalu besar untuk hitungan ini. Anggap part-nya tidak kuat.'}));
    if (s.catatan&&!s.diubah) hasilEl.append(el('p',{teks:s.catatan}));
    hasilEl.append(el('p',{teks:BATAS}));
  }
  function gambarAtur() {
    const s=sk(), pos=laci.scrollTop, terbuka=!!aturEl.querySelector('details')?.open; aturEl.replaceChildren(); if (!s) return;
    const ubah=(k,ulang=true)=>v=>{ s[k]=v; berubah(ulang) }, judul=t=>el('h3',{teks:t}), nm_=el('input',{type:'text',value:s.nama,maxLength:60}); nm_.onchange=()=>{ s.nama=nm_.value.trim()||s.nama; s.diubah=!!s.dariFile; segar() };
    const jenis=pilihan([['beban','Beban satu part'],['guling','Guling']],s.jenis,v=>{ daftar[aktif]={...baru(v),nama:s.nama,diubah:!!s.dariFile,dariFile:s.dariFile}; if (jalan===s) hentikan(); buka(aktif) });
    aturEl.append(judul('Uji'),barisIsi('Nama',nm_),barisIsi('Jenis',jenis));
    if (s.jenis==='guling') aturGuling(s,ubah,judul);
    else {
      const b=BAHAN[s.bahan];
      aturEl.append(barisIsi('Part',pilihan(nama.map(n=>[n,nm(n)]),s.part,v=>{ s.part=v; s.gaya=[]; s.tumpuan=[]; terpilih=null; berubah() })),barisIsi('Bahan',pilihan(Object.entries(BAHAN).map(([k,x])=>[k,x.nama]),s.bahan,ubah('bahan'))));
      if (b.cetak) aturEl.append(barisIsi('Arah cetak',pilihan([...Object.entries(LAPISAN),...Array.isArray(s.lapisan)?[['khusus','Dari file']]:[]],Array.isArray(s.lapisan)?'khusus':s.lapisan,ubah('lapisan'))),barisIsi('Isian',pilihan(Object.keys(ISIAN).reverse().map(k=>[k,k+'%'+(k==='20'?' (kira-kira)':'')]),s.isian,v=>{ s.isian=+v; berubah() })));
      aturEl.append(barisIsi('Batas lendutan (mm)',angka(s.batas,.001,1e4,v=>{ s.batas=v; s.diubah=!!s.dariFile; segar() })),barisIsi('Faktor aman minimal',angka(s.aman,1,100,v=>{ s.aman=v; s.diubah=!!s.dariFile; segar() })));
      const c=el('input',{type:'checkbox',checked:s.berat}); c.onchange=()=>{ s.berat=c.checked; berubah() }; aturEl.append(el('label',{kelas:'bb-centang'},c,'Hitung berat part sendiri'));
      const item=(x,larik,...isi)=>{ const k=el('header',{},el('span',{teks:x.nama}),tombol('×',()=>{ larik.splice(larik.indexOf(x),1); berubah() })); k.lastChild.ariaLabel='Hapus '+x.nama; const e=el('div',{kelas:'bb-item'},k,...isi,x.salah?el('p',{kelas:'bb-salah',teks:x.salah}):null); if (terpilih===x) e.dataset.aktif=''; return e };
      const lebar=x=>x.kotak?null:pilihan([['muka','Seluruh muka'],...[...new Set([3,6,10,15,30,60,rapi((x.radius||5)*2)])].sort((a,b)=>a-b).map(d=>[d,'Selebar '+fmt(d)+' mm'])],x.radius?rapi(x.radius*2):'muka',v=>{ if (v==='muka') delete x.radius; else x.radius=+v/2; berubah() });
      if (s.gaya.length) aturEl.append(judul('Gaya'),...s.gaya.map(g=>item(g,s.gaya,el('div',{kelas:'bb-isi'},angka(g.besar,0,1e7,v=>{ g.besar=v; berubah() }),pilihan([['N','N'],['kg','kg']],g.unit,v=>{ g.besar=+(g.besar*(v==='kg'?1/KG:KG)).toPrecision(3); g.unit=v; berubah() })),Object.assign(pilihan([...Object.entries(ARAH),...Array.isArray(g.arah)?[['khusus','Arah dari file']]:[]],Array.isArray(g.arah)?'khusus':g.arah,v=>{ g.arah=v; berubah() }),{ariaLabel:'Arah',style:'margin:5px 0'}),lebar(g))));
      if (s.tumpuan.length) aturEl.append(judul('Tumpuan'),...s.tumpuan.map(t=>item(t,s.tumpuan,Object.assign(pilihan([['jepit','Dijepit, tidak bisa bergerak'],['tumpu','Bertumpu, bisa bergeser dan terangkat']],t.jenis,v=>{ t.jenis=v; berubah() }),{ariaLabel:'Jenis tumpuan',style:'margin-bottom:5px'}),lebar(t))));
    }
    if (adaFile===false&&(s.hasil||s.jenis==='guling')) aturEl.append(minta());
    if (daftar.length>1) aturEl.append(el('div',{kelas:'bb-aksi'},tombol('Hapus uji ini',()=>{ if (jalan===s) hentikan(); daftar.splice(aktif,1); buka(Math.max(0,aktif-1)) })));
    if (terbuka) aturEl.querySelector('details')?.setAttribute('open',''); laci.scrollTop=pos;
  }

  // ---------- guling ----------
  const bahanPart=(s,n)=>s.pakai?.[n]||s.bahan.find(([r])=>r.test(n))?.[1]||'PLA';
  function hitungGuling() {
    const s=sk(), titik=[], benda=nama.map(n=>{ const j=jala(n), a=massa(j), b=BAHAN[bahanPart(s,n)]; for (let i=0;i<j.v.length;i+=3) titik.push([j.v[i],j.v[i+1],j.v[i+2]]); return {massa:Math.abs(a.volume)*rapat(b,s.isian,a)/1000,pusat:a.volume?a.pusat:j.lo} });
    s.massaModel=benda.reduce((t,b)=>t+b.massa,0);
    try { s.guling=guling([...benda,...s.benda.map(b=>({massa:b.gram,pusat:b.pusat}))],titik,s.tinggi); s.galat='' } catch (e) { s.guling=null; s.galat=e.message }
  }
  function hasilGuling(s) {
    const g=s.guling, tangan=()=>el('span',{kelas:'tanda',teks:'Hitungan tangan'});
    if (!g) return hasilEl.append(el('p',{kelas:'bb-salah',teks:s.galat||'Belum bisa dihitung.'}));
    if (!g.stabil) hasilEl.append(dua(el('b',{teks:'Terguling sendiri'}),tangan(),'merah'),el('p',{teks:g.pesan||'Pusat massanya di luar tumpuan, ke arah '+namaArah(g.arah)+'.'}));
    else {
      const a=s.batasDorong!==undefined&&g.gaya<s.batasDorong, b=s.batasSudut!==undefined&&g.sudut<s.batasSudut;
      hasilEl.append(dua(el('b',{teks:'Terguling di ≈ '+fmt(g.gaya,2)+' N'}),tangan(),a?'merah':''),dua(kecil('Dorongan ke '+namaArah(g.arah)+' di tinggi '+fmt(g.tinggi-g.lantai)+' mm'),kecil(s.batasDorong!==undefined?'Minimal '+fmt(s.batasDorong)+' N':fmt(g.gaya/KG*1000,2)+' g')),
        dua(el('b',{teks:'Miring sampai ≈ '+fmt(g.sudut,2)+'°'}),tangan(),b?'merah':''),dua(kecil('Setelah itu jatuh ke '+namaArah(g.arah)),kecil(s.batasSudut!==undefined?'Minimal '+fmt(s.batasSudut)+'°':'')));
    }
    hasilEl.append(el('p',{teks:'Massa '+fmt(g.massa)+' g: model '+fmt(s.massaModel)+' g'+s.benda.map(b=>', '+b.nama+' '+fmt(b.gram)+' g').join('')+'.'}),el('div',{kelas:'bb-aksi'},tombol('Jelaskan hasil ini',jelaskan,'biru')));
    if (g.stabil) hasilEl.append(el('p',{teks:'Kalau mejanya licin, model bergeser dulu sebelum terguling (gesekan di bawah '+fmt(g.gesek,2)+').'}));
    if (s.catatan&&!s.diubah) hasilEl.append(el('p',{teks:s.catatan}));
    hasilEl.append(el('p',{teks:'Perkiraan untuk benda kaku di meja rata, didorong pelan.'}));
  }
  function aturGuling(s,_,judul) {
    const ulang=()=>{ s.diubah=!!s.dariFile; hitungGuling(); pasangHasil(); segar() };
    aturEl.append(barisIsi('Tinggi dorong (mm)',angka(rapi(s.guling?s.guling.tinggi-s.guling.lantai:0),.1,1e5,v=>{ s.tinggi=v+s.guling.lantai; ulang() })),barisIsi('Isian cetakan',pilihan(Object.keys(ISIAN).reverse().map(k=>[k,k+'%']),s.isian,v=>{ s.isian=+v; ulang() })));
    if (s.benda.length) aturEl.append(judul('Benda tambahan'),...s.benda.map(b=>{
      const k=el('header',{},el('span',{teks:b.nama}),tombol('×',()=>{ s.benda.splice(s.benda.indexOf(b),1); ulang() })); k.lastChild.ariaLabel='Hapus '+b.nama;
      const e=el('div',{kelas:'bb-item'},k,barisIsi('Berat (gram)',angka(b.gram,0,1e6,v=>{ b.gram=v; ulang() })),el('div',{kelas:'bb-isi tiga'},...['X','Y','Z'].map((t,i)=>el('label',{},t+' (mm)',angka(b.pusat[i],-1e5,1e5,v=>{ b.pusat=b.pusat.with(i,v); ulang() }))))); if (terpilih===b) e.dataset.aktif=''; return e }));
    aturEl.append(el('details',{},el('summary',{teks:'Bahan tiap part'}),...nama.map(n=>barisIsi(nm(n),pilihan(Object.entries(BAHAN).map(([k,x])=>[k,x.nama]),bahanPart(s,n),v=>{ (s.pakai||={})[n]=v; ulang() })))));
  }

  // ---------- pesan ke AI ----------
  function potret() { R.render(dunia,cam); const D=R.domElement, k=Math.min(1,1400/D.width), c=document.createElement('canvas'); c.width=D.width*k; c.height=D.height*k; const g=c.getContext('2d'); g.fillStyle='#f6f6f6'; g.fillRect(0,0,c.width,c.height); g.drawImage(D,0,0,c.width,c.height); return c.toDataURL('image/png') }
  async function kirim(teks,part,b) {
    b.disabled=true;
    try { const j=await post('/ubah',{versi,teks:teks.slice(0,2000),part,gambar:potret()}); if (tutup) return;
      if (j.terkirim) info='Terkirim ke chat AI.'; else { info='Belum sampai ke AI. Pesannya bisa disalin.'; segar(); const s=tombol('Salin pesan',async()=>{ try { await navigator.clipboard.writeText(j.pesan); s.textContent='Disalin' } catch { s.textContent='Tidak bisa menyalin' } }); hasilEl.firstChild.append(document.createElement('br'),s); return }
    } catch (e) { info='Gagal mengirim. '+e.message }
    segar();
  }
  function jelaskan(e) {
    const s=sk(), t=x=>x.map(rapi).join(', '); let teks, part=[];
    if (s.jenis==='guling') { const g=s.guling; teks=`Jelaskan dengan sederhana hasil cek guling "${s.nama}". Jangan ubah model. Hitungan tangan: massa ${fmt(g.massa)} g, pusat massa ${t(g.pusat)} mm, `+(g.stabil?`terguling oleh dorongan ${fmt(g.gaya,2)} N ke ${namaArah(g.arah)} di tinggi ${fmt(g.tinggi-g.lantai)} mm, miring maksimum ${fmt(g.sudut,2)}°.`:'model terguling sendiri.') }
    else {
      const h=s.hasil||s.awal, p=h.puncak, n=nilai(s), b=BAHAN[s.bahan];
      teks=`Jelaskan dengan sederhana hasil uji beban "${s.nama}" pada part ${s.part}, lalu sarankan perbaikan kalau perlu. Jangan ubah model dulu. Ini perkiraan elemen hingga linear untuk satu part.\nBahan ${b.nama}${b.cetak?', isian '+s.isian+'%':''}. Gaya: ${s.gaya.map(g=>g.nama+' '+fmt(g.besar)+' '+g.unit+' arah '+t(vektor(s,g))+' di '+t(g.titik)).join('; ')||'berat sendiri'}. Tumpuan: ${s.tumpuan.map(x=>x.nama+' ('+(x.jenis==='jepit'?'dijepit':'bertumpu')+') di '+t(x.titik)).join('; ')}.\nLendutan ${fmt(h.lendut)} mm (batas ${fmt(s.batas)}). ${p.antarlapis?'Tarikan antarlapis':'Tegangan von Mises'} puncak ${fmt(p.tegangan)} MPa di ${t(p.titik)} mm, batas bahan ${fmt(p.batas)} MPa, faktor aman ${fmt(n.fa,2)} (minimal ${fmt(s.aman)}).${s.hasil&&!p.mantap?' Puncaknya belum mantap saat dirapatkan.':''}${h.tepi?' Tegangan di tepi tumpuan atau gaya tidak dipakai karena tidak konvergen.':''}`;
      part=[{nama:s.part,titik_mm:p.titik.map(rapi)}];
    }
    kirim(teks,part,e.currentTarget);
  }
  function minta() { return el('div',{kelas:'bb-aksi'},tombol('Minta AI siapkan ujinya',e=>kirim('Buatkan beban.json di folder proyek ini untuk '+versi+': beberapa skenario uji beban yang wajar untuk pemakaian model ini (part, bahan, tumpuan, gaya, batas lendutan, faktor aman minimal) dan satu cek guling. Formatnya ada di beban/FORMAT.md di folder panel. Jangan ubah model.',[],e.currentTarget),'biru')) }

  // ---------- mulai ----------
  function baru(jenis='beban') {
    if (jenis==='guling') return {jenis,nama:'Guling',isian:100,bahan:[],benda:[]};
    const isi=n=>{ const b=new T.Box3().setFromObject(objek(n),true).getSize(new T.Vector3()); return b.x*b.y*b.z }, part=sk()?.part||nama.reduce((a,b)=>isi(b)>isi(a)?b:a);
    return {jenis,nama:'Uji '+(daftar.filter(s=>s.jenis==='beban').length+1),part,bahan:'PLA',lapisan:'rebah',isian:100,berat:false,batas:2,aman:2,tumpuan:[],gaya:[]};
  }
  async function muat() {
    let j=null;
    try {
      if (sumber==='beban.json') { const l=await fetch(dir,{cache:'no-store'}).then(r=>r.text()); if (l.includes('Directory listing')&&!/href="beban\.json"/i.test(l)) return }
      const r=await fetch(new URL(sumber,new URL(dir,location.href)),{cache:'no-store'}); if (r.status===404) return; if (!r.ok) throw Error('file tidak bisa dibuka.');
      try { j=await r.json() } catch { throw Error('isinya bukan JSON yang benar.') }
      daftar=bacaBeban(j,nama).map(s=>({...s,dariFile:true})); adaFile=true;
    } catch (e) { daftar=[]; info='beban.json tidak bisa dipakai: '+e.message }
  }
  gambarAlat();
  if (nama.length) muat().finally(()=>{
    if (tutup) return;
    if (!daftar.length) daftar=[baru()];
    if (!daftar.some(s=>s.jenis==='guling')) daftar.push(baru('guling'));
    // Cek guling hanya hitungan ringan, jadi langsung dikerjakan semua untuk tanda merahnya
    const simpan=info; daftar.forEach((s,i)=>{ if (s.jenis==='guling') { aktif=i; hitungGuling() } }); aktif=0; buka(0); info=simpan; segar();
  }); else hasilEl.append(el('p',{teks:'Model ini belum punya part.'}));
  R.setAnimationLoop(t=>{
    if (terbang) { const f=Math.min(1,(t-terbang.t)/650), e=1-(1-f)**3; cam.position.lerpVectors(terbang.a,terbang.b,Math.max(0,e)); C.target.lerpVectors(terbang.c,terbang.d,Math.max(0,e)); if (f>=1) terbang=null }
    C.update(); const j=cam.position.distanceTo(pusat); cam.near=Math.max(.1,j-diag*3); cam.far=j+diag*4; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); R.render(dunia,cam); taruhTanda();
  });
  if (uji) uji.beban=()=>({daftar,aktif,sk:sk(),jalan,pekerja,nilai:sk()&&nilai(sk()),layar,cam,C,jala3D,R});
  return {tutup() {
    if (tutup) return; tutup=true; clearTimeout(tunda); hentikan(); R.setAnimationLoop(null); amati.disconnect(); C.dispose(); removeEventListener('keydown',tekan);
    jala3D?.geometry.dispose(); jala3D?.material.dispose(); hiasan.traverse(x=>{ x.geometry?.dispose(); if (x.material&&x.material!==arsir) x.material.dispose() });
    arsir.map.dispose(); arsir.dispose(); hantu.dispose(); kisi.geometry.dispose(); kisi.material.dispose(); pantulan.dispose();
    model.traverse(x=>{ if (x.isMesh) { x.geometry.dispose(); [].concat(asal.get(x)).forEach(b=>b.dispose()) } }); model.removeFromParent(); R.dispose(); R.forceContextLoss(); akar.remove(); if (uji) delete uji.beban;
  }};
}
