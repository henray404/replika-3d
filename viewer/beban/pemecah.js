// Elemen hingga elastis linear 3D dengan sel terpotong: kisi heksahedron 20 titik (kuadratik) menutupi part,
// tetapi integral volumenya eksak di dalam permukaan aslinya, jadi part miring tidak jadi bertangga.
// Sistemnya dipecah langsung (Cholesky multifrontal). Satuan: mm, N, MPa. Alasannya ada di LAPORAN.md.
import {tepiTerbuka,massa,petak,haluskan,eigen,potong} from './jala.js';

function gauss(n) {
  const x=[], w=[];
  for (let i=0;i<n;i++) {
    let z=Math.cos(Math.PI*(i+.75)/(n+.5)), d;
    for (let s=0;s<50;s++) { let a=1,b=0; for (let k=1;k<=n;k++) [a,b]=[((2*k-1)*z*a-(k-1)*b)/k,a]; d=n*(z*a-b)/(z*z-1); const e=a/d; z-=e; if (Math.abs(e)<1e-16) break }
    x.push((1-z)/2); w.push(1/((1-z*z)*d*d));
  }
  return {x,w};
}
const G=Array.from({length:9},(_,n)=>n&&gauss(n)), Q=5, G5=G[Q];
// Polinom Lagrange di 5 titik Gauss, dan integralnya dari 0, sebagai koefisien pangkat.
const LAG=G5.x.map((xi,i)=>{ let c=[1]; G5.x.forEach((xj,j)=>{ if (j===i) return; const d=xi-xj, b=Array(c.length+1).fill(0); c.forEach((k,p)=>{b[p+1]+=k/d;b[p]-=k*xj/d}); c=b }); return c });
const INT=LAG.map(c=>[0,...c.map((k,p)=>k/(p+1))]);
const nilai=(c,x)=>{ let s=0; for (let i=c.length;i--;) s=s*x+c[i]; return s };

export const SIMPUL=[];
for (let k=0;k<3;k++) for (let j=0;j<3;j++) for (let i=0;i<3;i++) if ((i===1)+(j===1)+(k===1)<2) SIMPUL.push([i,j,k]);
function bentuk(x,y,z,N,D) {
  const r=2*x-1,s=2*y-1,t=2*z-1;
  for (let n=0;n<20;n++) {
    const a=SIMPUL[n][0]-1,b=SIMPUL[n][1]-1,c=SIMPUL[n][2]-1, A=1+r*a,B=1+s*b,C=1+t*c;
    if (a&&b&&c) {
      const u=r*a+s*b+t*c-2; N[n]=A*B*C*u/8;
      if (D) { D[3*n]=a*B*C*(u+A)/4; D[3*n+1]=b*A*C*(u+B)/4; D[3*n+2]=c*A*B*(u+C)/4 }
    } else if (!a) { const q=1-r*r; N[n]=q*B*C/4; if (D) { D[3*n]=-r*B*C; D[3*n+1]=q*b*C/2; D[3*n+2]=q*B*c/2 } }
    else if (!b) { const q=1-s*s; N[n]=q*A*C/4; if (D) { D[3*n]=q*a*C/2; D[3*n+1]=-s*A*C; D[3*n+2]=q*A*c/2 } }
    else { const q=1-t*t; N[n]=q*A*B/4; if (D) { D[3*n]=q*a*B/2; D[3*n+1]=q*A*b/2; D[3*n+2]=-t*A*B } }
  }
}
const PASANG=1890; // 210 pasang titik × blok 3×3
function kakuTitik(x,y,z,h,nu,bobot,K,o) {
  const N=new Float64Array(20), D=new Float64Array(60); bentuk(x,y,z,N,D);
  for (let i=0;i<60;i++) D[i]/=h[i%3];
  const la=nu/((1+nu)*(1-2*nu))*bobot, mu=bobot/(2*(1+nu));
  for (let i=0;i<20;i++) for (let j=i;j<20;j++) {
    const g=mu*(D[3*i]*D[3*j]+D[3*i+1]*D[3*j+1]+D[3*i+2]*D[3*j+2]);
    for (let a=0;a<3;a++) for (let b=0;b<3;b++) K[o++]+=la*D[3*i+a]*D[3*j+b]+mu*D[3*i+b]*D[3*j+a]+(a===b?g:0);
  }
}

// Belah segitiga menurut sel kisi, lalu panggil fn(sel ix,iy,iz, titik, bobot luas) di tiap titik Gauss.
function sapu(tri,kisi,pakai,fn) {
  const {n,o,h}=kisi, P=[]; for (let i=0;i<9;i++) P.push((tri[i]-o[i%3])/h[i%3]);
  const kecil=[0,1,2].map(k=>Math.min(P[k],P[k+3],P[k+6])), besar=[0,1,2].map(k=>Math.max(P[k],P[k+3],P[k+6]));
  // Ke arah x, sel ke-n menampung semua yang ada di kanan kisi (perlu untuk submodel).
  const lo=kecil.map(x=>Math.max(0,Math.floor(x))), hi=besar.map((x,k)=>Math.min(k?n[k]-1:n[k],Math.floor(x)));
  if (kecil[0]>=n[0]) lo[0]=hi[0]=n[0];
  const iris=(A,k,sel)=>{
    if (k<0) {
      for (let i=3;i+3<A.length;i+=3) {
        const e1=[A[i]-A[0],A[i+1]-A[1],A[i+2]-A[2]], e2=[A[i+3]-A[0],A[i+4]-A[1],A[i+5]-A[2]];
        const nx=e1[1]*e2[2]-e1[2]*e2[1], ny=e1[2]*e2[0]-e1[0]*e2[2], nz=e1[0]*e2[1]-e1[1]*e2[0];
        // luas nyata: normal kisi dikali balik ke mm
        const luas=Math.hypot(nx*h[1]*h[2],ny*h[0]*h[2],nz*h[0]*h[1]); if (!luas) continue;
        const d=Math.max(Math.hypot(...e1),Math.hypot(...e2)), g=G[pakai(d)];
        for (let a=0;a<g.x.length;a++) for (let b=0;b<g.x.length;b++) {
          const u=g.x[a], v=g.x[b]*(1-u), w=g.w[a]*g.w[b]*(1-u);
          fn(sel[0],sel[1],sel[2],A[0]+u*e1[0]+v*e2[0]-sel[0],A[1]+u*e1[1]+v*e2[1]-sel[1],A[2]+u*e1[2]+v*e2[2]-sel[2],w*nx,w*luas);
        }
      }
      return;
    }
    for (let i=lo[k];i<=hi[k];i++) {
      let B=A; if (kecil[k]<i) B=potong(B,k,i,1); if (besar[k]>i+1&&(k||i<n[0])) B=potong(B,k,i+1,-1);
      if (B.length>=9) { sel[k]=i; iris(B,k-1,sel) }
    }
  };
  iris(P,2,[0,0,0]);
}

