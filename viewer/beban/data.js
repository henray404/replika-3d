// Membaca beban.json. Isinya tidak tepercaya: semua angka, teks, dan pola diperiksa di sini. Formatnya di FORMAT.md.
import {BAHAN,ISIAN} from './bahan.js';
export const ARAH={tekan:'Menekan permukaan',tarik:'Menarik permukaan',bawah:'Ke bawah',atas:'Ke atas',kiri:'Ke kiri',kanan:'Ke kanan',depan:'Ke depan',belakang:'Ke belakang'};
export const VEKTOR={bawah:[0,0,-1],atas:[0,0,1],kiri:[-1,0,0],kanan:[1,0,0],depan:[0,-1,0],belakang:[0,1,0]};
export const LAPISAN={rebah:'Rebah, sisi terlebar di bed',z:'Seperti posisi model',x:'Sisi kiri di bed',y:'Sisi depan di bed'};
export const NORMAL={z:[0,0,1],x:[1,0,0],y:[0,1,0]};
const salah=t=>{ throw Error(t) };
const objek=x=>x&&typeof x==='object'&&!Array.isArray(x)?x:salah('Isi skenario harus berupa objek.');
const teks=(s,d='')=>s===undefined?d:typeof s==='string'?s.slice(0,300):salah('Teks tidak valid.');
const angka=(x,lo,hi,d)=>x===undefined?d:Number.isFinite(x)&&x>=lo&&x<=hi?x:salah('Ada angka di luar batas yang wajar: '+String(x).slice(0,20)+'.');
const titik=a=>Array.isArray(a)&&a.length===3&&a.every(x=>Number.isFinite(x)&&Math.abs(x)<1e5)?[...a]:salah('Titik harus tiga angka dalam mm.');
const daftar=(a,maks)=>a===undefined?[]:Array.isArray(a)&&a.length<=maks?a:salah('Daftar tidak valid atau terlalu panjang.');
const pilih=(x,isi,d,apa)=>x===undefined?d:Object.hasOwn(isi,x)?x:salah(apa+' tidak dikenal: '+String(x).slice(0,30)+'.');
const pola=s=>{ if (typeof s!=='string'||!s||s.length>80) salah('Nama part tidak valid.'); try { return new RegExp(s) } catch { salah('Pola nama part tidak valid.') } };
const luas=x=>x.kotak!==undefined?{kotak:Array.isArray(x.kotak)&&x.kotak.length===2?x.kotak.map(titik):salah('Kotak harus dua titik.')}:x.muka===true?{}:{radius:angka(x.lebar,.2,1000,10)/2};
export function bacaBeban(j,part) {
  objek(j);
  const cari=s=>{ const r=pola(s); return part.find(n=>r.test(n))??salah('Part '+s.slice(0,40)+' tidak ada di model ini.') };
  const semua=daftar(j.skenario,30).map((x,i)=>{
    const jenis=pilih(objek(x).jenis,{beban:1,guling:1},'beban','Jenis uji'), umum={jenis,nama:teks(x.nama)||'Uji '+(i+1),catatan:teks(x.catatan),isian:+pilih(x.isian,ISIAN,100,'Isian')};
    if (jenis==='guling') return {...umum,tinggi:angka(x.tinggiDorong,-1e4,1e5),batasDorong:angka(x.dorongMinimal,0,1e6),batasSudut:angka(x.sudutMinimal,0,90),
      bahan:daftar(x.part,60).map(p=>[pola(objek(p).pola),pilih(p.bahan,BAHAN,'PLA','Bahan')]),benda:daftar(x.benda,20).map(b=>({nama:teks(objek(b).nama)||'Benda',gram:angka(b.gram,0,1e6,100),pusat:titik(b.pusat)}))};
    return {...umum,part:cari(x.part),bahan:pilih(x.bahan,BAHAN,'PLA','Bahan'),lapisan:Array.isArray(x.lapisan)?titik(x.lapisan):pilih(x.lapisan,LAPISAN,'rebah','Arah lapisan'),
      berat:x.beratSendiri===true,batas:angka(x.batasLendutan,.001,1e4,2),aman:angka(x.faktorAman,1,100,2),
      tumpuan:daftar(x.tumpuan,20).map((t,q)=>({nama:teks(objek(t).nama)||'Tumpuan '+(q+1),jenis:pilih(t.jenis,{jepit:1,tumpu:1},'jepit','Jenis tumpuan'),titik:titik(t.titik),...luas(t)})),
      gaya:daftar(x.gaya,40).map((t,q)=>({nama:teks(objek(t).nama)||'Gaya '+(q+1),titik:titik(t.titik),arah:Array.isArray(t.arah)?titik(t.arah).some(Boolean)?t.arah:salah('Arah gaya nol.'):pilih(t.arah,ARAH,'tekan','Arah gaya'),
        ...(t.kg!==undefined?{besar:angka(t.kg,0,1e6),unit:'kg'}:{besar:angka(t.N,0,1e7,10),unit:'N'}),...luas(t)}))};
  });
  if (!semua.length) salah('Belum ada skenario.');
  return semua;
}
