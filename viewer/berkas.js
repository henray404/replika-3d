import * as T from 'three';
import { GLTFLoader } from 'a/loaders/GLTFLoader.js';

// Tanpa normal yang ditentukan pembuat, setiap segitiga memakai normal mukanya.
// Pecah indeks bersama dulu agar sudut tajam tidak diinterpolasi.
export function normalMuka(geo) {
  if (geo.attributes.normal) return geo;
  const g=geo.index ? geo.toNonIndexed() : geo;
  g.computeVertexNormals();
  return g;
}

// Semua operasi file dan edit memakai ruang model, terpisah dari kamera, urai dan potong.
export function objek(g) {
  while (g.children.length === 1 && !g.children[0].isMesh && !g.children[0].name) g = g.children[0];
  return g.children.filter(o => o.getObjectByProperty('isMesh', true));
}
export function beriNama(parts) {
  const ada = new Set();
  parts.forEach((p,i) => {
    const dasar = T.PropertyBinding.sanitizeNodeName(p.name) || 'part_' + (i+1);
    let n = dasar, j = 1;
    while (ada.has(n)) n = dasar + '_' + ++j;
    ada.add(n); p.name = n;
  });
  return parts;
}
const putar = (s, arah) => new T.Matrix4().makeRotationX(arah*Math.PI/2).scale(new T.Vector3(s,s,s));
export function salin(g, faktor = 1000, yAtas = true, daftar = objek(g)) {
  g.updateMatrixWorld(true);
  const hasil = new T.Group(), mat = yAtas ? putar(faktor,1) : new T.Matrix4().makeScale(faktor,faktor,faktor);
  for (const o of daftar) {
    const part = new T.Group();
    part.name = o.name;
    o.traverse(x => {
      if (!x.isMesh) return;
      const geo = x.geometry.clone().applyMatrix4(mat.clone().multiply(x.matrixWorld));
      if (x.matrixWorld.determinant() < 0) {
        const idx = geo.index ? Array.from(geo.index.array) : Array.from({length:geo.attributes.position.count},(_,i)=>i);
        for(let i=0;i<idx.length;i+=3) [idx[i], idx[i+1]] = [idx[i+1],idx[i]];
        geo.setIndex(idx);
      }
      const mesh = new T.Mesh(normalMuka(geo),x.material);
      part.add(mesh);
    });
    if (part.children.length) hasil.add(part);
  }
  beriNama(hasil.children);
  return hasil;
}
export function cekModel(g) {
  let jumlah = 0;
  g.traverse(x => {
    if (!x.isMesh) return;
    const a=x.geometry.attributes.position, idx=x.geometry.index;
    if(!a || !(idx||a).count || (idx||a).count%3 || !a.array.every(Number.isFinite)
      || idx && !idx.array.every(i=>i<a.count)) throw Error('Titik atau segitiga rusak.');
    jumlah++;
  });
  const d = new T.Box3().setFromObject(g,true).getSize(new T.Vector3());
  if (!jumlah || !d.toArray().every(Number.isFinite) || !d.length()) throw Error('Tidak ada permukaan 3D yang bisa dibaca.');
  return d.toArray();
}
export async function glb(g, langkah=[]) {
  const {GLTFExporter} = await import('a/exporters/GLTFExporter.js');
  const root = new T.Scene();
  g.updateMatrixWorld(true);
  for (const part of g.children) {
    const group = new T.Group();
    group.name=part.name;
    part.traverse(x=>{
      if (!x.isMesh) return;
      const geo=x.geometry.clone().applyMatrix4(putar(.001,-1).multiply(x.matrixWorld));
      group.add(new T.Mesh(normalMuka(geo),x.material));
    });
    if (group.children.length===1) {
      const mesh=group.children[0]; mesh.name=part.name; root.add(mesh);
    } else root.add(group);
  }
  if (langkah.length) root.userData.langkah=langkah;
  cekModel(root);
  return new GLTFExporter().parseAsync(root,{binary:true,onlyVisible:false});
}