export function buatKisi(j,h,kotak) {
  if (kotak) { const n=kotak.lo.map((x,k)=>Math.max(1,Math.round((kotak.hi[k]-x)/h))); return {n,o:kotak.lo,h:n.map((m,k)=>(kotak.hi[k]-kotak.lo[k])/m)} }
  const uk=[0,1,2].map(k=>j.hi[k]-j.lo[k]), n=uk.map(x=>Math.max(1,Math.ceil(x/h-.02))), e=j.panjang*1e-9;
  return {n,o:j.lo.map(x=>x-e),h:uk.map((x,k)=>(x+2*e)/n[k]),target:h};
}
// Bobot 5×5×5 tiap sel terpotong, eksak untuk polinom derajat 4 per sumbu. Dihitung lewat teorema divergensi
// ke arah x: setiap potongan permukaan menyumbang ke selnya sendiri dan ke semua sel di sebelah kirinya.
function bobotSel(j,kisi) {
  const {n}=kisi, total=n[0]*n[1]*n[2], kolom=new Float64Array(total*25), luar=new Float64Array(n[1]*n[2]*25), kulit=new Map();
  const la=new Float64Array(5),lb=new Float64Array(5),lc=new Float64Array(5), tri=new Float64Array(9);
  const pakai=d=>d>.45?8:d>.2?6:d>.07?4:3;
  for (let i=0;i<j.t.length;i+=3) {
    for (let k=0;k<3;k++) for (let q=0;q<3;q++) tri[3*k+q]=j.v[3*j.t[i+k]+q];
    sapu(tri,kisi,pakai,(ix,iy,iz,x,y,z,ax)=>{
      if (ix===n[0]) { if (ax) for (let p=0,o=25*(iy+n[1]*iz);p<5;p++) { const f=nilai(LAG[p],z)*ax; for (let r=0;r<5;r++) luar[o++]+=f*nilai(LAG[r],y) } return }
      const c=ix+n[0]*(iy+n[1]*iz); let W=kulit.get(c); if (!W) kulit.set(c,W=new Float64Array(125));
      if (!ax) return;
      for (let a=0;a<5;a++) { la[a]=nilai(INT[a],x)*ax; lb[a]=nilai(LAG[a],y); lc[a]=nilai(LAG[a],z) }
      for (let p=0,q=0,o=c*25;p<5;p++) for (let r=0;r<5;r++) {
        const f=lb[r]*lc[p]; kolom[o++]+=f*ax;
        W[q++]+=f*la[0]; W[q++]+=f*la[1]; W[q++]+=f*la[2]; W[q++]+=f*la[3]; W[q++]+=f*la[4];
      }
    });
  }
  const isi=new Float64Array(total); let aneh=0;
  const jml=new Float64Array(25);
  for (let iz=0;iz<n[2];iz++) for (let iy=0;iy<n[1];iy++) {
    jml.set(luar.subarray(25*(iy+n[1]*iz),25*(iy+n[1]*iz)+25));
    for (let ix=n[0]-1;ix>=0;ix--) {
      const c=ix+n[0]*(iy+n[1]*iz), W=kulit.get(c); let s=0;
      if (W) { for (let q=0;q<125;q++) s+=(W[q]+=jml[q/5|0]*G5.w[q%5]) } else for (let q=0;q<25;q++) s+=jml[q];
      isi[c]=s; if (s>1.001||s<-1e-3) aneh++;
      for (let q=0;q<25;q++) jml[q]+=kolom[25*c+q];
    }
  }
  if (aneh) throw Error('Permukaan part ini saling menembus, jadi isinya tidak jelas. Satukan dulu badannya.');
  return {kulit,isi};
}

