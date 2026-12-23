import * as T from 'three';

// Di sini semua koordinat sudah dalam mm, Z ke atas (salin di berkas.js).
export function bacaPanduan(j) {
  if(!j||typeof j!=='object'||Array.isArray(j))throw Error('Format panduan harus berupa objek.');
  function daftar(a) {
    if(a===undefined)return [];
    if(!Array.isArray(a))throw Error('Daftar dalam panduan tidak valid.');
    return a;
  }
  const teks=(s='')=>{
    if(typeof s!=='string')throw Error('Judul atau catatan tidak valid.');
    return s;
  };
  const pola=s=>{
    if(!teks(s))throw Error('Pola nama kosong.');
    try{return new RegExp(s)}catch{throw Error('Pola nama part tidak valid.')}
  };
  function vektor(a=[0,0,0]){
    if(!Array.isArray(a)||a.length!==3||!a.every(Number.isFinite))throw Error('Periksa arah dan sudut putar.');
    return a;
  }
  const jumlah=n=>{
    if(n!==undefined&&(!Number.isSafeInteger(n)||n<1||n>10000))throw Error('Jumlah part tidak valid.');
    return n;
  };
  const catatan=x=>({judul:teks(x.judul),catatan:teks(x.catatan)});
  return {
    versi:teks(j.versi),sebelum:daftar(j.sebelum).map(catatan),alat:daftar(j.alat).map(teks),
    beli:daftar(j.beli).map(x=>({nama:teks(x.nama),jumlah:jumlah(x.jumlah)||1,catatan:teks(x.catatan)})),
    part:daftar(j.part).map(x=>{
      if(!['cetak','potong','beli'].includes(x.cara))throw Error('Cara membuat part tidak dikenal.');
      return {re:pola(x.pola),nama:teks(x.nama),cara:x.cara,jumlah:jumlah(x.jumlah),bahan:teks(x.bahan),
        putar:vektor(x.putar),catatan:teks(x.catatan)};
    }),
    langkah:daftar(j.langkah).map(x=>({...catatan(x),alat:daftar(x.alat).map(teks),
      dari:vektor(x.dari),pola:daftar(x.part).map(pola)}))
  };
}

export function segitiga(o,fn){
  o.updateWorldMatrix(true,true);
  o.traverse(m=>{
    if(!m.isMesh)return;
    const {index,attributes:{position:p}}=m.geometry;
    const titik=[new T.Vector3(),new T.Vector3(),new T.Vector3()];
    for(let i=0;i<(index||p).count;i+=3){
      for(let k=0;k<3;k++)titik[k].fromBufferAttribute(p,index?index.getX(i+k):i+k).applyMatrix4(m.matrixWorld);
      fn(...titik);
    }
  });
}