let occt;
async function bacaStep(bytes) {
  occt ||= new Promise((ok,gagal)=>{
    const script=document.createElement('script');
    const base='https://cdn.jsdelivr.net/npm/occt-import-js@0.0.23/dist/';
    script.src=base+'occt-import-js.js';
    script.onload=()=>window.occtimportjs({locateFile:path=>base+path}).then(ok,gagal);
    script.onerror=()=>gagal(Error('Pembaca STEP belum bisa dimuat.'));
    document.head.append(script);
  }).catch(e=>{occt=null;throw e});
  const data=(await occt).ReadStepFile(bytes,{linearUnit:'millimeter'});
  if(!data.success) throw Error('Struktur STEP tidak valid.');
  const g=new T.Group();
  for(const p of data.meshes) {
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(p.attributes.position.array,3));
    geo.setIndex(Array.from(p.index.array));
    const x=new T.Mesh(geo,new T.MeshStandardMaterial({color:new T.Color(...(p.color||[.45,.5,.58]))}));
    x.name=p.name||'';g.add(x);
  }
  return g;
}
export async function baca(bytes,ext) {
  let g=new T.Group(), faktor=1;
  const teks=()=>new TextDecoder().decode(bytes);
  if (ext==='glb') {
    const view=new DataView(bytes);
    if (view.getUint32(0,true)!==0x46546c67 || view.getUint32(8,true)!==bytes.byteLength) throw Error('Header GLB rusak.');
    const manager=new T.LoadingManager();
    manager.setURLModifier(url=>{if(!/^(blob:|data:)/.test(url))throw Error('GLB perlu menyertakan semua aset.');return url});
    g=(await new GLTFLoader(manager).parseAsync(bytes,'')).scene;
    faktor=1000;
  } else if(ext==='obj') {
    const {OBJLoader}=await import('a/loaders/OBJLoader.js');
    const t=teks();
    if(!/^\s*f\s+/m.test(t)) throw Error('OBJ tidak punya muka.');
    g=new OBJLoader().parse(t);
    // OBJ tanpa MTL atau warna verteks perlu kontras dengan latar terang.
    g.traverse(x=>{
      if(x.isMesh&&!x.geometry.attributes.color)
        for(const m of [].concat(x.material))m.color.set(0x9aa9bf);
    });
  } else if(ext==='stl') {
    const {STLLoader}=await import('a/loaders/STLLoader.js');
    if(bytes.byteLength<84 || (84+50*new DataView(bytes).getUint32(80,true)!==bytes.byteLength && !/^\s*solid/i.test(teks()))) throw Error('Data STL terpotong.');
    const geo=new STLLoader().parse(bytes);
    geo.computeVertexNormals();
    g.add(new T.Mesh(geo,new T.MeshStandardMaterial({color:0x9aa9bf})));
  } else if(ext==='3mf') {
    const [{ThreeMFLoader},{unzipSync,strFromU8}]=await Promise.all([import('a/loaders/3MFLoader.js'),import('a/libs/fflate.module.js')]);
    const zip=unzipSync(new Uint8Array(bytes),{filter:e=>/\.model$/i.test(e.name)&&e.originalSize<400000000});
    const file=Object.keys(zip).find(k=>/^3D\/[^/]+\.model$/i.test(k));
    if(!file) throw Error('Model dalam 3MF tidak ditemukan.');
    const xml=new DOMParser().parseFromString(strFromU8(zip[file]),'application/xml');
    const unit=xml.documentElement.getAttribute('unit')||'millimeter';
    faktor=({millimeter:1,meter:1000,inch:25.4,foot:304.8,micron:.001,centimeter:10})[unit];
    if(!faktor || xml.querySelector('parsererror')) throw Error('Isi 3MF tidak valid.');
    g=new ThreeMFLoader().parse(bytes);
  } else if(ext==='stp'||ext==='step') g=await bacaStep(new Uint8Array(bytes));
  else throw Error('Pilih STL, OBJ, 3MF, GLB atau STEP.');
  cekModel(g);
  const model=salin(g,faktor,ext==='glb',ext==='3mf'?g.children:objek(g));
  cekModel(model);
  return model;
}
const xml=s=>s.replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;');
async function tigaMF(g) {
  const {zipSync,strToU8}=await import('a/libs/fflate.module.js');
  let warna='',obj='',items='';
  g.updateMatrixWorld(true);
  g.children.forEach((p,i)=>{
    const id=i+2, titik=[], segitiga=[], map=new Map(), v=new T.Vector3();
    let color;
    p.traverse(x=>{
      if(!x.isMesh)return;
      color ||= (Array.isArray(x.material)?x.material[0]:x.material).color;
      const a=x.geometry.attributes.position, idx=x.geometry.index, lokal=[];
      for(let j=0;j<a.count;j++){
        v.fromBufferAttribute(a,j).applyMatrix4(x.matrixWorld);
        const k=v.toArray().join(',');
        if(!map.has(k)){map.set(k,titik.length);titik.push(`<vertex x="${v.x}" y="${v.y}" z="${v.z}"/>`)}
        lokal.push(map.get(k));
      }
      const at=j=>lokal[idx?idx.getX(j):j];
      for(let j=0;j<(idx||a).count;j+=3) segitiga.push(`<triangle v1="${at(j)}" v2="${at(j+1)}" v3="${at(j+2)}"/>`);
    });
    warna+=`<base name="${xml(p.name)}" displaycolor="#${color?.getHexString()||'AAAAAA'}"/>`;
    obj+=`<object id="${id}" type="model" name="${xml(p.name)}" pid="1" pindex="${i}"><mesh><vertices>${titik.join('')}</vertices><triangles>${segitiga.join('')}</triangles></mesh></object>`;
    items+=`<item objectid="${id}"/>`;
  });
  return zipSync({
    '[Content_Types].xml':strToU8('<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'),
    '_rels/.rels':strToU8('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'),
    '3D/3dmodel.model':strToU8(`<model unit="millimeter" xml:lang="id-ID" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources><basematerials id="1">${warna}</basematerials>${obj}</resources><build>${items}</build></model>`)
  },{level:3});
}
export async function ekspor(g,jenis) {
  cekModel(g);
  if(jenis==='3mf')return tigaMF(g);
  const {STLExporter}=await import('a/exporters/STLExporter.js');
  g.updateMatrixWorld(true);
  return new STLExporter().parse(g,{binary:true});
}
