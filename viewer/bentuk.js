import { normalMuka } from './berkas.js';
import * as T from 'three';
import { Brush, Evaluator, SUBTRACTION, ADDITION } from 'three-bvh-csg';

// Kuas sedikit menembus bidang awal agar tidak ada dua muka berhimpitan.
export function kuas(bidang, bulat, lebar, panjang, dalam) {
  // Untuk potongan, perpanjang ujung luar saja supaya bibir lubang
  // terbuka juga pada muka triangulasi yang sedikit melengkung.
  const h=Math.abs(dalam), sisip=dalam<0 ? Math.min(.5,lebar*.08,h*.2) : Math.min(.01,h*.1);
  const g=bulat ? new T.CylinderGeometry(lebar/2,lebar/2,h+sisip,96).rotateX(Math.PI/2) :
    new T.BoxGeometry(lebar,panjang,h+sisip);
  const {pusat,x,y,n}=bidang;
  return g.applyMatrix4(new T.Matrix4().makeBasis(x,y,n).setPosition(
    pusat.clone().addScaledVector(n,Math.sign(dalam)*(h-sisip)/2)));
}
// UV dan normal dapat memisahkan indeks pada sambungan. Hitung pasangan
// tepi melalui posisi geometris, termasuk arah lilitan tiap segitiga.
function periksa(g, rapikan=false) {
  const p=g.attributes.position, indeks=g.index;
  const titik=new Map(), tepi=new Map(), id=new Uint32Array(p.count);
  for(let i=0;i<p.count;i++){
    const k=p.getX(i)+','+p.getY(i)+','+p.getZ(i);
    if(!titik.has(k))titik.set(k,titik.size);
    id[i]=titik.get(k);
  }
  const at=i=>id[indeks?indeks.getX(i):i];
  function hitung(a,b){
    const k=Math.min(a,b)*p.count+Math.max(a,b);
    const lama=tepi.get(k)||0;
    const arah=a<b?1:-1;
    tepi.set(k,!lama ? arah : lama===-arah ? 2 : 3);
  }
  let volume=0,rusak=0;
  const u=new T.Vector3(),v=new T.Vector3(),w=new T.Vector3();
  for(let i=0;i<(indeks||p).count;i+=3){
    const a=at(i),b=at(i+1),c=at(i+2);
    if(a===b||b===c||c===a){rusak++;continue}
    hitung(a,b);hitung(b,c);hitung(c,a);
    u.fromBufferAttribute(p,indeks?indeks.getX(i):i);
    v.fromBufferAttribute(p,indeks?indeks.getX(i+1):i+1);
    w.fromBufferAttribute(p,indeks?indeks.getX(i+2):i+2);
    volume+=u.dot(v.cross(w))/6;
  }
  let bocor=0;
  const ujung=new Set();
  for(const [k,n] of tepi)if(n!==2){
    bocor++;
    ujung.add(Math.floor(k/p.count));ujung.add(k%p.count);
  }
  // Persilangan dua segitiga dapat menghasilkan dua float berbeda di titik
  // geometris yang sama. Sentuh hanya ujung terbuka pada hasil, tanpa
  // menyatukan indeks UV/normal. Periksa ulang secara eksak sebelum dipakai.
  if(rapikan && bocor && !rusak){
    let besar=1;
    for(const x of p.array)besar=Math.max(besar,Math.abs(x));
    const kotak=new Map(),pasangan=new Map(),eps=besar*5e-7; // sekitar 4 langkah float32
    let berubah=false;
    for(let i=0;i<p.count;i++){
      if(!ujung.has(id[i]))continue;
      let q=pasangan.get(id[i]);
      if(!q){
        u.fromBufferAttribute(p,i);
        const x=Math.floor(u.x/eps),y=Math.floor(u.y/eps),z=Math.floor(u.z/eps);
        for(let a=x-1;a<=x+1&&!q;a++)for(let b=y-1;b<=y+1&&!q;b++)for(let c=z-1;c<=z+1&&!q;c++){
          const calon=kotak.get(a+','+b+','+c);
          if(calon&&calon.distanceToSquared(u)<=eps*eps)q=calon;
        }
        if(!q){q=u.clone();kotak.set(x+','+y+','+z,q)}
        else berubah=true;
        pasangan.set(id[i],q);
      }
      p.setXYZ(i,q.x,q.y,q.z);
    }
    if(berubah)return periksa(g);
  }
  return {bocor,rusak,volume:Math.abs(volume)};
}
function validasi(g,nama,rapikan=false) {
  const {bocor,rusak,volume}=periksa(g,rapikan);
  if(bocor||rusak||!Number.isFinite(volume)||!volume)
    throw Error(nama+' tidak rapat atau rusak ('+bocor+' tepi bermasalah, '+rusak+' segitiga rusak). Perubahan dibatalkan.');
  return volume;
}
export function bentuk(geo,alat,tambah) {
  const awal=validasi(geo,'Part asal');
  const a=new Brush(normalMuka(geo.clone())), b=new Brush(alat);
  a.updateMatrixWorld(); b.updateMatrixWorld();
  const evaluator=new Evaluator();
  evaluator.useGroups=false;
  evaluator.useCDTClipping=true;
  evaluator.attributes=['position','normal'];
  if(geo.attributes.uv)evaluator.attributes.push('uv');
  const hasil=evaluator.evaluate(a,b,tambah?ADDITION:SUBTRACTION);
  const g=hasil.geometry;
  if(!g.attributes.position.count || !g.attributes.position.array.every(Number.isFinite)) throw Error('Hasil kosong atau rusak. Coba kedalaman lain.');
  const akhir=validasi(g,'Hasil bentuk',true);
  if(tambah?akhir<=awal:akhir>=awal)throw Error('Volume tidak sesuai. Coba pilih muka datar lain.');
  g.computeBoundingBox();g.computeBoundingSphere();
  return g;
}
