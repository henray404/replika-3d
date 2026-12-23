import * as T from 'three';
const V=T.Vector3, pasangan=[[0,0],[1,1],[2,2],[0,1],[0,2],[1,2]];
// Integral tetrahedron bertanda (0,a,b,c). Satuan mm dan kg.
export function ukur(parts,bahan={},grid=32){
  let massa=0,volume=0,luas=0,com=new V(),M=pasangan.map(()=>0);
  const batas=new T.Box3(), bentuk=[];
  for(const p of parts){
    batas.expandByObject(p,true);
    const {rho=1240,isi=.4}=bahan[p.name]??{};
    p.traverse(o=>{
      if(!o.isMesh)return;
      const {index,attributes:{position:P}}=o.geometry, A=new V(),B=new V(),C=new V(),N=new V(),D=new V();
      let v=0,r=new V(),K=M.map(()=>0);
      function baca(x,i){x.fromBufferAttribute(P,index?index.getX(i):i).applyMatrix4(o.matrixWorld)}
      function tiap(fn){
        for(let i=0;i<(index||P).count;i+=3){
          baca(A,i);baca(B,i+1);baca(C,i+2);
          N.subVectors(B,A).cross(D.subVectors(C,A));fn(A,B,C,N);
        }
      }
      tiap((a,b,c,n)=>{
        const w=a.dot(n)/6;
        luas+=n.length()/2;v+=w;D.copy(a).add(b).add(c);r.addScaledVector(D,w/4);
        for(let k=0;k<6;k++){
          const [i,j]=pasangan[k],f=(x)=>x.getComponent(i)*x.getComponent(j);
          K[k]+=w*(f(a)+f(b)+f(c)+f(D))/20;
        }
      });
      const d=Math.sign(v)*rho*isi*1e-9;
      massa+=v*d;volume+=Math.abs(v);com.addScaledVector(r,d);
      K.forEach((x,i)=>M[i]+=d*x);bentuk.push(tiap);
    });
  }
  if(!(massa>0))throw Error('Mesh tanpa volume');
  com.divideScalar(massa);
  const [x,y,z,xy,xz,yz]=pasangan.map(([i,j],k)=>(M[k]-massa*com.getComponent(i)*com.getComponent(j))*1e-6);
  const I=[y+z,x+z,x+y,-xy,-xz,-yz];
  // Irisan sinar vertikal per mesh, lalu gabungkan sel padat sepanjang X,Y,Z.
  const size=batas.getSize(new V()).toArray(),min=batas.min.toArray(),step=Math.max(...size)/grid;
  const L=size.map(a=>Math.max(1,Math.ceil(a/step))),[w,h,t]=L,S=[1,w,w*h],H=size.map((a,i)=>a/L[i]),[dx,dy,dz]=H;
  const isi=new Uint8Array(w*h*t);
  for(const tiap of bentuk){
    const kolom=new Map();
    tiap((a,b,c,n)=>{
      if(!n.z)return;
      const kiri=Math.floor((Math.min(a.x,b.x,c.x)-min[0])/dx),kanan=(Math.max(a.x,b.x,c.x)-min[0])/dx;
      const depan=Math.floor((Math.min(a.y,b.y,c.y)-min[1])/dy),belakang=(Math.max(a.y,b.y,c.y)-min[1])/dy;
      for(let j=depan;j<belakang;j++)for(let i=kiri;i<kanan;i++){
        const u=min[0]+(i+.500001)*dx-a.x,v=min[1]+(j+.500003)*dy-a.y;
        const s=(u*(c.y-a.y)-v*(c.x-a.x))/n.z,r=(v*(b.x-a.x)-u*(b.y-a.y))/n.z;
        if(s<0||r<0||s+r>1)continue;
        const k=i+j*w;if(!kolom.has(k))kolom.set(k,[]);
        kolom.get(k).push((a.z+s*(b.z-a.z)+r*(c.z-a.z)-min[2])/dz);
      }
    });
    for(const [k,l] of kolom){
      l.sort((a,b)=>a-b);
      for(let i=1;i<l.length;i+=2)for(let z=Math.round(l[i-1]);z<Math.round(l[i]);z++)isi[k+z*w*h]=1;
    }
  }
  let vol=0,area=0;const boxes=[];
  for(let k=0;k<isi.length;k++)if(isi[k]){
    const p=[k%w,Math.floor(k/w)%h,Math.floor(k/(w*h))];
    vol+=dx*dy*dz;
    for(let i=0;i<3;i++)for(const s of [-1,1])if(p[i]+s<0||p[i]+s>=L[i]||!isi[k+s*S[i]])area+=dx*dy*dz/H[i];
  }
  for(let k=0;k<isi.length;k++)if(isi[k]){
    const p=[k%w,Math.floor(k/w)%h,Math.floor(k/(w*h))],d=[1,1,1];
    for(let i=0;i<3;i++){
      lanjut:while(p[i]+d[i]<L[i]){
        for(let b=0;b<(i===2?d[1]:1);b++)for(let a=0;a<(i?d[0]:1);a++)
          if(!isi[k+d[i]*S[i]+(i?a:0)+(i===2?b*w:0)])break lanjut;
        d[i]++;
      }
    }
    for(let c=0;c<d[2];c++)for(let b=0;b<d[1];b++){
      const q=k+c*w*h+b*w;isi.fill(0,q,q+d[0]);
    }
    boxes.push({pos:p.map((a,i)=>min[i]+(a+d[i]/2)*H[i]),size:d.map((a,i)=>a*H[i]/2)});
  }
  return {massa,com:com.toArray(),I,boxes,volume,luas,vol,area};
}