const SISA=1e-5, BUANG=2e-4, HUKUM=300;
// Pohon pembelahan bersarang: tiap daun berisi beberapa sel, tiap cabang memuat titik yang dipakai bersama.
function pohon(sel,kisi,simpulSel,valensi) {
  const depan=[], cacah=new Int32Array(valensi.length);
  const pos=(c,k)=>k===0?c%kisi.n[0]:k===1?(c/kisi.n[0]|0)%kisi.n[1]:c/(kisi.n[0]*kisi.n[1])|0;
  let kerja=0, isi=0;
  (function bagi(S) {
    let anak=null;
    if (S.length>6) {
      let k=0, lebar=0, a0=0;
      for (let q=0;q<3;q++) { let a=1e9,b=-1; for (const s of S) { const p=pos(sel[s],q); if (p<a) a=p; if (p>b) b=p } if (b-a>lebar) { lebar=b-a; k=q; a0=a } }
      if (lebar) {
        const t=new Int32Array(lebar+1); for (const s of S) t[pos(sel[s],k)-a0]++;
        // Pilih bidang belah: penampang kecil, tetap seimbang
        let kiri=0, baik=1/0, x=0;
        for (let i=0;i<lebar;i++) { kiri+=t[i]; const f=kiri/S.length, biaya=Math.min(t[i],t[i+1])*(1+4*Math.abs(f-.5))+(Math.min(f,1-f)<.2?1e9*(.5-Math.min(f,1-f)):0)+Math.abs(f-.5)*.01; if (biaya<baik) { baik=biaya; x=i } }
        const A=[],B=[]; for (const s of S) (pos(sel[s],k)-a0<=x?A:B).push(s);
        anak=[bagi(A),bagi(B)];
      }
    }
    const simpul=[], jumlah=new Map(), tambah=(p,c)=>{ const v=jumlah.get(p); if (v===undefined) jumlah.set(p,c); else jumlah.set(p,v+c) };
    if (anak) for (const a of anak) depan[a].sisa.forEach((p,i)=>tambah(p,depan[a].cacah[i]));
    else for (const s of S) for (let q=0;q<20;q++) tambah(simpulSel[20*s+q],1);
    const habis=[], sisa=[], c2=[];
    for (const [p,c] of jumlah) c===valensi[p]?habis.push(p):(sisa.push(p),c2.push(c));
    const k=3*habis.length, m=k+3*sisa.length;
    for (let q=0;q<k;q++) kerja+=(m-q)*(m-q);
    isi+=k*m;
    depan.push({anak,sel:anak?null:S,habis,sisa,cacah:c2,k,m});
    return depan.length-1;
  })(sel.map((_,i)=>i));
  return {depan,kerja,isi,maks:Math.max(...depan.map(d=>d.m))};
}

function cholesky(F,m,k,batas) {
  const NB=32;
  for (let s=0;s<k;s+=NB) {
    const e=Math.min(s+NB,k);
    for (let j=s;j<e;j++) {
      const cj=j*m;
      for (let p=s;p<j;p++) { const cp=p*m, l=F[cp+j]; if (l) for (let i=j;i<m;i++) F[cj+i]-=l*F[cp+i] }
      const d=F[cj+j]; if (!(d>batas)) throw Error('Hitungan tidak stabil. Tambah jepitan, atau ganti ketelitiannya.');
      const r=1/Math.sqrt(d); for (let i=j;i<m;i++) F[cj+i]*=r;
    }
    for (let j=e;j<m;j++) {
      const cj=j*m; let p=s;
      for (;p+7<e;p+=8) {
        const a=p*m,b=a+m,c=b+m,d=c+m,q=d+m,r=q+m,t=r+m,u=t+m, A=F[a+j],B=F[b+j],C=F[c+j],D=F[d+j],Q_=F[q+j],R=F[r+j],T=F[t+j],U=F[u+j];
        for (let i=j;i<m;i++) F[cj+i]-=A*F[a+i]+B*F[b+i]+C*F[c+i]+D*F[d+i]+Q_*F[q+i]+R*F[r+i]+T*F[t+i]+U*F[u+i];
      }
      for (;p<e;p++) { const a=p*m, A=F[a+j]; for (let i=j;i<m;i++) F[cj+i]-=A*F[a+i] }
    }
  }
}

// Susun kisi, titik, dan pohon untuk ukuran sel h. Murah, jadi dipakai juga untuk menaksir biaya.
function susun(j,h,kotak) {
  const kisi=buatKisi(j,h,kotak), {n}=kisi;
  if (n[0]*n[1]*n[2]>4e5) return null;
  const {kulit,isi}=bobotSel(j,kisi), sel=[]; let buang=0;
  for (let c=0;c<isi.length;c++) if (isi[c]>BUANG) sel.push(c); else if (isi[c]>0) buang+=isi[c];
  const lx=2*n[0]+1, ly=2*n[1]+1, nomor=new Map(), simpulSel=new Int32Array(sel.length*20), letak=[];
  sel.forEach((c,s)=>{
    const ix=c%n[0], iy=(c/n[0]|0)%n[1], iz=c/(n[0]*n[1])|0;
    SIMPUL.forEach(([a,b,d],q)=>{ const g=2*ix+a+lx*(2*iy+b+ly*(2*iz+d)); let p=nomor.get(g); if (p===undefined) { nomor.set(g,p=nomor.size); letak.push(2*ix+a,2*iy+b,2*iz+d) } simpulSel[20*s+q]=p });
  });
  const valensi=new Int32Array(nomor.size); for (const p of simpulSel) valensi[p]++;
  return {kisi,kulit,isi,sel,simpulSel,letak,valensi,buang,ph:pohon(sel,kisi,simpulSel,valensi)};
}

