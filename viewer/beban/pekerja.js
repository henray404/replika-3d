// Worker: satu tugas sekaligus, faktor terakhir disimpan supaya ganti gaya tidak memecah ulang.
import {las,petak,tertipis,massa,jarakSegitiga} from './jala.js';
import {siapkan,hitung,mises,puncak,terberat,kulitHasil} from './pemecah.js';
import {rapat} from './bahan.js';
let jala, namaJala, faktor, kunciFaktor;
onmessage=({data:q})=>{
  const {id}=q, lapor=x=>{ if (x-kabar>.015) postMessage({id,progres:kabar=x}) }, mulai=performance.now();
  let kabar=-1;
  try {
    if (q.soup) { jala=null; faktor=null; kunciFaktor=''; jala=las(q.soup); namaJala=q.nama }
    if (namaJala!==q.nama) throw Error('Data part belum terkirim.');
    const {bahan,isian,faktorIsian:fi}=q, E=bahan.E*fi.E, batas=bahan.batas*fi.batas, k=JSON.stringify([bahan.nu,q.tumpuan,q.teliti]);
    if (k!==kunciFaktor) { faktor=null; kunciFaktor=''; faktor=siapkan(jala,{nu:bahan.nu,tumpu:q.tumpuan,kerjaMaks:q.teliti?1.4e10:3.2e9,isiMaks:q.teliti?4e7:2e7},x=>lapor(x*.55)); kunciFaktor=k }
    const P=faktor, rho=rapat(bahan,isian,massa(jala))*1e-9, H=hitung(P,{E,rho,gaya:q.gaya,gravitasi:q.berat?[0,0,-9806.65]:null}); lapor(.6);
    // rho dalam ton/mm³ dan gravitasi mm/s² memberi N
    const lapis=q.lapisan==='rebah'?tertipis(jala):Array.isArray(q.lapisan)?q.lapisan.map(x=>x/Math.hypot(...q.lapisan)):null, antar=lapis&&bahan.antar*fi.batas;
    const tarik=t=>lapis?t[0]*lapis[0]**2+t[1]*lapis[1]**2+t[2]*lapis[2]**2+2*(t[3]*lapis[0]*lapis[1]+t[4]*lapis[0]*lapis[2]+t[5]*lapis[1]*lapis[2]):0;
    const pakai=t=>Math.max(mises(t)/batas,antar?tarik(t)/antar:0);
    const K=kulitHasil(P,H), n=K.v.length/3, nilai=new Float32Array(n); let lendut=0, di=0, w={nilai:-1};
    for (let i=0;i<n;i++) {
      const t=K.tegangan.subarray(6*i,6*i+6), u=Math.hypot(K.geser[3*i],K.geser[3*i+1],K.geser[3*i+2]), x=pakai(t); nilai[i]=mises(t);
      if (u>lendut) { lendut=u; di=i } if (x>w.nilai) w={nilai:x,titik:[...K.v.subarray(3*i,3*i+3)],tegangan:[...t]};
    }
    const gambar={v:new Float32Array(K.v),t:K.t,geser:K.geser,nilai};
    const rinci=p=>{ const antarlapis=!!antar&&tarik(p.tegangan)/antar>mises(p.tegangan)/batas; return {titik:p.titik,mises:mises(p.tegangan),pakai:p.nilai,antarlapis,tegangan:antarlapis?tarik(p.tegangan):mises(p.tegangan),batas:antarlapis?antar:batas} };
    const dasar={lendut,titikLendut:[...K.v.subarray(3*di,3*di+3)],reaksi:H.reaksi,total:H.total,lepas:H.lepas,ringkas:P.ringkas,besarPart:jala.panjang};
    postMessage({id,awal:{...dasar,puncak:rinci(w)},gambar},[gambar.v.buffer,gambar.t.buffer,gambar.geser.buffer,gambar.nilai.buffer]);
    let p=puncak(P,H,w,pakai,x=>lapor(.65+.2*x)), tepi=null;
    // Puncak yang tidak mantap di tepi tumpuan atau tepi gaya itu buatan modelnya. Laporkan juga puncak di luar daerah itu.
    if (!p.mantap&&p.naik>0) {
      const r=P.ringkas.h/2, sup=[...P.petakTumpu,...H.petakGaya].map(({segitiga:s})=>({s,lo:[0,1,2].map(k=>s.reduce((m,x,i)=>i%3===k&&x<m?x:m,1/0)-r),hi:[0,1,2].map(k=>s.reduce((m,x,i)=>i%3===k&&x>m?x:m,-1/0)+r)}));
      const dekat=x=>sup.some(({s,lo,hi})=>{ if (x.some((v,k)=>v<lo[k]||v>hi[k])) return false; for (let i=0;i<s.length;i+=9) if (jarakSegitiga(x,s.subarray(i,i+3),s.subarray(i+3,i+6),s.subarray(i+6,i+9)).jarak<r) return true; return false });
      if (dekat(p.titik)) {
        const luar=(t,x,terbaik)=>{ const v=pakai(t); return v>Math.max(0,terbaik)&&!dekat(x)?v:-1 };
        const w2=terberat(P,H,luar,P.ringkas.h*.4);
        if (w2.titik) { tepi={...rinci(p),sedang:rinci({...p,nilai:p.sedang}).pakai,naik:p.naik,jarak:r}; const p2=puncak(P,H,w2,luar,x=>lapor(.85+.15*x)); p=p2.nilai>0?p2:{...w2,mantap:false,naik:0,sedang:w2.nilai} }
      }
    }
    postMessage({id,hasil:{...dasar,puncak:{...rinci(p),sedang:p.sedang,naik:p.naik,mantap:p.mantap},tepi,ms:performance.now()-mulai}});
  } catch (e) { postMessage({id,galat:e.message||String(e)}) }
};