export function statistik(o){
  const u=new T.Vector3(),v=new T.Vector3();
  let isi=0,luas=0,bawah=0;
  segitiga(o,(a,b,c)=>{
    const n=u.subVectors(b,a).cross(v.subVectors(c,a));
    const panjang=n.length();
    luas+=panjang/2;
    isi+=a.dot(n)/6;
    if(n.z < -Math.SQRT1_2*panjang-1e-9 && Math.max(a.z,b.z,c.z)>.001)bawah+=panjang/2;
  });
  return {volume:Math.abs(isi),luas,bawah};
}
const massa={PLA:1.24,PETG:1.27,ABS:1.04,ASA:1.07,TPU:1.21,NYLON:1.14,PA:1.14,PC:1.2};
export function gram(p,dinding=3,lebar=.45,isian=15){
  const {volume,luas}=p.stat, [x,y,z]=p.uk;
  const tebal=dinding*lebar;
  // Koreksi pendekatan luas × tebal untuk pertemuan kulit di rusuk balok.
  const inti=[x,y,z].reduce((v,d)=>v*Math.max(0,d-2*tebal),1);
  const kulit=Math.min(volume,(x*y*z-inti)*luas/(2*(x*y+y*z+z*x)||1));
  const rapat=massa[p.bahan.toUpperCase().split(/[^A-Z0-9]/)[0]]??massa.PLA;
  return (kulit+(volume-kulit)*isian/100)*rapat/1000;
}
export function daftarPart(model,panduan){
  const kelompok=new Map();
  for(const o of model.children){
    const aturan=panduan.part.find(x=>x.re.test(o.name))||{nama:o.name.replaceAll('_',' '),cara:'cetak',putar:[0,0,0]};
    if(!kelompok.has(aturan))kelompok.set(aturan,[]);
    kelompok.get(aturan).push(o);
  }
  const semua=[];
  for(const [aturan,asal] of kelompok){
    const benda=asal.map(o=>{
      const objek=o.clone();
      objek.rotation.set(...aturan.putar.map(T.MathUtils.degToRad),'XYZ');
      const b=new T.Box3().setFromObject(objek,true);
      objek.position.sub(b.min);
      objek.updateMatrixWorld(true);
      const uk=b.getSize(new T.Vector3()).toArray();
      const bahan=aturan.bahan||(aturan.cara==='cetak'?'PLA':'');
      return {nama:aturan.nama||o.name,asal:o.name,bahan,objek,uk,stat:aturan.cara==='cetak'?statistik(objek):null};
    });
    const jumlah=aturan.jumlah||benda.length;
    semua.push({nama:aturan.nama||asal[0].name,cara:aturan.cara,catatan:aturan.catatan,
      jumlah,benda,centang:true,unit:Array.from({length:jumlah},(_,i)=>benda[i%benda.length])});
  }
  return semua;
}
export function tata(daftar,batas){
  const bed=[],lebih=[];
  const part=daftar.filter(x=>x.centang&&x.cara==='cetak').flatMap(x=>x.unit)
    .sort((a,b)=>b.uk[1]-a.uk[1]||b.uk[0]-a.uk[0]);
  const namaBaru=new Set();
  for(const p of part){
    const [w,h]=p.uk;
    const selisih=p.uk.map((x,i)=>x-batas[i]);
    if(selisih.some(d=>d>.0001)){if(!lebih.some(x=>x.p===p))lebih.push({p,selisih});continue}
    // Potong sisa ruang menjadi dua persegi panjang bebas, termasuk sela antarbenda.
    let target,idx=-1;
    for(const b of bed){
      idx=b.ruang.findIndex(r=>r.w+.0001>=w&&r.h+.0001>=h);
      if(idx!==-1){target=b;break}
    }
    if(!target){
      target={ruang:[{x:0,y:0,w:batas[0],h:batas[1]}],model:new T.Group(),part:[]};
      bed.push(target);idx=0;
    }
    const [r]=target.ruang.splice(idx,1);
    const kanan={x:r.x+w+5,y:r.y,w:r.w-w-5,h},atas={x:r.x,y:r.y+h+5,w:r.w,h:r.h-h-5};
    if(kanan.w>atas.h){kanan.h=r.h;atas.w=w}
    target.ruang.push(...[kanan,atas].filter(s=>s.w>0&&s.h>0));
    target.ruang.sort((a,b)=>a.w*a.h-b.w*b.h);
    const o=p.objek.clone();
    let i=1;
    while(namaBaru.has(o.name))o.name=p.asal+'_'+(++i);
    namaBaru.add(o.name);
    o.position.x+=r.x;o.position.y+=r.y;
    target.model.add(o);target.part.push(p);
  }
  for(const b of bed){
    const box=new T.Box3().setFromObject(b.model,true);
    const dx=(batas[0]-box.max.x)/2,dy=(batas[1]-box.max.y)/2;
    for(const o of b.model.children){o.position.x+=dx;o.position.y+=dy}
    b.model.updateMatrixWorld(true);
  }
  return {bed,lebih};
}