// sub: {lo,hi,geser(p),kp,petak} menghitung kotak kecil saja, dengan geseran tepi kotak diambil dari model besar.
export function siapkan(j,{nu,tumpu=[],h,kerjaMaks=1/0,isiMaks=7e7,sub},lapor=()=>{}) {
  const mulai=performance.now(), terbuka=sub?0:tepiTerbuka(j);
  if (terbuka) throw Error('Part ini tidak rapat: ada '+terbuka+' tepi terbuka. Tutup lubang di permukaannya dulu.');
  if (!sub&&!tumpu.length) throw Error('Belum ada tumpuan. Tambah jepitan di bagian yang ditahan.');
  // Tanpa h: cari kerapatan yang ongkos pecahnya mendekati jatah. Penyusunan simboliknya murah.
  let S;
  if (h||sub) S=susun(j,h,sub);
  else {
    const {volume,luas}=massa(j), cukup=x=>x&&x.ph.kerja<=kerjaMaks&&x.ph.isi<=isiMaks;
    h=Math.max(Math.cbrt(volume/900),Math.sqrt(luas/2400));
    for (let i=0;i<7;i++) { const x=susun(j,h); if (cukup(x)&&(!S||x.ph.kerja>S.ph.kerja)) S=x; lapor(.02*i);
      const f=x?Math.max(x.ph.kerja/kerjaMaks,(x.ph.isi/isiMaks)**1.5):4; if (S&&(f>.45&&f<=1||i>2)) break; h*=Math.min(1.8,Math.max(.55,(f/.75)**(f>1?.22:.18))) }
  }
  if (!S) throw Error('Part ini terlalu rumit untuk dihitung di panel.');
  const {kisi,kulit,isi,sel,simpulSel,ph}=S, {n,o}=kisi, H=kisi.h, V=H[0]*H[1]*H[2], indeks=new Map(sel.map((c,s)=>[c,s]));
  lapor(.12);
  // Sel permukaan bisa jatuh di sel yang dibuang. Pakai sel aktif terdekat dan perpanjang polinomnya.
  const cariSel=(x,y,z)=>{
    const p=[x,y,z].map((v,k)=>Math.max(0,Math.min(n[k]-1,Math.floor(v)))), c=p[0]+n[0]*(p[1]+n[1]*p[2]); let s=indeks.get(c);
    if (s!==undefined) return s;
    let baik=1/0;
    for (let r=1;r<4&&baik===1/0;r++) for (let dz=-r;dz<=r;dz++) for (let dy=-r;dy<=r;dy++) for (let dx=-r;dx<=r;dx++) {
      const q=[p[0]+dx,p[1]+dy,p[2]+dz]; if (q.some((v,k)=>v<0||v>=n[k])) continue;
      const t=indeks.get(q[0]+n[0]*(q[1]+n[1]*q[2])); if (t===undefined) continue;
      const d=[x,y,z].reduce((a,v,k)=>a+Math.max(q[k]-v,0,v-q[k]-1)**2,0); if (d<baik) { baik=d; s=t }
    }
    if (s===undefined) throw Error('Ada permukaan yang terlalu tipis untuk ketelitian ini.');
    return s;
  };
  const pojok=s=>{ const c=sel[s]; return [c%n[0],(c/n[0]|0)%n[1],c/(n[0]*n[1])|0] };
  const NN=new Float64Array(20);
  // Integral permukaan: fn(sel, fungsi bentuk, luas) di semua titik sebuah petak
  const permukaan=(sup,fn)=>{ for (let i=0;i<sup.length;i+=9) sapu(sup.subarray(i,i+9),kisi,d=>d>.3?5:d>.1?3:2,(ix,iy,iz,x,y,z,_,luas)=>{
    if (ix===n[0]) return; const s=cariSel(ix+x,iy+y,iz+z), p=pojok(s); bentuk(ix+x-p[0],iy+y-p[1],iz+z-p[2],NN); fn(s,NN,luas,[o[0]+(ix+x)*H[0],o[1]+(iy+y)*H[1],o[2]+(iz+z)*H[2]]) }) };

  // Tumpuan sebagai pegas sangat kaku di petaknya. "tumpu" hanya menahan arah tegak lurus permukaan.
  const hm=Math.cbrt(V), kp=sub?sub.kp:HUKUM/hm, tambahan=new Map(), petakTumpu=[], R=Array.from({length:6},()=>Array(6).fill(0));
  const tengah=j.lo.map((x,k)=>(x+j.hi[k])/2), L=j.panjang/2;
  const kaku=p=>[0,1,2].map(k=>{const r=[0,0,0,0,0,0];r[k]=1;const a=(k+1)%3,b=(k+2)%3;r[3+b]=-(p[a]-tengah[a])/L;r[3+a]=(p[b]-tengah[b])/L;return r}); // u_k = t_k + (θ×r)_k
  const tambah=(s,N,k,C)=>{ let K=tambahan.get(s); if (!K) tambahan.set(s,K=new Float64Array(PASANG));
    for (let i=0,q=0;i<20;i++) for (let l=i;l<20;l++) { const f=k*N[i]*N[l]; for (let a=0;a<9;a++) K[q++]+=f*C[a] } };
  // jepit: semua arah. geser: arah tegak lurus saja, dua arah (untuk uji dan simetri). tumpu: seperti geser,
  // tapi menekan saja, tidak menarik, tidak menarik. Permukaannya dibagi jadi bantalan kecil (satu sel atau seperempatnya)
  // yang bisa lepas satu per satu di hitung().
  const bantalan=[];
  for (const t of sub?sub.petak:[]) permukaan(t.segitiga,(s,N,A)=>tambah(s,N,kp*A,t.C));
  const paksa=[];
  if (sub) {
    const {letak}=S, sudah=new Set(), besar=1e5*hm;
    sel.forEach((_,s)=>{ for (let i=0;i<20;i++) { const p=simpulSel[20*s+i]; if (sudah.has(p)) continue; sudah.add(p);
      const l=[letak[3*p],letak[3*p+1],letak[3*p+2]]; if (!l.some((v,k)=>v===0&&sub.lo[k]>j.lo[k]||v===2*n[k]&&sub.hi[k]<j.hi[k])) continue;
      let K=tambahan.get(s); if (!K) tambahan.set(s,K=new Float64Array(PASANG));
      let q=0; for (let a=0;a<i;a++) q+=9*(20-a); for (let a=0;a<9;a+=4) K[q+a]+=besar;
      paksa.push([p,sub.geser(l.map((v,k)=>o[k]+v/2*H[k])).map(v=>v*besar)]) } });
  }
  for (const t of tumpu) {
    const pt=petak(j,t), nn=pt.normal, rata=t.jenis==='tumpu', geser=rata||t.jenis==='geser', C=[], kotak=new Map(), pecah=pt.segitiga.length<9*4000&&t.radius&&t.radius<3*hm?2:1; let luas=0;
    for (let a=0;a<3;a++) for (let b=0;b<3;b++) C.push(geser?nn[a]*nn[b]:+(a===b));
    const kunci=(s,x)=>s+':'+x.map((v,k)=>Math.floor((v-o[k])/H[k]*pecah));
    permukaan(pt.segitiga,(s,N,A,x)=>{
      luas+=A;
      if (rata) { const c=kunci(s,x); let B=kotak.get(c); if (!B) kotak.set(c,B={s,N:new Float64Array(20),luas:0,n:nn,petak:petakTumpu.length}); B.luas+=A; for (let i=0;i<20;i++) B.N[i]+=A*N[i] }
      else tambah(s,N,kp*A,C);
      const r=kaku(x); for (let a=0;a<3;a++) for (let b=0;b<3;b++) if (C[3*a+b]) for (let u=0;u<6;u++) for (let v=0;v<6;v++) R[u][v]+=A*C[3*a+b]*r[a][u]*r[b][v];
    });
    for (const B of kotak.values()) { for (let i=0;i<20;i++) B.N[i]/=B.luas; tambah(B.s,B.N,kp*B.luas,C); bantalan.push(B) }
    petakTumpu.push({...pt,C,luas,rata,bantal:x=>kotak.get(kunci(cariSel(...x.map((v,k)=>(v-o[k])/H[k])),x))});
  }
  const lt=petakTumpu.reduce((s,p)=>s+p.luas,0), bebas=sub?[]:eigen(R.map(r=>r.map(x=>x/lt))).filter(e=>e.nilai<1e-7).map(e=>e.arah);
  const tahan=bebas.length?1e-7/(L*L):0; // pegas halus, hanya untuk arah yang memang tidak dibebani

  const Kq=new Float64Array(125*PASANG), penuh=new Float64Array(PASANG);
  for (let c=0,q=0;c<5;c++) for (let b=0;b<5;b++) for (let a=0;a<5;a++,q++) kakuTitik(G5.x[a],G5.x[b],G5.x[c],H,nu,V,Kq,q*PASANG);
  for (let q=0;q<125;q++) { const w=G5.w[q%5]*G5.w[(q/5|0)%5]*G5.w[q/25|0]; for (let i=0;i<PASANG;i++) penuh[i]+=w*Kq[q*PASANG+i] }
  const Ke=new Float64Array(PASANG);
  const matriks=s=>{
    const W=kulit.get(sel[s]);
    if (!W) Ke.set(penuh); else {
      for (let i=0;i<PASANG;i++) Ke[i]=SISA*penuh[i];
      for (let q=0;q<125;q+=5) {
        const a=W[q],b=W[q+1],c=W[q+2],d=W[q+3],e=W[q+4],A=q*PASANG,B=A+PASANG,C=B+PASANG,D=C+PASANG,E=D+PASANG;
        for (let i=0;i<PASANG;i++) Ke[i]+=a*Kq[A+i]+b*Kq[B+i]+c*Kq[C+i]+d*Kq[D+i]+e*Kq[E+i];
      }
    }
    const T=tambahan.get(s); if (T) for (let i=0;i<PASANG;i++) Ke[i]+=T[i];
    if (tahan) for (let i=0,q=0;i<20;i++) for (let l=i;l<20;l++,q+=9) if (l===i) for (let a=0;a<9;a+=4) Ke[q+a]+=tahan*V/20;
    return Ke;
  };
  const tempat=new Int32Array(S.valensi.length), blok=[]; let kerja=0;
  ph.depan.forEach((d,di)=>{
    const {m,k}=d, F=new Float64Array(m*m);
    d.habis.forEach((p,i)=>tempat[p]=3*i); d.sisa.forEach((p,i)=>tempat[p]=k+3*i);
    if (d.sel) for (const s of d.sel) {
      const K=matriks(s);
      for (let i=0,q=0;i<20;i++) { const pi=tempat[simpulSel[20*s+i]]; for (let l=i;l<20;l++,q+=9) {
        const pl=tempat[simpulSel[20*s+l]];
        for (let a=0;a<3;a++) for (let b=0;b<3;b++) { const r=pi+a, c=pl+b; if (l===i?r>=c:true) F[r>=c?c*m+r:r*m+c]+=K[q+3*a+b] }
      } }
    }
    if (d.anak) for (const a of d.anak) {
      const {sisa,k:ka,m:ma}=ph.depan[a], C=blok[a], peta=new Int32Array(ma-ka); blok[a]=null;
      sisa.forEach((p,i)=>{for(let q=0;q<3;q++)peta[3*i+q]=tempat[p]+q});
      const mc=ma-ka;
      for (let c=0;c<mc;c++) { const pc=peta[c]; for (let r=c;r<mc;r++) { const pr=peta[r]; F[pr>=pc?pc*m+pr:pr*m+pc]+=C[c*mc+r] } }
    }
    cholesky(F,m,k,1e-13);
    d.L=F.slice(0,k*m);
    const mc=m-k; if (mc) { const C=new Float64Array(mc*mc); for (let c=0;c<mc;c++) C.set(F.subarray((k+c)*m+k+c,(k+c)*m+m),c*mc+c); blok[di]=C }
    for (let q=0;q<k;q++) kerja+=(m-q)*(m-q);
    lapor(.15+.8*kerja/ph.kerja);
  });
  return {j,S,nu,kisi,V,pojok,cariSel,permukaan,petakTumpu,bantalan,paksa,tumpu,kolom:new Map(),bebas,tahan,tengah,L,kaku,kp,ringkas:{h:hm,sel:sel.length,dof:3*S.valensi.length,isi:ph.isi,kerja:ph.kerja,depan:ph.maks,waktu:performance.now()-mulai}};
}

