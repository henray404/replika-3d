import * as T from 'three';
import {RoundedBoxGeometry} from 'a/geometries/RoundedBoxGeometry.js';
import {OrbitControls} from 'a/controls/OrbitControls.js';
import {mejaMM} from './mesin.js';
const V=T.Vector3;
function kayu(){
  const c=document.createElement('canvas');c.width=1536;c.height=1024;
  const g=c.getContext('2d');g.fillStyle='#d4ad82';g.fillRect(0,0,c.width,c.height);
  for(let i=0;i<6000;i++){
    const y=Math.random()*1024;
    g.strokeStyle=i%2?'#6829110c':'#fff8d816';g.lineWidth=Math.random()*1.6;
    g.beginPath();g.moveTo(0,y);
    for(let x=0;x<=1536;x+=24)g.lineTo(x,y+4*Math.sin(x/240+y/75)+Math.random()*2);
    g.stroke();
  }
  for(let y=0;y<1024;y+=128){g.fillStyle='#87573124';g.fillRect(0,y,1536,1)}
  const map=new T.CanvasTexture(c);map.colorSpace=T.SRGBColorSpace;map.anisotropy=8;return map;
}
export function ruang(area,config,diam){
  const r=new T.WebGLRenderer({antialias:true}),canvas=r.domElement;
  r.setPixelRatio(Math.min(devicePixelRatio,1.65));r.shadowMap.enabled=true;r.shadowMap.type=T.PCFShadowMap;
  area.prepend(canvas);
  const {lantai}=config,L=Math.max(...config.ukuran.toArray());
  const scene=new T.Scene(),cam=new T.PerspectiveCamera(39,1,.5,8000);
  if(lantai)cam.far=40*L;
  cam.up.set(0,0,1);
  const orbit=new OrbitControls(cam,canvas);orbit.maxPolarAngle=Math.PI*.498;orbit.maxDistance=2300;orbit.minDistance=30;
  if(lantai){orbit.minDistance=.05*L;orbit.maxDistance=16*L}
  // Layar dan bingkai HP hanya berjarak 0,075 mm. Pertahankan presisi
  // depth buffer saat kamera mundur agar keduanya tidak berkedip.
  orbit.addEventListener('change',()=>{
    cam.near=lantai?Math.max(.0002*L,orbit.getDistance()*.005):Math.max(.5,orbit.getDistance()*.01);
    cam.updateProjectionMatrix();
  });
  orbit.autoRotateSpeed=1.3;orbit.enableDamping=!diam;
  const buatan=new Set(),akar=new T.Group(),meja=new T.Group(),obj=[null,meja];
  scene.add(akar);akar.add(meja);
  function isi(parent,geo,color,x,y,z){
    const mat=new T.MeshStandardMaterial({color,roughness:.78}),o=new T.Mesh(geo,mat);
    o.castShadow=o.receiveShadow=true;o.position.set(x,y,z);parent.add(o);buatan.add(mat);return o;
  }
  const box=(p,x,y,z,a,b,c,col,d=0)=>isi(p,d?new RoundedBoxGeometry(a,b,c,2,d):new T.BoxGeometry(a,b,c),col,x,y,z);
  function sil(p,x,y,z,a,b,h,col){
    const o=isi(p,new T.CylinderGeometry(a,b,h,36),col,x,y,z);o.rotation.x=Math.PI/2;return o;
  }
  scene.background=new T.Color(0xebe6da);
  if(lantai){
    // Sambungan ubin pada tekstur saja. Di Z=0 tidak ada undakan.
    const c=document.createElement('canvas');c.width=c.height=512;
    const ctx=c.getContext('2d');ctx.fillStyle='#dfd6c8';ctx.fillRect(0,0,512,512);
    ctx.fillStyle='#c6baaa';ctx.fillRect(0,0,512,2);ctx.fillRect(0,0,2,512);
    const map=new T.CanvasTexture(c);map.colorSpace=T.SRGBColorSpace;
    map.wrapS=map.wrapT=T.RepeatWrapping;map.repeat.set(600,600);map.anisotropy=8;
    const bidang=isi(meja,new T.PlaneGeometry(100*L,100*L),0xffffff,0,0,0);
    bidang.castShadow=false;bidang.material.map=map;
    scene.fog=new T.Fog(scene.background,8*L,30*L);
  }else{
    const map=kayu();box(meja,0,0,-mejaMM[2]/2,...mejaMM,0xffffff,4).material.map=map;
    box(scene,0,500,240,2600,30,2200,0xe9e4d6);
    box(scene,-735,0,240,30,3200,2200,0xc4cfc8);
    box(scene,0,0,-760,4000,4000,40,0x96715b);
    for(const x of [-580,580])for(const y of [-350,350])box(meja,x,y,-387,55,55,702,0x484848);
    // Buku bersampul kain dan pot sukulen
    for(let i=0;i<2;i++){
      const g=new T.Group();meja.add(g);g.position.set(-251,198,i*29);g.rotation.z=.17-i*.24;
      const c=i?0x416760:0xa05533;
      for(const z of [1,28])box(g,0,0,z,218,144,2,c,1);
      box(g,1,0,14,213,139,25,0xffefd3);box(g,-108,0,14,3,144,28,c);
      box(g,-55,0,29.2,3,144,.5,0xb39c6e);
    }
    sil(meja,-241,207,100,54,39,84,0xb76643);sil(meja,-241,207,143,49,49,3,0x533522);
    for(let i=0;i<30;i++){
      const a=i*2.4,l=25+i*1.45,u=new V(Math.cos(a),Math.sin(a),.35+i%5*.32).normalize();
      const o=isi(meja,new T.SphereGeometry(1,14,10),[0x597747,0x76985c,0x41684b][i%3],-241,207,143);
      o.position.addScaledVector(u,l*.68);o.scale.set(15,8,l);o.quaternion.setFromUnitVectors(new V(0,0,1),u);
    }
    sil(meja,203,187,53,44,40,106,0x436871);sil(meja,203,187,106,40,40,2,0x234147);
    for(let i=0;i<8;i++){
      const x=203+28*Math.sin(i*3.9),y=187+22*Math.cos(i*3.9);
      const o=sil(meja,x,y,128+i*4,4,4,83,[0xebae42,0x964035,0xe9d8bd][i%3]);o.rotation.z=(x-203)*.01;
    }
  }
  const sun=new T.DirectionalLight(0xffebcf,2.05);sun.position.set(-310,-255,530);sun.castShadow=true;
  Object.assign(sun.shadow.camera,{left:-380,right:380,top:380,bottom:-380,near:10,far:1500});
  sun.shadow.mapSize.set(1024,1024);sun.shadow.bias=-.00018;sun.shadow.normalBias=.18;sun.shadow.radius=3;
  if(lantai){
    sun.shadow.mapSize.set(2048,2048);sun.shadow.normalBias=L*.00045;
    // Bias relatif terhadap rentang kedalaman bayangan yang mengikuti L.
    sun.shadow.bias=-.00008;
    Object.assign(sun.shadow.camera,{left:-1.2*L,right:1.2*L,top:1.2*L,bottom:-1.2*L,near:.05*L,far:5*L});
    sun.shadow.camera.updateProjectionMatrix();
    scene.add(sun.target);
  }
  if(!lantai&&config.bodies.some(b=>b.o.sendi?.induk))scene.add(sun.target);
  scene.add(sun,new T.HemisphereLight(0xfff8ee,0xc5d4e5,1.72));
  // Renderer memasang pendengar dispose pada material dan tekstur.
  // Jangan menahannya di material editor yang dipakai bersama oleh salin().
  const salinan=new Map(),tekstur=new Map();
  function bahan(m){
    if(!salinan.has(m)){
      const b=m.clone();salinan.set(m,b);buatan.add(b);
      for(const k of Object.keys(b))if(b[k]?.isTexture){
        const t=b[k];if(!tekstur.has(t))tekstur.set(t,t.clone());
        b[k]=tekstur.get(t);
      }
    }
    return salinan.get(m);
  }
  for(const {o,p} of config.bodies){
    const g=new T.Group();obj.push(g);akar.add(g);
    if(p)for(const part of p){g.add(part);part.traverse(x=>{if(x.isMesh){x.material=Array.isArray(x.material)?x.material.map(bahan):bahan(x.material);x.castShadow=x.receiveShadow=true}})}
    else{
      const [x,y,z]=o.ukuran;
      if(o.jenis==='hp'){
        box(g,0,0,0,x,z,y,0x32383f,4);
        box(g,0,-z/2,0,x-3,.45,y-3,0x101419,.2);
        const screen=box(g,0,-z/2-.3,0,x-6,.25,y-8,0xffffff);
        const c=document.createElement('canvas');c.width=300;c.height=640;
        const ctx=c.getContext('2d'),grad=ctx.createLinearGradient(0,0,280,580);
        grad.addColorStop(0,'#153451');grad.addColorStop(.6,'#82bece');grad.addColorStop(1,'#ffbb83');
        ctx.fillStyle=grad;ctx.fillRect(0,0,300,640);ctx.fillStyle='#15456577';ctx.beginPath();ctx.arc(80,605,223,0,7);ctx.fill();
        ctx.fillStyle='white';ctx.font='65px system-ui';ctx.textAlign='center';ctx.fillText('09:41',150,135);
        const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;
        screen.geometry.dispose();screen.geometry=new T.PlaneGeometry(x-6,y-8);screen.rotation.x=Math.PI/2;screen.material.map=tex;
        box(g,0,-z/2-.6,y/2-8,x*.24,.7,3,0x111111,1);
      }else if(o.jenis==='bola')isi(g,new T.SphereGeometry(x/2,32,20),0x41778d,0,0,0);
      else if(o.jenis==='silinder')sil(g,0,0,0,x/2,x/2,z,0xc98042);
      else box(g,0,0,0,x,y,z,0x46857f);
    }
  }
  const batas=new T.Box3();
  config.bodies.forEach(({pos},i)=>{obj[i+2].position.fromArray(pos);batas.expandByObject(obj[i+2],true)});
  const pusat=batas.getCenter(new V()),size=batas.getSize(new V()),lebar=Math.max(size.x,size.y,size.z,45);
  if(lantai){
    sun.target.position.copy(pusat);
    sun.position.normalize().multiplyScalar(2.5*L).add(pusat);
    meja.children[0].position.set(pusat.x,pusat.y,0);
  }
  const ikut=new V(),bersendi=config.bodies.some(b=>b.o.sendi?.induk);
  function awal(){
    sun.position.sub(ikut);sun.target.position.sub(ikut);ikut.set(0,0,0);
    if(lantai){
      const arah=new V(.72,-1,.44).normalize();
      const kanan=new V().crossVectors(cam.up,arah).normalize(),atas=new V().crossVectors(arah,kanan);
      const tan=Math.tan(cam.fov*Math.PI/360);
      let jarak=0;
      // Untuk tiap sudut kotak, kurangi jarak yang hilang akibat perspektif.
      for(const x of [-.5,.5])for(const y of [-.5,.5])for(const z of [-.5,.5]){
        const v=new V(x,y,z).multiply(size);
        jarak=Math.max(jarak,v.dot(arah)+Math.max(Math.abs(v.dot(kanan))/cam.aspect/.88,Math.abs(v.dot(atas))/.74)/tan);
      }
      orbit.target.copy(pusat);orbit.maxDistance=Math.max(16*L,jarak*1.5);
      cam.position.copy(pusat).addScaledVector(arah,jarak);
      orbit.update();return;
    }
    orbit.target.copy(pusat);cam.position.copy(pusat).addScaledVector(new V(.57,-1,.48).normalize(),lebar*Math.max(2.28,1.93/cam.aspect)*(bersendi?1.10:1));orbit.update();
  }
  function ukuran(){const w=area.clientWidth||1,h=area.clientHeight||1;r.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();awal()}
  const ro=new ResizeObserver(ukuran);ro.observe(area);ukuran();
  function gambar(s){
    akar.rotation.x=s.sudut;
    for(let i=1;i<obj.length;i++){obj[i].position.copy(s.posisi(i));obj[i].quaternion.copy(s.rot(i))}
    if(bersendi){
      // Ikuti perpindahan percobaan, tanpa mengubah putaran manual kamera.
      const tujuan=new V();
      // Biarkan geseran kecil terlihat, ikuti sisanya agar model tidak terpotong.
      if(!config.beroda){
        tujuan.copy(obj[2].position).sub(new V(...config.bodies[0].pos));
        tujuan.x-=T.MathUtils.clamp(tujuan.x,-.05*L,.05*L);
        if(tujuan.y> -340)tujuan.y-=T.MathUtils.clamp(tujuan.y,-.05*L,.05*L);
      }
      if(config.beroda)tujuan.copy(obj[2].position).sub(new V(...config.bodies[0].pos)).applyAxisAngle(new V(1,0,0),s.sudut);
      const delta=tujuan.clone().sub(ikut);
      cam.position.add(delta);orbit.target.add(delta);ikut.copy(tujuan);
      sun.position.add(delta);sun.target.position.add(delta);
    }
    if(lantai){
      // Lantai selalu melampaui jarak pandang, juga setelah kamera digeser.
      const langkah=L/6;
      meja.children[0].position.set(...[orbit.target.x,orbit.target.y].map(x=>Math.round(x/langkah)*langkah),0);
    }
    orbit.update();r.render(scene,cam);
  }
  function tutup(){
    ro.disconnect();orbit.dispose();sun.shadow.dispose();
    scene.traverse(o=>o.geometry?.dispose());for(const m of buatan){m.map?.dispose();m.dispose()}
    for(const t of tekstur.values())t.dispose();r.dispose();r.forceContextLoss();canvas.remove();
  }
  return {obj,akar,gambar,awal,tutup,canvas,cam,orbit};
}
