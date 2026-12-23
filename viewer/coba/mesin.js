import * as T from 'three';
import {ukur} from './mesh.js';
export const mejaMM=[1300,800,36];
export const dt=.001, rad=Math.PI/180;
export async function muat(){
  const {default:load}=await import('https://cdn.jsdelivr.net/npm/@mujoco/mujoco@4.2.0/mujoco.js');
  return load();
}
const teks=v=>v.join(' '), mm=v=>teks(v.map(a=>a*.001));
function cek(x){if(!x)throw Error('Data percobaan tidak sesuai')}
function angka(a,min=-1e5,max=1e5){cek(Number.isFinite(a)&&a>=min&&a<=max);return a}
function vec(v,min){cek(Array.isArray(v)&&v.length===3);v.forEach(a=>angka(a,min));return v}
const arah=v=>{cek(Math.hypot(...vec(v))>0);return v};
// Sudut bidang layar terhadap posisi tertutup (-Y) di sekitar sumbu -X.
// Pilih muka terluas agar tepi tipis panel tidak ikut menentukan sudut.
function sudutLayar(part){
  const a=new T.Vector3(),b=a.clone(),c=a.clone(),normal=a.clone();
  part.traverse(g=>{
    if(!g.isMesh)return;
    const {index,attributes:{position:p}}=g.geometry;
    const isi=(v,i)=>v.fromBufferAttribute(p,index?index.getX(i):i).applyMatrix4(g.matrixWorld);
    for(let i=0;i<(index||p).count;i+=3){
      isi(a,i);isi(b,i+1);isi(c,i+2);
      b.sub(a).cross(c.sub(a));
      if(b.lengthSq()>normal.lengthSq())normal.copy(b);
    }
  });
  cek(normal.lengthSq()>0);
  if(normal.y>0)normal.negate();
  return Math.round(Math.atan2(-normal.y,-normal.z)/rad*100)/100;
}
function urutkan(daftar){
  const anak=new Map(),hasil=[];
  for(const b of daftar){
    const id=b.o.sendi?.induk;
    if(id!==undefined)cek(typeof id==='string'&&daftar.some(p=>p.o.id===id));
    if(!anak.has(id))anak.set(id,[]);
    anak.get(id).push(b);
  }
  // MuJoCo memberi nomor benda menurut urutan penelusuran pohon.
  function urut(id){for(const b of anak.get(id)||[]){hasil.push(b);urut(b.o.id)}}
  urut(undefined);
  cek(hasil.length===daftar.length); // siklus tidak terhubung ke akar
  return hasil;
}
export function baca(model,j){
  cek(j&&typeof j==='object'&&!Array.isArray(j)&&Object.keys(j).some(k=>['gabung','aksi','benda','bahan'].includes(k)));
  model.updateMatrixWorld(true);
  const ids=new Set(['meja']),parts=new Set(model.children),bahan=j.bahan??{};
  function nama(s){cek(typeof s==='string'&&s.length&&s.length<=60)}
  function daftar(o){
    nama(o.id);cek(!ids.has(o.id));ids.add(o.id);angka(o.mu??.5,0,3);
    if(o.gram!==undefined)angka(o.gram,.01,1e9);
    if(o.pusat!==undefined)vec(o.pusat);
    const s=o.sendi;
    if(s){
      cek(['engsel','geser'].includes(s.jenis));arah(s.sumbu);vec(s.titik);
      angka(s.pegas??0,0);angka(s.redam??0,0);
      if(s.roda){
        cek(s.jenis==='engsel'&&s.induk&&s.sumbu[0]===1&&!s.sumbu[1]&&!s.sumbu[2]);
        angka(s.roda.r,.1);angka(s.roda.lebar,.1);angka(s.roda.rem,0);
        return;
      }
      cek(Array.isArray(s.batas)&&s.batas.length===2&&angka(s.batas[0])<angka(s.batas[1]));angka(s.gesekan??0,0);
    }
  }
  for(const b of Object.values(bahan)){angka(b.rho,1);angka(b.isi??1,.001,1)}
  const gabung=j.gabung??[{id:'model',part:model.children.map(p=>p.name)}];
  cek(Array.isArray(gabung)&&gabung.length>0);
  const sisa=gabung.filter(o=>o.part==='*');cek(sisa.length<=1);
  const daftarPart=gabung.map(o=>{
    daftar(o);cek(o.sudut===undefined);angka(o.grid??32,8,128);cek(o.part.length);
    if(o.part==='*')return null;
    return o.part.map(n=>{const p=model.children.find(p=>p.name===n);cek(parts.delete(p));return p});
  });
  if(sisa.length){
    cek(parts.size);
    daftarPart[gabung.indexOf(sisa[0])]=[...parts];parts.clear();
  }
  cek(!parts.size);
  gabung.forEach((o,i)=>{
    const s=o.sendi;
    if(!s?.bidang)return;
    const part=daftarPart[i].find(p=>p.name===s.bidang);
    cek(part&&s.jenis==='engsel'&&!s.roda&&s.sumbu[0]===-1&&!s.sumbu[1]&&!s.sumbu[2]);
    s.awal=sudutLayar(part);
    cek(s.awal>=s.batas[0]&&s.awal<=s.batas[1]);
  });
  const {benda=[],aksi=[],slider=[]}=j;
  cek([benda,aksi,slider].every(Array.isArray)&&benda.length<=30&&aksi.length<=20&&slider.length<=10);
  for(const o of benda){
    daftar(o);cek(['hp','kotak','silinder','bola'].includes(o.jenis));vec(o.ukuran,.1);vec(o.pos);angka(o.gram,.01,1e9);angka(o.sudut??0,-360,360);
  }
  const semua=[...gabung,...benda];
  for(const a of aksi){
    nama(a.nama);cek(ids.has(a.id));angka(a.detik??.2,.01,10);angka(a.tunggu??1,.01,30);
    if(a.titik!=null)vec(a.titik);
    if(a.jenis==='parkir'){cek(typeof a.rem==='boolean'&&gabung.some(o=>o.sendi?.roda))}
    else if(a.jenis==='tepi'){cek(gabung.some(o=>o.id===a.id&&!o.sendi)&&!a.lulus)}
    else if(a.jenis==='dorong'){arah(a.arah);angka(a.N,0,1e8)}
    else if(a.jenis==='miring'){angka(a.derajat,-85,85)}
    else if(a.jenis==='putar'){
      const s=semua.find(o=>o.id===a.id)?.sendi;
      cek(s?.jenis==='engsel'&&!s.roda);angka(a.derajat,...s.batas);
      if(a.torsi!==undefined)angka(a.torsi,.0001);
    }
    else {
      cek(a.id!=='meja'&&!semua.find(o=>o.id===a.id).sendi);
      if(a.jenis==='taruh')vec(a.pos);else {cek(a.jenis==='jatuh');angka(a.mm,0,5000)}
    }
    const l=a.lulus;
    if(l?.antiGuling!==undefined)cek(typeof l.antiGuling==='boolean');
    if(l){cek(typeof l==="object"&&!Array.isArray(l));cek(ids.has(l.id??a.id));angka(l.tegak??180,0,180);angka(l.geser??0,0);
      if(l.celah){cek(ids.has(l.celah));vec(l.titik);vec(l.min);vec(l.max)}}
  }
  for(const s of slider){
    nama(s.nama);cek(angka(s.min)<angka(s.max));angka(s.langkah??1,.001);
    const obj=s.benda?benda.find(o=>o.id===s.benda):aksi[s.aksi];
    cek(s.benda?s.nilai==='gram':Number.isInteger(s.aksi)&&({dorong:'N',miring:'derajat',jatuh:'mm',putar:'derajat'})[obj?.jenis]===s.nilai);
    cek(obj&&['gram','N','mm','derajat'].includes(s.nilai)&&Number.isFinite(obj[s.nilai]));
    angka(s.min,s.nilai==='derajat'?-85:s.nilai==='gram'?.01:0);angka(s.max,0,s.nilai==='derajat'?180:5000);
  }
  model.updateMatrixWorld(true);
  const batas=new T.Box3().setFromObject(model,true), z=-batas.min.z;
  const ukuran=batas.getSize(new T.Vector3()),pusat=batas.getCenter(new T.Vector3());
  // Jangan menggeser model XY karena titik aksi dan sendi memakai koordinat asli.
  const lantai=2*Math.abs(pusat.x)+ukuran.x>mejaMM[0]+.001 ||
    2*Math.abs(pusat.y)+ukuran.y>mejaMM[1]+.001 || ukuran.z>1340;

  const bodies=urutkan(semua.map((o,i)=>({o,p:daftarPart[i]}))).map(({o,p})=>{
    const data=p?ukur(p,bahan,o.grid??(lantai?64:model.children.length>15?24:48)):null;
    if(data){
      const roda=o.sendi?.roda;
      cek(data.boxes.length||roda||o.sendi?.bidang);
      if(o.gram!==undefined){
        const k=o.gram*.001/data.massa;
        data.I=data.I.map(x=>x*k);
        data.massa=o.gram*.001;
      }
      if(roda){
        // Ban dekoratif bisa berupa kulit terbuka. Inersia silinder seragam
        // tetap definit positif dan cocok dengan bentuk kontak.
        const r=roda.r*.001,w=roda.lebar*.001,t=data.massa*(3*r*r+w*w)/12;
        data.I=[data.massa*r*r/2,t,t,0,0,0];
      }
      if(o.pusat)data.com=o.pusat;
    }
    return {o,p,data,pos:p?[0,0,z]:o.pos};
  });
  const beroda=bodies.some(b=>b.o.sendi?.roda);
  const tepi=aksi.some(a=>a.jenis==='tepi');
  cek(!tepi||!lantai);
  return {bodies,aksi,slider,benda,lantai,ukuran,tepi,beroda};
}
export function xml({bodies,lantai,tepi}){
  // Pertahankan ID 1 sebagai acuan gerak. Plane statis MuJoCo tidak punya tepi.
  const alas=lantai?'<geom type="plane" size="0 0 .01"/>':
    `<joint type="slide" axis="0 1 0" stiffness="650" damping="110"/>
    <geom type="box" size="${mm(mejaMM.map(x=>x/2))}" pos="0 0 ${-mejaMM[2]/2000}" mass="8"/>`;
  let s=`<mujoco><compiler angle="degree" balanceinertia="true"/><option timestep="${dt}" cone="elliptic" impratio="10"/>
  <default><geom solref=".003 1" solimp=".97 .99 .001" friction=".35 .001 .0001"/></default>
  <worldbody>${tepi?'<geom type="plane" size="0 0 .01" pos="0 0 -.74"/>':''}<body>${alas}</body>`;
  function tulis(induk){
    for(const {o,pos,data,p:parts} of bodies){
      if(o.sendi?.induk!==induk?.o.id)continue;
      const lokal=induk?pos.map((n,i)=>n-induk.pos[i]):pos;
      const j=o.sendi;
      s+=`<body pos="${mm(lokal)}" euler="${o.sudut??0} 0 0">`;
      if(j){
        const r=j.jenis==='engsel';
        const batas=j.roda?'limited="false" solreffriction=".002 1" solimpfriction=".9999 .9999 .001"':`range="${r?teks(j.batas):mm(j.batas)}" ref="${j.bidang?j.awal:0}" ${j.bidang?'solreffriction=".003 1" solimpfriction=".9999 .9999 .001"':''}`;
        s+=`<joint type="${r?'hinge':'slide'}" axis="${teks(j.sumbu)}" pos="${mm(j.titik)}" ${batas} frictionloss="${j.roda?.rem??j.gesekan??0}" stiffness="${j.pegas??0}" damping="${j.redam??0}"/>`;
      }else s+='<freejoint/>';
      const attr=`priority="${data?0:1}" friction="${o.mu??.5} .001 .0001"`;
      if(data){
        s+=`<inertial pos="${mm(data.com)}" mass="${data.massa}" fullinertia="${teks(data.I)}"/>`;
        if(j?.roda){
          // Kontak tunggal di garis tengah ban, berjari-jari sama di segala sudut putar.
          s+=`<geom type="sphere" pos="${mm(j.titik)}" size="${j.roda.r*.001}" solref=".006 1" solimp=".999 .999 .001" ${attr}/>`;
        }else if(j?.bidang){
          // Kotak voxel layar miring terlalu tebal untuk engsel. Gunakan pelat berorientasi.
          const ukuran=new T.Box3();
          const rot=new T.Matrix4().makeRotationX(j.awal*rad);
          for(const p of parts)p.traverse(x=>{
            if(!x.isMesh)return;
            const a=x.geometry.attributes.position,v=new T.Vector3();
            for(let i=0;i<a.count;i++)ukuran.expandByPoint(v.fromBufferAttribute(a,i).applyMatrix4(x.matrixWorld).applyMatrix4(rot));
          });
          const tengah=ukuran.getCenter(new T.Vector3()).applyMatrix4(rot.invert());
          s+=`<geom type="box" pos="${mm(tengah.toArray())}" size="${mm(ukuran.getSize(new T.Vector3()).multiplyScalar(.5).toArray())}" euler="${-j.awal} 0 0" ${attr}/>`;
        }else for(const b of data.boxes)s+=`<geom type="box" pos="${mm(b.pos)}" size="${mm(b.size)}" ${attr}/>`;
      }else{
        const [x,y,z]=o.ukuran;
        const [type,size]=o.jenis==='bola'?['sphere',[x]]:o.jenis==='silinder'?['cylinder',[x,z]]:['box',o.jenis==='hp'?[x,z,y]:[x,y,z]];
        s+=`<geom type="${type}" size="${mm(size.map(a=>a/2))}" mass="${o.gram*.001}" ${attr}/>`;
      }
      tulis({o,pos});
      s+='</body>';
    }
  }
  tulis();
  return s+'</worldbody></mujoco>';
}
export function mesin(mj,config){
  const m=mj.MjModel.from_xml_string(xml(config)),d=new mj.MjData(m);
  const id=n=>n==='meja'?1:2+config.bodies.findIndex(b=>b.o.id===n);
  const posisi=i=>new T.Vector3().fromArray(d.xpos,3*i).multiplyScalar(1000);
  function rot(i){const q=d.xquat,k=i*4;return new T.Quaternion(q[k+1],q[k+2],q[k+3],q[k])}
  const dunia=(i,p)=>new T.Vector3(...p).applyQuaternion(rot(i)).add(posisi(i));
  function gaya(i,f,p){
    const t=p?p.clone().multiplyScalar(.001).sub(new T.Vector3().fromArray(d.xipos,3*i)).cross(f):new T.Vector3();
    d.xfrc_applied.set([...f,...t],i*6);
  }
  let aktif,hasil='',sudut=0,benturan=null,jeda=false;
  const roda=config.bodies.flatMap(({o},i)=>o.sendi?.roda?[[m.jnt_dofadr[m.body_jntadr[i+2]],o.sendi.roda.rem]]:[]);
  function rem(on){for(const [v,torsi] of roda)m.dof_frictionloss[v]=on?torsi:0}
  function miring(a){
    sudut=a*rad;
    const opt=m.opt;opt.gravity.set([0,-9.81*Math.sin(sudut),-9.81*Math.cos(sudut)]);opt.delete();
  }
  function ulang(){jeda=false;rem(true);benturan=null;mj.mj_resetData(m,d);miring(0);mj.mj_forward(m,d);aktif=null;hasil=''}
  ulang();
  const relatif=i=>posisi(i).sub(posisi(1));
  function mulai(a){
    jeda=false;
    if(a.jenis==='parkir'||(roda.length&&a.jenis==='dorong')){
      const kemiringan=a.jenis==='parkir'?sudut/rad:0;
      ulang();miring(kemiringan);rem(!!a.rem);
    }
    if(a.jenis==='tepi'||(config.tepi&&(benturan!==null||aktif?.a.jenis==='tepi')))ulang();
    const i=id(a.id),k=m.jnt_qposadr[m.body_jntadr[i]],l=a.lulus,j=id(l?.id??a.id);
    aktif={a,i,j,k,awal:relatif(j),t:d.time,minZ:1};hasil=a.nama+'…';
    if(a.jenis==='miring'&&roda.length){ulang();miring(a.derajat);hasil='Pilih rem aktif atau lepas';jeda=true;return}
    if(a.jenis==='miring')miring(a.derajat);
    if(a.jenis==='tepi'){
      const data=config.bodies[i-2].data;
      const depan=Math.max(...data.boxes.map(b=>b.pos[1]+b.size[1]));
      const dasar=Math.min(...data.boxes.map(b=>b.pos[2]-b.size[2]));
      d.qpos[k+1]=(-mejaMM[1]/2-depan-12)*.001;
      d.qpos[k+2]=-dasar*.001;
      mj.mj_forward(m,d);
    }
    if(['taruh','jatuh'].includes(a.jenis)){
      const v=m.jnt_dofadr[m.body_jntadr[i]];d.qvel.fill(0,v,v+6);
      if(a.jenis==="taruh"){d.qpos.set(a.pos.map(x=>x/1000),k);d.qpos.set(m.qpos0.slice(k+3,k+7),k+3)}
      else d.qpos[k+2]+=a.mm/1000;
      mj.mj_forward(m,d);
    }
  }
  function langkah(seret){
    if(seret)jeda=false;
    if(jeda)return;
    d.xfrc_applied.fill(0);d.qfrc_applied.fill(0);
    let jatuh;
    if(aktif){
      const {a,i,j,k,awal,t}=aktif,l=a.lulus,u=d.time-t,w=a.detik??.2;
      if(l?.antiGuling)aktif.minZ=Math.min(aktif.minZ,d.xmat[9*j+8]);
      if(a.jenis==='tepi')jatuh=-d.qvel[m.jnt_dofadr[m.body_jntadr[i]]+2];
      if(u<w&&a.jenis==='dorong')gaya(i,new T.Vector3(...a.arah).setLength(a.N),a.titik?dunia(i,a.titik):null);
      if(a.jenis==='putar'){
        const v=m.jnt_dofadr[m.body_jntadr[i]];
        const selisih=a.derajat*rad-d.qpos[k];
        if(a.torsi){
          // Target kecepatan dibatasi agar engsel tidak menerima impuls seketika.
          const engsel=config.bodies[i-2].o.sendi;
          const speed=T.MathUtils.clamp(selisih*12,-2.8,2.8);
          const komp=(engsel.gesekan??0)*T.MathUtils.clamp(speed*20,-1,1);
          d.qfrc_applied[v]=T.MathUtils.clamp(d.qfrc_bias[v]+komp+.09*(speed-d.qvel[v]),-a.torsi,a.torsi);
        }else if(config.bodies[i-2].o.sendi.pegas){
          if(u<w)d.qfrc_applied[v]=config.bodies[i-2].o.sendi.pegas*a.derajat*rad;
        }else
          d.qfrc_applied[v]=T.MathUtils.clamp(selisih*.2-d.qvel[v]*.012,-.2,.2);
      }
      if(u>=w+(a.tunggu??1)){
        const delta=relatif(j).sub(awal),geser=Math.hypot(delta.x,delta.y);
        const tegak=new T.Vector3(0,0,1).applyQuaternion(rot(j)).angleTo(new T.Vector3(0,0,1))/rad;
        let ok=geser<=(l?.geser??Infinity)&&tegak<=(l?.tegak??180);
        if(l?.celah){
          const b=id(l.celah),p=dunia(j,l.titik).sub(posisi(b)).applyQuaternion(rot(b).invert());
          ok&&=new T.Box3(new T.Vector3(...l.min),new T.Vector3(...l.max)).containsPoint(p);
        }
        if(a.jenis==='putar'){
          const sendi=config.bodies[i-2].o.sendi;
          const akhir=T.MathUtils.clamp(d.qpos[k]/rad,...sendi.batas);
          hasil=(config.bodies[i-2].o.sendi.pegas?'Kembali ke ':'Sudut ')+akhir.toFixed(1)+'°';
        }else if(l?.antiGuling){
          const puncak=Math.acos(T.MathUtils.clamp(aktif.minZ,-1,1))/rad;
          hasil=(aktif.minZ<=0?'Terguling':'Tidak terguling')+' · puncak '+puncak.toFixed(1)+'°';
        }else if(a.jenis==='parkir'){
          hasil=(ok?'Tetap di tempat':'Bergeser')+' · '+geser.toFixed(1)+' mm';
        }else if(a.jenis==='tepi')hasil='Belum menyentuh lantai';
        else hasil=(l?(ok?'Lulus':'Gagal')+' · ':'')+geser.toFixed(1)+' mm · '+tegak.toFixed(1)+'°';
        aktif=null;
        if(roda.length&&a.jenis!=='miring'){jeda=true;return}
      }
    }
    seret?.();mj.mj_step(m,d);
    if(jatuh!==undefined&&aktif&&d.ncon&&d.xpos[3*aktif.i+2]<-.4){
      benturan=jatuh;hasil='Saat menyentuh lantai · '+jatuh.toFixed(2)+' m/s';aktif=null;
    }
  }
  return {m,d,id,posisi,rot,dunia,gaya,ulang,mulai,langkah,get jeda(){return jeda},get benturan(){return benturan},get hasil(){return hasil},get sudut(){return sudut},tutup(){d.delete();m.delete()}};
}