// Substitusi maju lalu mundur
function pecahkan({S:{ph}},f) {
  const u=f.slice(), y=new Float64Array(ph.maks), nomor=ph.nomor||=ph.depan.map(d=>{const a=new Int32Array(d.m);[...d.habis,...d.sisa].forEach((p,i)=>{a[3*i]=3*p;a[3*i+1]=3*p+1;a[3*i+2]=3*p+2});return a});
  ph.depan.forEach((d,q)=>{ const {L,m,k}=d, id=nomor[q]; let ada=false; for (let i=0;i<m;i++) if (y[i]=u[id[i]]) ada||=i<k; if (!ada) return;
    for (let c=0;c<k;c++) { const x=y[c]/=L[c*m+c]; for (let r=c+1;r<m;r++) y[r]-=x*L[c*m+r] } for (let i=0;i<m;i++) u[id[i]]=y[i] });
  for (let q=ph.depan.length;q--;) { const {L,m,k}=ph.depan[q], id=nomor[q]; for (let i=0;i<m;i++) y[i]=u[id[i]];
    for (let c=k;c--;) { let x=y[c]; for (let r=c+1;r<m;r++) x-=L[c*m+r]*y[r]; y[c]=x/L[c*m+c] } for (let i=0;i<k;i++) u[id[i]]=y[i] }
  return u;
}
// Eliminasi Gauss dengan pivot; kolom terakhir ruas kanan
function selesaikan(A) {
  const n=A.length;
  for (let p=0;p<n;p++) { let b=p; for (let r=p;r<n;r++) if (Math.abs(A[r][p])>Math.abs(A[b][p])) b=r; [A[p],A[b]]=[A[b],A[p]];
    for (let r=p+1;r<n;r++) { const f=A[r][p]/A[p][p]; if (f) for (let c=p;c<=n;c++) A[r][c]-=f*A[p][c] } }
  const x=Array(n); for (let p=n;p--;) { let s=A[p][n]; for (let c=p+1;c<n;c++) s-=A[p][c]*x[c]; x[p]=s/A[p][p] } return x;
}

