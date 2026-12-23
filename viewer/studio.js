import * as T from 'three';
import { RoomEnvironment } from 'a/environments/RoomEnvironment.js';
import { OrbitControls } from 'a/controls/OrbitControls.js';
import { baca, cekModel, glb, salin } from './berkas.js';

const $=id=>document.getElementById(id), angka=n=>+n.toFixed(5);
const xyz=v=>v.toArray().map((n,i)=>'XYZ'[i]+' '+angka(n)).join(', ');
const ukuran=g=>cekModel(g).map(n=>+n.toFixed(3)).join(' × ')+' mm';
// Sorotan hanya ada di shader pratinjau. GLB tetap memakai warna dan peta asli.
function beriSorotan(part) {
  const dipilih={value:0};
  for(const mesh of part.children){
    const bahan=m=>{
      const b=m.clone();
      b.onBeforeCompile=h=>{
        h.uniforms.pilihan=dipilih;
        h.fragmentShader='uniform float pilihan;\n'+h.fragmentShader.replace('#include <dithering_fragment>',
          `#include <dithering_fragment>
           float terang=dot(gl_FragColor.rgb,vec3(.3,.6,.1));
           float cahaya=.53+.69*terang;
           #ifdef STANDARD
             cahaya*=.63+.52*max(normal.z,0.);
           #endif
           gl_FragColor.rgb=mix(gl_FragColor.rgb,vec3(.247,.459,.796)*cahaya,pilihan);`);
      };
      return b;
    };
    mesh.material=Array.isArray(mesh.material)?mesh.material.map(bahan):bahan(mesh.material);
  }
  return dipilih;
}
const satuan={1:'mm',10:'cm',25.4:'inci',1000:'m'};
let renderer, pantulan;
function aman(n) {
  const dot=n.lastIndexOf('.');
  return (n.slice(0,dot).replace(/[^\w .()+-]/g,'_').replace(/^[^\w(]+/,'').slice(0,86)||'model')+n.slice(dot);
}
function bidangDari(hit) {
  const n=hit.face.normal.clone().applyNormalMatrix(new T.Matrix3().getNormalMatrix(hit.object.matrixWorld));
  const x=Math.abs(n.x)<.95?new T.Vector3(1,0,0):new T.Vector3(0,1,0);
  x.projectOnPlane(n).normalize();
  return {n,x,y:new T.Vector3().crossVectors(n,x),pusat:hit.point.clone(),mesh:hit.object};
}
function pivot(p) {
  const posisi=new T.Box3().setFromObject(p,true).getCenter(new T.Vector3());
  p.position.copy(posisi);
  p.children.forEach(x=>x.geometry.translate(-posisi.x,-posisi.y,-posisi.z));
}
export async function bukaStudio({file,v,p,asli,post,disimpan}) {
  const dlg=$('studio'), ruang=$('layar-studio'), simpan=$('jadikan'), impor=!!file;
  const pesan=t=>$('pesan-studio').textContent=t;
  const petunjuk=t=>$('petunjuk').textContent=t;
  const ext=file?.name.split('.').pop().toLowerCase();
  let bytes,model,aktif,gizmo,helper,mode=0,sketsa,start,penanda,seret=false,aksiAwal,proses=true,tutup=false;
  const riwayat=[], unit=$('unit');
  if(dlg.open)return;
  $('kontrol').onsubmit=e=>e.preventDefault();
  $('manual').hidden=impor;$('impor').hidden=!impor;
  $('nama-studio').textContent=impor?file.name:'Edit manual · '+v;
  $('dimensi').textContent='';$('sasaran').replaceChildren();$('parameter').replaceChildren();
  $('sketsa').selectedIndex=0;
  unit.disabled=['3mf','step','stp'].includes(ext);
  unit.parentElement.hidden=unit.disabled;
  unit.value=ext==='glb'?'1000':'1';
  simpan.disabled=true;pesan('');petunjuk('Membaca model…');
  dlg.showModal();
  const dunia=new T.Scene(), cam=new T.PerspectiveCamera(35,1,.001,1e6);
  cam.up.set(0,0,1);
  renderer ||= new T.WebGLRenderer({antialias:true,alpha:true});
  const R=renderer,D=R.domElement;
  R.toneMapping=T.ACESFilmicToneMapping;
  if(!pantulan) {
    const sumber=new RoomEnvironment(), pmrem=new T.PMREMGenerator(R);
    pantulan=pmrem.fromScene(sumber,.03).texture;
    sumber.dispose();pmrem.dispose();
  }
  dunia.environment=pantulan;dunia.environmentIntensity=.6;dunia.environmentRotation.x=Math.PI/2;
  ruang.prepend(D);R.setPixelRatio(Math.min(devicePixelRatio,2));
  const lampu=new T.DirectionalLight(0xffffff,2.4);
  lampu.position.set(-2,-2,4);dunia.add(lampu);
  const orbit=new OrbitControls(cam,D);
  const stop=new AbortController();
  const bind=(el,ev,fn,extra={})=>el.addEventListener(ev,fn,{signal:stop.signal,...extra});
  const sorotan=new Map();
  let kisi;
  // Gunakan kedalaman batas model sepanjang arah kamera, termasuk saat diputar.
  const batas=new T.Box3(), pusat=new T.Vector3(), separuh=new T.Vector3(), arah=new T.Vector3();
  function rentang(){
    if(!model)return;
    batas.setFromObject(model);
    batas.getCenter(pusat);batas.getSize(separuh).multiplyScalar(.5);
    cam.getWorldDirection(arah);
    const jarak=pusat.sub(cam.position).dot(arah);
    const radius=Math.abs(arah.x)*separuh.x+Math.abs(arah.y)*separuh.y+Math.abs(arah.z)*separuh.z;
    const d=separuh.length();
    cam.near=Math.max(d*1e-6, (jarak-radius)*.8, Math.min(orbit.getDistance()*.025,d*.002));
    cam.far=Math.max(cam.near*2,jarak+3*d,orbit.getDistance()*1.5);
    cam.updateProjectionMatrix();
  }
  function gambarKisi() {
    if(!model)return;
    kisi?.removeFromParent();kisi?.geometry.dispose();kisi?.material.dispose();
    const b=new T.Box3().setFromObject(model,true),d=b.getSize(new T.Vector3()).length();
    kisi=new T.GridHelper(d*1.6,28,0xbc5d42,0xbababa);
    kisi.rotation.x=Math.PI/2;
    kisi.position.copy(b.getCenter(new T.Vector3()));kisi.position.z=b.min.z-d*.006;
    kisi.material.transparent=true;kisi.material.opacity=.28;kisi.material.depthWrite=false;
    dunia.add(kisi);
  }
  const muat=()=>{
    if(!model)return;
    const bb=new T.Box3().setFromObject(model,true);
    const size=bb.getSize(new T.Vector3()).length(), tengah=bb.getCenter(new T.Vector3());
    const d=size*.58/Math.sin(cam.fov*Math.PI/360)/Math.min(1,cam.aspect);
    orbit.target.copy(tengah);
    orbit.minDistance=size*.0001;
    cam.position.copy(tengah).addScaledVector(new T.Vector3(.45,-1,.85).normalize(),d);
    cam.updateProjectionMatrix();orbit.update();
  };
  let lebar=0;
  const resize=new ResizeObserver(()=>{
    const w=ruang.clientWidth,h=ruang.clientHeight;
    if(!w||!h)return;
    R.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix();
    // Pesan koordinat dapat mengubah tinggi formulir saat sedang menggambar.
    if(!seret && w!==lebar)muat();
    lebar=w;
  });
  resize.observe(ruang);
  R.setAnimationLoop(()=>{orbit.update();rentang();R.render(dunia,cam)});
  const belum=()=>!impor&&(riwayat.length||sketsa||mode!==2&&nilai().some(x=>x!==0));
  function keluar(paksa=false){
    if(!paksa && (simpan.textContent==='Menyimpan…'||(belum()&&!confirm('Buang perubahan yang belum disimpan?'))))return;
    tutup=true;resize.disconnect();stop.abort();gizmo?.dispose();orbit.dispose();R.setAnimationLoop(null);
    kisi?.geometry.dispose();kisi?.material.dispose();
    dunia.traverse(x=>{if(x.isMesh){x.geometry.dispose();for(const m of [].concat(x.material))m.dispose()}});
    D.remove();dlg.close();
  }
  $('keluar').onclick=()=>keluar();
  dlg.oncancel=e=>{e.preventDefault();keluar()};
  bind(window,'beforeunload',e=>{if(belum()){e.preventDefault();e.returnValue=''}});
  try{
    if(impor){
      if(!file.size||file.size>=400000000)throw Error('File kosong atau melebihi batas 400 MB.');
      bytes=await file.arrayBuffer();
      model=await baca(bytes,ext);
    } else {
      const [g,{TransformControls}]=await Promise.all([asli(v),import('a/controls/TransformControls.js')]);
      if(tutup)return;
      model=salin(g);
      for(const o of model.children){pivot(o);sorotan.set(o,beriSorotan(o))}
      gizmo=new TransformControls(cam,D);helper=gizmo.getHelper();dunia.add(helper);
      gizmo.setSize(.7);
    }
    if(tutup)return;
    dunia.add(model);if(!impor)gambarKisi();muat();proses=false;
  } catch(err){
    if(tutup)return;
    keluar(true);throw Error((impor?'File tidak bisa dibuka. ':'Edit belum tersedia. ')+err.message);
  }
  function sesuaikan(){
    model.scale.setScalar(+unit.value/(ext==='glb'?1000:1));
    $('dimensi').textContent=ukuran(model)+' · '+model.children.length+' part';
    gambarKisi();muat();
  }
  function nilai(){return [...$('parameter').children].map(l=>l.lastElementChild.valueAsNumber)}
  function isi(i,x){$('parameter').children[i].lastElementChild.value=angka(x)}
  function hapusSketsa(){
    sketsa=start=null;
    if(penanda){penanda.removeFromParent();penanda.geometry.dispose();penanda.material.dispose();penanda=null}
  }
  function status(){
    $('mundur').disabled=!riwayat.length||proses;
    simpan.disabled=proses||(!impor&&!riwayat.length);
    $('terapkan').disabled=proses;
    pesan(riwayat.at(-1)?.teks||'');
  }
  function kolom(){
    const label=mode===2?($('sketsa').selectedIndex?['Lebar','Tinggi','Dalam ±']:['Diameter','Dalam ±']):['X','Y','Z'];
    $('parameter').replaceChildren(...label.map((n,i)=>{
      const l=document.createElement('label'),input=document.createElement('input');
      Object.assign(input,{type:'number',step:'any',required:true,value:mode===2?(i===label.length-1?-2:5):0});
      if(mode===2&&i<label.length-1)input.min=.00001;
      l.append(n+(mode===1?' °':' mm'),input);return l;
    }));
  }
  function tandaiAktif(){
    for(const [o,u] of sorotan)u.value=o===aktif ? .86 : 0;
  }
  function atur(n){
    mode=n;hapusSketsa();kolom();orbit.enabled=true;orbit.enableRotate=true;
    tandaiAktif();
    [...$('operasi').children].forEach((b,i)=>b.ariaPressed=i===n);
    $('pola').hidden=n!==2;
    gizmo.detach();gizmo.enabled=n!==2;
    if(n!==2){gizmo.setMode(n?'rotate':'translate');gizmo.attach(aktif)}
    petunjuk(n===2?'Tarik di part untuk menggambar. Tarik ruang kosong untuk memutar. Roda atau cubit untuk zoom.':'Tarik sumbu atau isi angka, lalu Terapkan.');
    status();
  }
  function pilih(){
    aktif=model.children[$('sasaran').selectedIndex];
    atur(mode);
  }
  function catat(teks,undo){
    riwayat.push({teks:aktif.name+' '+teks,undo,part:aktif});
    atur(mode);
  }
  function gerak(awal, input){
    const target=aktif, posisi=awal.position, q=awal.quaternion;
    const delta=target.position.clone().sub(posisi), rot=target.quaternion.clone().multiply(q.clone().invert());
    const sudut=new T.Euler().setFromQuaternion(rot,'XYZ');
    const nilaiRot=new T.Vector3(sudut.x,sudut.y,sudut.z).multiplyScalar(180/Math.PI);
    if(delta.length()<1e-9 && nilaiRot.length()<1e-9)return;
    const dim=input|| (mode?nilaiRot:delta).toArray().map(angka);
    const teks=dim.map((x,i)=>x?'XYZ'[i]+' '+x+(mode?'°':' mm'):'').filter(Boolean).join(', ');
    catat((mode?'putar ':'geser ')+teks,()=>{
      target.position.copy(posisi);target.quaternion.copy(q);
    });
  }
  const awal=()=>({position:aktif.position.clone(),quaternion:aktif.quaternion.clone()});
  function ray(e){
    const r=new T.Raycaster(), b=D.getBoundingClientRect();
    r.setFromCamera(new T.Vector2((e.clientX-b.left)/b.width*2-1,1-(e.clientY-b.top)/b.height*2),cam);
    return r;
  }
  function gambar(){
    if(!sketsa)return;
    const [w,h]=nilai(), kotak=$('sketsa').selectedIndex===1;
    if(!(w>0)||kotak&&!(h>0))return;
    const {pusat,x,y}=sketsa,points=[];
    for(let i=0;i<(kotak?4:64);i++){
      const a=i*Math.PI/32;
      points.push(pusat.clone().addScaledVector(x,w*.5*(kotak?(i<2?1:-1):Math.cos(a))).addScaledVector(y,kotak?h*.5*(i===0||i===3?1:-1):w*.5*Math.sin(a)));
    }
    if(!penanda){
      penanda=new T.LineLoop(new T.BufferGeometry(),new T.LineBasicMaterial({color:0xff5724,depthTest:false}));
      penanda.renderOrder=1000;dunia.add(penanda);
    }
    penanda.geometry.dispose();penanda.geometry=new T.BufferGeometry().setFromPoints(points);
  }
  if(impor){
    unit.onchange=sesuaikan;sesuaikan();
    petunjuk(unit.disabled?'Satuan mengikuti file.':'Periksa ukuran sebelum menyimpan.');
    simpan.disabled=false;
  } else {
    $('sasaran').replaceChildren(...model.children.map(o=>new Option(o.name,o.name)));
    if(p)$('sasaran').value=p;
    $('sasaran').onchange=pilih;pilih();
    [...$('operasi').children].forEach((b,n)=>b.onclick=()=>{if(!proses)atur(n)});
    $('sketsa').onchange=()=>{kolom();gambar()};
    $('parameter').oninput=gambar;
    gizmo.addEventListener('dragging-changed',e=>{seret=e.value;orbit.enabled=!seret});
    gizmo.addEventListener('mouseDown',()=>aksiAwal=awal());
    gizmo.addEventListener('objectChange',()=>{
      if(!aksiAwal)return;
      const d=aktif.position.clone().sub(aksiAwal.position);
      const a=new T.Euler().setFromQuaternion(aktif.quaternion.clone().multiply(aksiAwal.quaternion.clone().invert()));
      (mode?[a.x,a.y,a.z].map(x=>x*180/Math.PI):d.toArray()).forEach((x,i)=>isi(i,x));
    });
    gizmo.addEventListener('mouseUp',()=>{if(aksiAwal)gerak(aksiAwal);aksiAwal=null});
    // Tangani sebelum OrbitControls, tetapi biarkan ia melacak kedua jari untuk zoom.
    const sentuhan=new Set();
    let sebelumCubit;
    function pulihkanCubit(){
      if(!sebelumCubit)return;
      hapusSketsa();
      aktif=sebelumCubit.aktif;sketsa=sebelumCubit.sketsa;
      $('sasaran').value=aktif.name;tandaiAktif();
      sebelumCubit.angka.forEach((x,i)=>$('parameter').children[i].lastElementChild.value=x);
      gambar();pesan(sebelumCubit.pesan);sebelumCubit=null;
    }
    bind(D,'pointerdown',e=>{
      if(mode!==2||proses||e.button!==0)return;
      sentuhan.add(e.pointerId);
      if(sentuhan.size>1){
        pulihkanCubit();
        orbit.enableRotate=true;
        return;
      }
      const hit=ray(e).intersectObject(model)[0];
      orbit.enableRotate=!hit;
      if(!hit)return;
      if(e.pointerType==='touch')sebelumCubit={aktif,sketsa,angka:[...$('parameter').querySelectorAll('input')].map(el=>el.value),pesan:$('pesan-studio').textContent};
      aktif=hit.object.parent;$('sasaran').value=aktif.name;
      tandaiAktif();
      hapusSketsa();sketsa=bidangDari(hit);
      start=new T.Plane().setFromNormalAndCoplanarPoint(sketsa.n,sketsa.pusat);
      D.setPointerCapture(e.pointerId);gambar();pesan(xyz(sketsa.pusat)+' mm');
    },{capture:true});
    bind(D,'pointermove',e=>{
      if(!start||!sketsa)return;
      const pt=ray(e).ray.intersectPlane(start,new T.Vector3());
      if(!pt)return;
      const d=pt.sub(sketsa.pusat);
      if($('sketsa').selectedIndex){
        isi(0,Math.abs(d.dot(sketsa.x))*2);isi(1,Math.abs(d.dot(sketsa.y))*2);
      }else isi(0,2*d.length());
      gambar();
    });
    for(const ev of ['pointerup','pointercancel','lostpointercapture'])bind(D,ev,e=>{
      if(!sentuhan.delete(e.pointerId))return;
      if(e.type==='pointercancel')pulihkanCubit();
      if(!sentuhan.size)sebelumCubit=null;
      start=null;orbit.enableRotate=true;
    });
    $('mundur').onclick=()=>{
      const a=riwayat.pop();if(!a)return;
      a.undo();$('sasaran').value=a.part.name;pilih();
    };
    $('kontrol').onsubmit=async e=>{
      e.preventDefault();if(proses)return;
      const a=nilai();
      if(!a.every(Number.isFinite))return;
      if(mode!==2){
        const asal=awal();
        if(mode===0)aktif.position.add(new T.Vector3(...a));
        else aktif.quaternion.premultiply(new T.Quaternion().setFromEuler(new T.Euler(...a.map(x=>x*Math.PI/180))));
        gerak(asal,a);return;
      }
      if(!sketsa)return pesan('Tandai dulu muka part yang mau diubah.');
      const dalam=a.at(-1),bulat=!$('sketsa').selectedIndex;
      if(!dalam)return pesan('Kedalaman tidak boleh nol.');
      proses=true;status();pesan('Menghitung bentuk…');$('sasaran').disabled=true;
      try{
        const {bentuk,kuas}=await import('./bentuk.js');
        if(tutup)return;
        const obj=sketsa.mesh,lama=obj.geometry;
        const brush=kuas(sketsa,bulat,a[0],a[1],dalam).applyMatrix4(obj.matrixWorld.clone().invert());
        obj.geometry=bentuk(lama,brush,dalam>0);
        const apa=(dalam>0?'tambah ':'potong ')+(bulat?'Ø'+a[0]:a[0]+' × '+a[1]);
        catat(apa+' mm sedalam '+Math.abs(dalam)+' mm ('+xyz(sketsa.pusat)+')',()=>{obj.geometry.dispose();obj.geometry=lama});
        a.forEach((x,i)=>isi(i,x));
      }catch(err){pesan(err.message)}
      finally{proses=false;$('sasaran').disabled=false;$('terapkan').disabled=false;$('mundur').disabled=!riwayat.length;simpan.disabled=!riwayat.length}
    };
  }
  simpan.onclick=async()=>{
    if(!impor&&(sketsa||mode!==2&&nilai().some(x=>x!==0)))return pesan('Terapkan angka atau bentuk dulu sebelum menyimpan.');
    proses=true;simpan.disabled=true;simpan.textContent='Menyimpan…';
    $('kontrol').inert=true;
    try{
      const langkah=riwayat.map(x=>x.teks);
      const teks=impor?'Impor '+file.name+(unit.disabled?'':' ('+satuan[unit.value]+')'):'Edit manual: '+langkah.join('; ');
      const data=await glb(model,langkah);
      const ringkas=teks.length>160&&!impor ? ('Edit manual: '+langkah.at(-1)+' · '+langkah.length+' langkah di GLB') : teks;
      if(impor)await post('/simpan',{nama:aman(file.name),ke:'impor'},bytes);
      const j=await post('/versi',{teks:ringkas},data);
      keluar(true);disimpan(j,impor?null:teks);
    }catch(err){pesan(err.message)}
    finally{proses=false;simpan.textContent='Jadikan versi baru';simpan.disabled=false;$('kontrol').inert=false}
  };
}
