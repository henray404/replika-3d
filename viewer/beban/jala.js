// Jala segitiga: las titik kembar, cek rapat, pilih permukaan, sifat massa. Tanpa pustaka, dipakai di worker dan Node.
export function las(soup) {
  let lo=[1/0,1/0,1/0], hi=[-1/0,-1/0,-1/0];
  for (let i=0;i<soup.length;i++) { const k=i%3, x=soup[i]; if (!Number.isFinite(x)) throw Error('Titik model rusak.'); if (x<lo[k]) lo[k]=x; if (x>hi[k]) hi[k]=x }
  const panjang=Math.hypot(hi[0]-lo[0],hi[1]-lo[1],hi[2]-lo[2]);
  if (!(panjang>0)) throw Error('Part ini kosong.');
  const s=panjang*2e-6, peta=new Map(), v=[], id=new Uint32Array(soup.length/3);
  const kunci=(a,b,c)=>a+','+b+','+c;
  for (let i=0;i<id.length;i++) {
    const p=[soup[3*i],soup[3*i+1],soup[3*i+2]], g=p.map((x,k)=>(x-lo[k])/s), b=g.map(Math.floor), d=g.map((x,k)=>x-b[k]<.5?-1:1);
    let n;
    for (let q=0;q<8&&n===undefined;q++) n=peta.get(kunci(b[0]+(q&1?d[0]:0),b[1]+(q&2?d[1]:0),b[2]+(q&4?d[2]:0)));
    if (n===undefined) { n=v.length/3; v.push(...p); peta.set(kunci(...b),n) }
    id[i]=n;
  }
  const t=[];
  for (let i=0;i<id.length;i+=3) if (id[i]!==id[i+1]&&id[i+1]!==id[i+2]&&id[i]!==id[i+2]) t.push(id[i],id[i+1],id[i+2]);
  const j={v:new Float64Array(v),t:new Uint32Array(t),lo,hi,panjang};
  if (massa(j).volume<0) for (let i=0;i<j.t.length;i+=3) { const a=j.t[i]; j.t[i]=j.t[i+1]; j.t[i+1]=a }
  return j;
}
// Setiap tepi harus dilewati sama banyak dari dua arah.
export function tepiTerbuka({v,t}) {
  const n=v.length/3, m=new Map();
  for (let i=0;i<t.length;i+=3) for (let k=0;k<3;k++) {
    const a=t[i+k], b=t[i+(k+1)%3], c=a<b?a*n+b:b*n+a;
    m.set(c,(m.get(c)||0)+(a<b?1:-1));
  }
  let x=0; for (const k of m.values()) if (k) x++;
  return x;
}
export function massa({v,t}) {
  let volume=0, luas=0; const p=[0,0,0], dd=[0,0,0,0,0,0];
  for (let i=0;i<t.length;i+=3) {
    const [a,b,c]=[t[i],t[i+1],t[i+2]].map(q=>[v[3*q],v[3*q+1],v[3*q+2]]);
    const n=silang(b,a,c), isi=(a[0]*n[0]+a[1]*n[1]+a[2]*n[2])/6;
    volume+=isi; luas+=Math.hypot(...n)/2;
    for (let k=0;k<3;k++) p[k]+=isi*(a[k]+b[k]+c[k])/4;
    [[0,0],[1,1],[2,2],[0,1],[0,2],[1,2]].forEach(([r,s],q)=>dd[q]+=isi/20*(a[r]*a[s]+b[r]*b[s]+c[r]*c[s]+(a[r]+b[r]+c[r])*(a[s]+b[s]+c[s])));
  }
  const pusat=p.map(x=>x/volume);
  const kov=[[0,0],[1,1],[2,2],[0,1],[0,2],[1,2]].map(([r,s],q)=>dd[q]/volume-pusat[r]*pusat[s]);
  return {volume,luas,pusat,kov};
}
// (b-a)×(c-a) dengan urutan argumen b,a,c
function silang(b,a,c) {
  const x=b[0]-a[0],y=b[1]-a[1],z=b[2]-a[2],p=c[0]-a[0],q=c[1]-a[1],r=c[2]-a[2];
  return [y*r-z*q,z*p-x*r,x*q-y*p];
}
// Nilai eigen matriks simetris kecil (Jacobi). Kembali [{nilai,arah}] dari kecil ke besar.
export function eigen(A) {
  const n=A.length, V=A.map((_,i)=>A.map((_,j)=>+(i===j))); A=A.map(r=>[...r]);
  for (let s=0;s<60;s++) {
    let sisa=0; for (let i=0;i<n;i++) for (let j=0;j<i;j++) sisa+=A[i][j]**2;
    if (sisa<1e-28) break;
    for (let p=0;p<n;p++) for (let q=p+1;q<n;q++) {
      if (Math.abs(A[p][q])<1e-300) continue;
      const th=(A[q][q]-A[p][p])/(2*A[p][q]), t=(th<0?-1:1)/(Math.abs(th)+Math.sqrt(th*th+1)), c=1/Math.sqrt(t*t+1), s=t*c;
      for (let k=0;k<n;k++) { const a=A[k][p],b=A[k][q]; A[k][p]=c*a-s*b; A[k][q]=s*a+c*b }
      for (let k=0;k<n;k++) { const a=A[p][k],b=A[q][k]; A[p][k]=c*a-s*b; A[q][k]=s*a+c*b }
      for (let k=0;k<n;k++) { const a=V[k][p],b=V[k][q]; V[k][p]=c*a-s*b; V[k][q]=s*a+c*b }
    }
  }
  return A.map((_,i)=>({nilai:A[i][i],arah:V.map(r=>r[i])})).sort((a,b)=>a.nilai-b.nilai);
}
// Arah tertipis part: dipakai untuk pilihan cetak "rebah".
export const tertipis=j=>{ const [a,b,c,d,e,f]=massa(j).kov; return eigen([[a,d,e],[d,b,f],[e,f,c]])[0].arah };