// Faktor dihitung untuk E=1, jadi ganti gaya, gravitasi, atau modulus tidak perlu memecah ulang.
export function hitung(P,{E,gaya=[],gravitasi=null,rho=0,tarikan}) {
  const {S,V,kaku,bebas,kisi,nu,L}=P, {sel,simpulSel,kulit,ph}=S, nd=3*S.valensi.length, f=new Float64Array(nd), H=kisi.h;
  const total=[0,0,0], kerjaBebas=bebas.map(()=>0); let besar=0;
  const N=new Float64Array(20), D=new Float64Array(60);
  const beban=(s,N,F,x)=>{
    for (let i=0;i<20;i++) { const p=3*simpulSel[20*s+i]; for (let a=0;a<3;a++) f[p+a]+=N[i]*F[a] }
    if (bebas.length) { const r=kaku(x); bebas.forEach((b,q)=>{for(let a=0;a<3;a++)for(let u=0;u<6;u++)kerjaBebas[q]+=F[a]*r[a][u]*b[u]}) }
  };
  P.paksa.forEach(([p,v])=>v.forEach((x,a)=>f[3*p+a]+=E*x));
  if (tarikan) for (const t of tarikan) P.permukaan(t.segitiga,(s,N,w,x)=>beban(s,N,(t.t.call?t.t(x):t.t).map(v=>v*w),x));
  const petakGaya=[];
  if (!tarikan) for (const g of gaya) {
    const pt=petak(P.j,g), titik=[]; let A=0;
    P.permukaan(pt.segitiga,(s,N,w,x)=>{ A+=w; titik.push([s,N.slice(),w,x]) });
    for (const [s,N,w,x] of titik) beban(s,N,g.F.map(v=>v*w/A),x);
    petakGaya.push({segitiga:pt.segitiga,t:g.F.map(v=>v/A)}); g.F.forEach((v,a)=>total[a]+=v); besar+=Math.hypot(...g.F);
  }
  if (gravitasi&&rho) {
    const b=gravitasi.map(g=>g*rho*V);
    sel.forEach((c,s)=>{ const W=kulit.get(c), p=P.pojok(s);
      for (let q=0;q<125;q++) {
        const x=G5.x[q%5],y=G5.x[(q/5|0)%5],z=G5.x[q/25|0], w=W?W[q]:G5.w[q%5]*G5.w[(q/5|0)%5]*G5.w[q/25|0]; bentuk(x,y,z,N);
        beban(s,N,b.map(v=>v*w),[p[0]+x,p[1]+y,p[2]+z].map((v,k)=>kisi.o[k]+v*H[k])); b.forEach((v,a)=>total[a]+=v*w);
      } });
    besar+=Math.hypot(...gravitasi)*rho*massa(P.j).volume;
  }
  if (!besar&&!tarikan) throw Error('Belum ada gaya. Tambah gaya atau nyalakan berat sendiri.');
  if (kerjaBebas.some(x=>Math.abs(x)>1e-3*besar)) throw Error('Part ini masih bisa bergeser atau berputar. Tambah jepitan, atau ubah tumpuan jadi dijepit.');
  const u=pecahkan(P,f), {bantalan,kp}=P, tekan=B=>{ let w=0; for (let i=0;i<20;i++) for (let a=0;a<3;a++) w+=B.N[i]*B.n[a]*u[3*simpulSel[20*B.s+i]+a]; return w };
  let lepas=[], lam=[];
  if (bantalan.length) {
    // Normal menunjuk keluar part: geser positif = menekan tumpuan. Yang negatif dilepas (koreksi Woodbury).
    const u0=u.slice(), kolom=q=>{ let c=P.kolom.get(q); if (!c) { const B=bantalan[q], r=new Float64Array(nd); for (let i=0;i<20;i++) for (let a=0;a<3;a++) r[3*simpulSel[20*B.s+i]+a]+=B.N[i]*B.n[a]; P.kolom.set(q,c=pecahkan(P,r)) } return c };
    let beres=false, dulu=new Set();
    for (let putaran=0;putaran<30&&!beres;putaran++) {
      const skala=besar/(kp*bantalan.reduce((s,b)=>s+b.luas,0)), w=bantalan.map(tekan), baru=[], set=new Set(lepas);
      w.forEach((x,q)=>{ if (set.has(q)?x<=0:x<-1e-6*skala) baru.push(q) });
      beres=baru.length===lepas.length&&baru.every(q=>set.has(q)); if (beres) break;
      const kunci=baru.join(); if (dulu.has(kunci)) { beres=true; break } dulu.add(kunci);
      if (baru.length===bantalan.length&&!P.petakTumpu.some(t=>!t.rata)) break;
      lepas=baru; const n=lepas.length, K=lepas.map(kolom), A=lepas.map((q,i)=>{ const B=bantalan[q], r=lepas.map((_,l)=>{ let s=0; for (let a=0;a<20;a++) for (let b=0;b<3;b++) s-=B.N[a]*B.n[b]*K[l][3*simpulSel[20*B.s+a]+b]; return s }); r[i]+=1/(kp*B.luas); u.set(u0); r.push(tekan(B)); return r });
      lam=selesaikan(A); u.set(u0); for (let l=0;l<n;l++) for (let i=0;i<nd;i++) u[i]+=lam[l]*K[l][i];
    }
    if (!beres) throw Error('Dengan gaya ini part terangkat dari tumpuannya. Tambah jepitan.');
  }
  for (let i=0;i<nd;i++) u[i]/=E;

  const reaksi=P.petakTumpu.map(()=>[0,0,0]), set=new Set(lepas);
  P.petakTumpu.forEach((t,q)=>{ if (!t.rata) P.permukaan(t.segitiga,(s,N,A)=>{ for (let i=0;i<20;i++) for (let a=0;a<3;a++) for (let b=0;b<3;b++) reaksi[q][a]-=E*kp*A*t.C[3*a+b]*N[i]*u[3*simpulSel[20*s+i]+b] }) });
  bantalan.forEach((B,q)=>{ if (!set.has(q)) { const w=E*kp*B.luas*tekan(B); for (let a=0;a<3;a++) reaksi[B.petak][a]-=w*B.n[a] } });
  if (bantalan.length&&Math.hypot(...total.map((x,a)=>x+reaksi.reduce((s,r)=>s+r[a],0)))>.01*besar) throw Error('Dengan gaya ini part terangkat dari tumpuannya. Tambah jepitan.');

  // Tegangan per titik sudut kisi: polinom linear yang paling pas dengan tegangan di sel sekitarnya
  const teg=new Float64Array(6), la=E*nu/((1+nu)*(1-2*nu)), mu=E/(2*(1+nu));
  const tegangan=(s,x,y,z)=>{
    bentuk(x,y,z,N,D); let a=0,b=0,c=0,d=0,e=0,g=0;
    for (let i=0;i<20;i++) { const p=3*simpulSel[20*s+i], X=D[3*i]/H[0],Y=D[3*i+1]/H[1],Z=D[3*i+2]/H[2], U=u[p],Vv=u[p+1],W=u[p+2]; a+=X*U; b+=Y*Vv; c+=Z*W; d+=Y*U+X*Vv; e+=Z*U+X*W; g+=Z*Vv+Y*W }
    const t=la*(a+b+c); teg[0]=t+2*mu*a; teg[1]=t+2*mu*b; teg[2]=t+2*mu*c; teg[3]=mu*d; teg[4]=mu*e; teg[5]=mu*g; return teg;
  };
  // Jumlah momen tiap sel terhadap pojoknya: polinom derajat dua, 10×10 dan 10×6
  const MS=160, mom=new Float64Array(sel.length*MS), p10=new Float64Array(10), isi10=(x,y,z)=>{ p10[0]=1;p10[1]=x;p10[2]=y;p10[3]=z;p10[4]=x*x;p10[5]=y*y;p10[6]=z*z;p10[7]=x*y;p10[8]=x*z;p10[9]=y*z };
  sel.forEach((c,s)=>{ const W=kulit.get(c), n1=W?5:2, g=G[n1];
    for (let q=0,o=s*MS;q<n1**3;q++) {
      const x=g.x[q%n1],y=g.x[(q/n1|0)%n1],z=g.x[q/(n1*n1)|0], w=W?W[q]:.125, t=tegangan(s,x,y,z); isi10(x,y,z);
      for (let a=0;a<10;a++) { const f=w*p10[a]; for (let b=0;b<10;b++) mom[o+10*a+b]+=f*p10[b]; for (let b=0;b<6;b++) mom[o+100+6*a+b]+=f*t[b] }
    } });
  // p(x+d) = T·p(x)
  const geser=new Map(), geserkan=(a,b,c)=>{ const k=a+','+b+','+c; let T=geser.get(k); if (!T) {
    T=Array.from({length:10},(_,i)=>{const r=Array(10).fill(0);r[i]=1;return r}); T[1][0]=a;T[2][0]=b;T[3][0]=c;T[4][0]=a*a;T[4][1]=2*a;T[5][0]=b*b;T[5][2]=2*b;T[6][0]=c*c;T[6][3]=2*c;
    T[7][0]=a*b;T[7][1]=b;T[7][2]=a;T[8][0]=a*c;T[8][1]=c;T[8][3]=a;T[9][0]=b*c;T[9][2]=c;T[9][3]=b; T=T.map(r=>r.flatMap((v,i)=>v?[[i,v]]:[])); geser.set(k,T) } return T };
  const [nx,ny,nz]=kisi.n, nomorSel=new Int32Array(nx*ny*nz).fill(-1); sel.forEach((c,s)=>nomorSel[c]=s);
  const pas=new Map(), cocokkan=(i,l,k)=>{
    const kunci=i+(nx+1)*(l+(ny+1)*k); let C=pas.get(kunci); if (C) return C;
    let A;
    for (let r=1;r<4;r++) {
      A=Array.from({length:10},()=>new Float64Array(16));
      for (let c=Math.max(0,k-r);c<Math.min(nz,k+r);c++) for (let b=Math.max(0,l-r);b<Math.min(ny,l+r);b++) for (let a=Math.max(0,i-r);a<Math.min(nx,i+r);a++) {
        const s=nomorSel[a+nx*(b+ny*c)]; if (s<0) continue;
        const o=s*MS, T=geserkan(a-i,b-l,c-k);
        for (let u=0;u<10;u++) for (const [x,f] of T[u]) {
          for (let v=0;v<10;v++) for (const [y,g] of T[v]) A[u][v]+=f*g*mom[o+10*x+y];
          for (let v=0;v<6;v++) A[u][10+v]+=f*mom[o+100+6*x+v];
        }
      }
      if (A[0][0]>.15) break;
    }
    for (let q=1;q<10;q++) A[q][q]+=(q<4?1e-5:2e-3)*A[0][0];
    for (let p=0;p<10;p++) { const d=1/A[p][p]; for (let r=0;r<10;r++) if (r!==p) { const f=A[r][p]*d; if (f) for (let q=p;q<16;q++) A[r][q]-=f*A[p][q] } }
    C=new Float64Array(60); for (let p=0;p<10;p++) for (let q=0;q<6;q++) C[6*p+q]=A[p][10+q]/A[p][p];
    pas.set(kunci,C); return C;
  };
  const di=(p,geserSaja)=>{
    const g=p.map((x,k)=>(x-kisi.o[k])/H[k]), s=P.cariSel(...g), c=P.pojok(s), w=g.map((x,k)=>Math.max(0,Math.min(1,x-c[k]))), t=[0,0,0,0,0,0], d=[0,0,0];
    if (!geserSaja) for (let q=0;q<8;q++) {
      const a=q&1,b=q>>1&1,e=q>>2, f=(a?w[0]:1-w[0])*(b?w[1]:1-w[1])*(e?w[2]:1-w[2]); if (!f) continue;
      const C=cocokkan(c[0]+a,c[1]+b,c[2]+e); isi10(g[0]-c[0]-a,g[1]-c[1]-b,g[2]-c[2]-e);
      for (let m=0;m<10;m++) for (let r=0;r<6;r++) t[r]+=f*p10[m]*C[6*m+r];
    }
    bentuk(g[0]-c[0],g[1]-c[1],g[2]-c[2],N); for (let i=0;i<20;i++) for (let a=0;a<3;a++) d[a]+=N[i]*u[3*simpulSel[20*s+i]+a];
    return {geser:d,tegangan:t};
  };
  // Tekanan tumpuan satu arah ikut jadi beban tetap di submodel: bagian yang lepas tidak menekan.
  const nol=[0,0,0], isiTekan=new Map(bantalan.map((B,q)=>[B,set.has(q)?nol:B.n.map(x=>-E*kp*tekan(B)*x)]));
  const tekanan=P.petakTumpu.filter(t=>t.rata).map(t=>({segitiga:t.segitiga,t:x=>isiTekan.get(t.bantal(x))||nol}));
  return {di,u,reaksi,total,besar,lepas:lepas.length,petakGaya,tekanan,beban:{E,gravitasi,rho}};
}
export const mises=t=>Math.sqrt(Math.max(0,((t[0]-t[1])**2+(t[1]-t[2])**2+(t[2]-t[0])**2)/2+3*(t[3]**2+t[4]**2+t[5]**2)));

