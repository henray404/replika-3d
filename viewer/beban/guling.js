// Cek guling, hitungan tangan benda tegar di meja datar. mm, gram, N.
const g=9.80665e-3; // N per gram
export function selubung(P) { // selubung cembung 2D, berlawanan jarum jam
  P=[...P].sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
  const s=(o,a,b)=>(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]), separuh=Q=>{ const r=[]; for (const p of Q) { while (r.length>1&&s(r.at(-2),r.at(-1),p)<=1e-9) r.pop(); r.push(p) } r.pop(); return r };
  return [...separuh(P),...separuh(P.reverse())];
}
// benda: [{massa,pusat}], titik: semua titik sudut model [x,y,z], tinggi: tinggi dorongan (default puncak model)
export function guling(benda,titik,tinggi) {
  const m=benda.reduce((s,b)=>s+b.massa,0); if (!(m>0)) throw Error('Massanya nol.');
  const pusat=[0,1,2].map(k=>benda.reduce((s,b)=>s+b.massa*b.pusat[k],0)/m);
  let z=1/0, atas=-1/0; for (const p of titik) { if (p[2]<z) z=p[2]; if (p[2]>atas) atas=p[2] }
  const kaki=selubung(titik.filter(p=>p[2]<z+.15)); tinggi??=atas;
  if (kaki.length<3) return {massa:m,pusat,lantai:z,kaki,tinggi,stabil:false,pesan:'Model hanya menyentuh meja di satu titik atau garis.'};
  const sisi=kaki.map((a,i)=>{ const b=kaki[(i+1)%kaki.length], l=Math.hypot(b[0]-a[0],b[1]-a[1]), n=[(b[1]-a[1])/l,-(b[0]-a[0])/l]; return {a,b,n,jarak:(a[0]-pusat[0])*n[0]+(a[1]-pusat[1])*n[1]} });
  const lemah=sisi.reduce((x,y)=>y.jarak<x.jarak?y:x), d=lemah.jarak, h=tinggi-z;
  return {massa:m,pusat,lantai:z,kaki,tinggi,stabil:d>0,arah:lemah.n,sisi:lemah,jarak:d,
    gaya:d>0&&h>0?m*g*d/h:0,sudut:d>0?Math.atan2(d,pusat[2]-z)*180/Math.PI:0,gesek:d/h};
}
export function namaArah([x,y]) { const a=Math.round(Math.atan2(y,x)/(Math.PI/4)); return ['kanan','kanan belakang','belakang','kiri belakang','kiri','kiri depan','depan','kanan depan'][(a+8)%8] }
