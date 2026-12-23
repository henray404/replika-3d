import {segitiga} from './rakit-model.js';

const silang=(a,b,p)=>(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]);
const kunci=p=>p.map(x=>Math.round(x*1e5)).join(',');
const lerp=(a,b,t)=>a.map((x,i)=>x+(b[i]-x)*t);

// Proyeksi ortografis semua muka ke XY. Singkirkan tepi dalam yang sama,
// lalu potong segmen yang bagian luarnya tertutup segitiga lain.
export function siluet(o){
  const sisi=new Map(),muka=[];
  let maks=1;
  segitiga(o,(a,b,c)=>{
    const tri=[[a.x,a.y],[b.x,b.y],[c.x,c.y]], area=silang(...tri);
    if(Math.abs(area)<1e-8)return;
    if(area<0)tri.reverse();
    muka.push(tri);
    tri.forEach((p,i)=>{
      maks=Math.max(maks,...p);
      const q=tri[(i+1)%3],u=kunci(p),v=kunci(q),key=u<v?u+';'+v:v+';'+u;
      const lain=sisi.get(key);
      if(lain===undefined)sisi.set(key,[p,q]);
      else if(lain&&kunci(lain[0])!==u)sisi.set(key,null);
    });
  });
  const sel=maks/Math.min(100,Math.ceil(Math.sqrt(muka.length))+1);
  const bins=new Map();
  function kotak(points,fn){
    const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
    for(let x=Math.floor(Math.min(...xs)/sel);x<=Math.floor(Math.max(...xs)/sel);x++)
      for(let y=Math.floor(Math.min(...ys)/sel);y<=Math.floor(Math.max(...ys)/sel);y++)fn(x+','+y);
  }
  for(const t of muka)kotak(t,key=>{
    if(!bins.has(key))bins.set(key,[]);
    bins.get(key).push(t);
  });
  const garis=new Map();
  for(const edge of sisi.values()){
    if(!edge)continue;
    const [p,q]=edge,dx=q[0]-p[0],dy=q[1]-p[1],panjang=Math.hypot(dx,dy);
    if(panjang<1e-5)continue;
    const luar=a=>[a[0]+dy/ panjang*1e-6,a[1]-dx/panjang*1e-6];
    const a=luar(p),b=luar(q),calon=new Set();
    kotak([a,b],key=>{for(const t of bins.get(key)||[])calon.add(t)});
    const tutup=[];
    for(const t of calon){
      let min=0,max=1;
      for(let i=0;i<3;i++){
        const r=t[i],s=t[(i+1)%3],f=silang(r,s,a),g=silang(r,s,b);
        if(f<0&&g<0){max=-1;break}
        if(f<0)min=Math.max(min,f/(f-g));
        if(g<0)max=Math.min(max,f/(f-g));
      }
      if(max>min)tutup.push([min,max]);
    }
    let awal=0;
    for(const [x,y] of [...tutup.sort((l,r)=>l[0]-r[0]),[1,1]]){
      if((x-awal)*panjang>1e-5){
        const s=lerp(p,q,awal),t=lerp(p,q,x);
        garis.set(kunci(s)+';'+kunci(t),[s,t]);
      }
      awal=Math.max(awal,y);
    }
  }
  if(!garis.size)throw Error('Siluet kosong. Periksa orientasi part.');
  return [...garis.values()];
}

const pt=72/25.4, num=x=>Number(x.toFixed(5));
const aman=s=>String(s).normalize('NFKD').replace(/[^ -~]/g,' ').replace(/[()\\]/g,' ');
export function polaPDF(p){
  const [w,h]=p.uk,garis=siluet(p.objek);
  const W=186,H=250,overlap=10,sx=W-overlap,sy=H-overlap;
  const nx=Math.max(1,Math.ceil((w-overlap)/sx)),ny=Math.max(1,Math.ceil((h-overlap)/sy));
  if(nx*ny>500)throw Error('Pola melebihi 500 lembar A4.');
  const objek=['','<< /Type /Catalog /Pages 2 0 R >>','','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>'];
  const pages=[];
  for(let y=0;y<ny;y++)for(let x=0;x<nx;x++){
    const ox=12+(W+(nx-1)*sx-w)/2-x*sx,oy=24+(H+(ny-1)*sy-h)/2-y*sy;
    let c='q '+pt+' 0 0 '+pt+' 0 0 cm\n';
    const garisKe=(x1,y1,x2,y2)=>{c+=num(x1)+' '+num(y1)+' m '+num(x2)+' '+num(y2)+' l S\n'};
    const teks=(x,y,n,s)=>{c+='BT /F1 '+n+' Tf '+x+' '+y+' Td ('+aman(s)+') Tj ET\n'};
    teks(12,285,4,p.nama.slice(0,48)+'   /   1:1');
    teks(146,285,3,'Kolom '+(x+1)+'/'+nx+'    Baris '+(ny-y)+'/'+ny);
    teks(12,278,3,'Cetak 100% tanpa penyesuaian. Cocokkan tanda + di tepi lembar.');
    c+='0.18 w\n';garisKe(12,12,62,12);
    for(let i=0;i<=50;i++)garisKe(12+i,12,12+i,12+(i%10?1:3));
    teks(65,11,3,'50 mm');teks(110,11,3,'A4  /  '+num(w)+' x '+num(h)+' mm');
    const silangDi=(a,b)=>{garisKe(a-2,b,a+2,b);garisKe(a,b-2,a,b+2)};
    c+='0.42 G 0.13 w\n';
    for(const a of [17,193])if(a===17?x>0:x<nx-1)for(const b of [21,277])silangDi(a,b);
    for(const b of [29,269])if(b===29?y>0:y<ny-1)for(const a of [9,201])silangDi(a,b);
    c+='0 G 0.2 w 12 24 186 250 re W n\n';
    for(const [a,b] of garis){
      const x1=a[0]+ox,y1=a[1]+oy,x2=b[0]+ox,y2=b[1]+oy;
      if(Math.max(x1,x2)<12||Math.min(x1,x2)>198||Math.max(y1,y2)<24||Math.min(y1,y2)>274)continue;
      garisKe(x1,y1,x2,y2);
    }
    c+='Q\n';
    const id=objek.length;
    pages.push(id+' 0 R');
    objek.push(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${210*pt} ${297*pt}] /Resources << /Font << /F1 3 0 R >> >> /Contents ${id+1} 0 R >>`);
    objek.push(`<< /Length ${c.length} >>\nstream\n${c}endstream`);
  }
  objek[2]='<< /Type /Pages /Count '+pages.length+' /Kids ['+pages.join(' ')+'] >>';
  let pdf='%PDF-1.4\n',xref='xref\n0 '+objek.length+'\n0000000000 65535 f \n';
  for(let i=1;i<objek.length;i++){
    xref+=String(pdf.length).padStart(10,'0')+' 00000 n \n';
    pdf+=i+' 0 obj\n'+objek[i]+'\nendobj\n';
  }
  return new TextEncoder().encode(pdf+xref+'trailer\n<< /Size '+objek.length+' /Root 1 0 R >>\nstartxref\n'+pdf.length+'\n%%EOF\n');
}