// Titik terberat di permukaan dalam kotak (atau seluruh part). ukur(tegangan,titik,terbaik) menentukan apa yang dibandingkan.
function terberat(P,H,ukur,jarak,lo=P.j.lo,hi=P.j.hi) {
  const {v,t}=P.j, soup=[]; let r={nilai:-1};
  for (let i=0;i<t.length;i+=3) {
    let A=[]; for (let k=0;k<3;k++) A.push(v[3*t[i+k]],v[3*t[i+k]+1],v[3*t[i+k]+2]);
    for (let k=0;k<3&&A.length;k++) { A=potong(A,k,lo[k]-1e-9,1); if (A.length) A=potong(A,k,hi[k]+1e-9,-1) }
    for (let q=3;q+3<A.length;q+=3) soup.push(A[0],A[1],A[2],...A.slice(q,q+6));
  }
  const g=haluskan({v:soup,t:Uint32Array.from({length:soup.length/3},(_,i)=>i)},jarak);
  for (let i=0;i<g.v.length;i+=3) { const p=[g.v[i],g.v[i+1],g.v[i+2]], h=H.di(p), x=ukur(h.tegangan,p,r.nilai); if (x>r.nilai) r={nilai:x,titik:p,tegangan:h.tegangan} }
  return r;
}
// Hitung ulang sekitar titik terberat dengan sel h/2 lalu h/4. Kalau yang kedua masih naik, puncaknya belum bisa dipegang.
export function puncak(P,H,awal,ukur=mises,lapor=()=>{}) {
  const {E,gravitasi,rho}=H.beban, h0=P.ringkas.h, hasil=[awal]; let A=P, B=H;
  for (const [q,f] of [2,4].entries()) {
    const c=hasil.at(-1).titik, h=h0/f, r=5*h, lo=[], hi=[];
    c.forEach((x,k)=>{ const a=P.j.lo[k]-h*1e-3, b=P.j.hi[k]+h*1e-3; lo.push(x-r<a+h?a:x-r); hi.push(x+r>b-h?b:x+r) });
    const Y=B, S=siapkan(P.j,{nu:P.nu,h,sub:{lo,hi,geser:p=>Y.di(p,true).geser,kp:P.kp,petak:P.petakTumpu.filter(t=>!t.rata)}});
    const tarikan=[...H.petakGaya,...H.tekanan];
    const T=hitung(S,{E,gravitasi,rho,tarikan}); A=S; B=T;
    hasil.push(terberat(S,T,ukur,h*.5,c.map(x=>x-r/2),c.map(x=>x+r/2))); lapor((q+1)/2);
  }
  const [,a,b]=hasil, naik=b.nilai/a.nilai-1;
  return {...b,kasar:awal.nilai,sedang:a.nilai,naik,mantap:Math.abs(naik)<.1,h:h0/4};
}
export {terberat};

// Nilai di seluruh permukaan, sudah dirapatkan untuk digambar.
export function kulitHasil(P,H,rapat=.8) {
  const g=haluskan(P.j,P.kisi.h.reduce((a,b)=>a+b)/3*rapat), n=g.v.length/3, geser=new Float32Array(3*n), t=new Float32Array(6*n);
  for (let i=0;i<n;i++) { const r=H.di([g.v[3*i],g.v[3*i+1],g.v[3*i+2]]); geser.set(r.geser,3*i); t.set(r.tegangan,6*i) }
  return {...g,geser,tegangan:t};
}