const normalT=(j,i)=>{ const {v,t}=j, p=k=>{const q=3*t[3*i+k];return [v[q],v[q+1],v[q+2]]}, n=silang(p(1),p(0),p(2)), l=Math.hypot(...n)||1; return n.map(x=>x/l) };
export function jarakSegitiga(p,a,b,c) {
  // Titik terdekat pada segitiga (Ericson, Real-Time Collision Detection, 5.1.5)
  const s=(x,y)=>[x[0]-y[0],x[1]-y[1],x[2]-y[2]], d=(x,y)=>x[0]*y[0]+x[1]*y[1]+x[2]*y[2], ab=s(b,a), ac=s(c,a), ap=s(p,a);
  const di=(u,v)=>{ const q=[0,1,2].map(k=>a[k]+u*ab[k]+v*ac[k]); return {titik:q,jarak:Math.hypot(...s(p,q))} };
  const d1=d(ab,ap), d2=d(ac,ap); if (d1<=0&&d2<=0) return di(0,0);
  const bp=s(p,b), d3=d(ab,bp), d4=d(ac,bp); if (d3>=0&&d4<=d3) return di(1,0);
  const vc=d1*d4-d3*d2; if (vc<=0&&d1>=0&&d3<=0) return di(d1/(d1-d3),0);
  const cp=s(p,c), d5=d(ab,cp), d6=d(ac,cp); if (d6>=0&&d5<=d6) return di(0,1);
  const vb=d5*d2-d1*d6; if (vb<=0&&d2>=0&&d6<=0) return di(0,d2/(d2-d6));
  const va=d3*d6-d5*d4; if (va<=0&&d4-d3>=0&&d5-d6>=0) { const w=(d4-d3)/(d4-d3+d5-d6); return di(1-w,w) }
  const n=1/(va+vb+vc); return di(vb*n,vc*n);
}
const sudut=(j,i)=>[0,1,2].map(k=>{const q=3*j.t[3*i+k];return [j.v[q],j.v[q+1],j.v[q+2]]});
export function terdekat(j,p) {
  let r={jarak:1/0};
  for (let i=0;i<j.t.length/3;i++) { const x=jarakSegitiga(p,...sudut(j,i)); if (x.jarak<r.jarak) r={...x,segitiga:i} }
  r.normal=normalT(j,r.segitiga); return r;
}
// Permukaan terpilih sebagai sup segitiga. Tanpa radius: seluruh muka yang menyambung dan arahnya mirip.
export function petak(j,{titik,radius,kotak,jenis}) {
  const awal=terdekat(j,titik), n0=awal.normal, hasil=[];
  if (awal.jarak>Math.max(j.panjang*.02,radius||0)) throw Error('Titik '+titik.map(x=>+x.toFixed(1)).join(', ')+' tidak menempel di part ini.');
  if (kotak) {
    for (let i=0;i<j.t.length/3;i++) {
      const n=normalT(j,i); if (n[0]*n0[0]+n[1]*n0[1]+n[2]*n0[2]<.94) continue;
      let A=sudut(j,i).flat(); for (let k=0;k<3&&A.length;k++) { A=potong(A,k,kotak[0][k],1); if (A.length) A=potong(A,k,kotak[1][k],-1) }
      for (let q=3;q+3<A.length;q+=3) hasil.push(A[0],A[1],A[2],...A.slice(q,q+6));
    }
  } else if (radius) {
    const s=Math.max(radius/4,j.panjang/2000);
    // Titik di tengah lubang tetap dipakai sebagai pusat. Jepitan boleh membungkus dinding lubang, gaya hanya sisi yang sama.
    const p=awal.jarak<radius*.99?titik:awal.titik, arah=jenis==='jepit'?-.3:.5;
    for (let i=0;i<j.t.length/3;i++) {
      const n=normalT(j,i); if (n[0]*n0[0]+n[1]*n0[1]+n[2]*n0[2]<arah) continue;
      const tumpuk=[sudut(j,i)];
      while (tumpuk.length) {
        const [a,b,c]=tumpuk.pop(), dekat=jarakSegitiga(p,a,b,c).jarak; if (dekat>radius) continue;
        const l=[jar(a,b),jar(b,c),jar(c,a)], m=l.indexOf(Math.max(...l));
        if (l[m]>s) { const [x,y,z]=[[a,b,c],[b,c,a],[c,a,b]][m], q=x.map((e,k)=>(e+y[k])/2); tumpuk.push([x,q,z],[q,y,z]) }
        else if (jar([0,1,2].map(k=>(a[k]+b[k]+c[k])/3),p)<=radius) hasil.push(...a,...b,...c);
      }
    }
  } else {
    j.tetangga ||= tetangga(j);
    const lihat=new Set([awal.segitiga]), antre=[awal.segitiga];
    while (antre.length) {
      const i=antre.pop(); sudut(j,i).forEach(p=>hasil.push(...p));
      for (const x of j.tetangga(i)) if (!lihat.has(x)) { const n=normalT(j,x); if (n[0]*n0[0]+n[1]*n0[1]+n[2]*n0[2]>.94) { lihat.add(x); antre.push(x) } }
    }
  }
  if (!hasil.length) throw Error('Permukaannya terlalu kecil. Besarkan lebarnya.');
  return {segitiga:new Float64Array(hasil),normal:n0,titik:awal.titik};
}
const jar=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);
function tetangga({v,t}) {
  const n=v.length/3, m=new Map(), kunci=(a,b)=>a<b?a*n+b:b*n+a;
  for (let i=0;i<t.length;i++) { const a=t[i], b=t[i%3===2?i-2:i+1], k=kunci(a,b); m.has(k)?m.get(k).push(i/3|0):m.set(k,[i/3|0]) }
  return i=>[0,1,2].flatMap(k=>m.get(kunci(t[3*i+k],t[3*i+(k+1)%3])));
}
// Pecah tepi yang kepanjangan. Keputusannya per tepi, jadi segitiga bertetangga tetap menyambung.
export function haluskan({v,t},maks,batas=400000) {
  v=Array.from(v); t=Array.from(t);
  for (let putaran=0;putaran<14&&t.length/3<batas;putaran++) {
    const tengah=new Map(), n=1e7, baru=[]; let ada=false;
    const bagi=(a,b)=>{
      if (Math.hypot(v[3*a]-v[3*b],v[3*a+1]-v[3*b+1],v[3*a+2]-v[3*b+2])<=maks) return -1;
      const k=a<b?a*n+b:b*n+a; let m=tengah.get(k);
      if (m===undefined) { m=v.length/3; for (let q=0;q<3;q++) v.push((v[3*a+q]+v[3*b+q])/2); tengah.set(k,m) }
      return m;
    };
    for (let i=0;i<t.length;i+=3) {
      let [a,b,c]=[t[i],t[i+1],t[i+2]], x=bagi(a,b), y=bagi(b,c), z=bagi(c,a);
      const k=(x>=0)+(y>=0)+(z>=0); if (k) ada=true;
      if (!k) baru.push(a,b,c);
      else if (k===3) baru.push(a,x,z,x,b,y,z,y,c,x,y,z);
      else {
        // Putar supaya tepi yang utuh (k=2) atau yang terpecah (k=1) berada di a-b
        while (k===2?x>=0:x<0) [a,b,c,x,y,z]=[b,c,a,y,z,x];
        k===1?baru.push(a,x,c,x,b,c):baru.push(a,b,y,a,y,z,z,y,c);
      }
    }
    t=baru; if (!ada) break;
  }
  return {v:new Float64Array(v),t:new Uint32Array(t)};
}
// Potong poligon cembung (larik datar xyz) pada koordinat k: ambil sisi tanda*(x-c)>=0.
export function potong(P,k,c,tanda) {
  const R=[], n=P.length;
  for (let i=0;i<n;i+=3) {
    const j=(i+3)%n, a=tanda*(P[i+k]-c), b=tanda*(P[j+k]-c);
    if (a>=0) R.push(P[i],P[i+1],P[i+2]);
    if (a>0&&b<0||a<0&&b>0) { const f=a/(a-b), o=R.length; for (let q=0;q<3;q++) R.push(P[i+q]+f*(P[j+q]-P[i+q])); R[o+k]=c }
  }
  return R;
}
