import * as T from 'three';
import {baca,mesin,muat,dt} from './mesin.js';
import {ruang} from './ruang.js';

export function bukaCoba({wadah,model,versi,dir,m,post,diam,uji,contoh=false}){
  const ac=new AbortController(),{signal}=ac;
  function el(parent,tag,kelas='',text=''){
    const e=document.createElement(tag);e.className=kelas;e.textContent=text;parent.append(e);return e;
  }
  const root=el(wadah,'div','coba'),css=el(root,'link'),area=el(root,'div','arena'),data=el(root,'div','data'),info=el(data,'div','info','Menyiapkan simulasi…');
  css.rel='stylesheet';css.href=new URL('./coba.css',import.meta.url);
  info.role='status';
  function tombol(parent,text,fn,kelas=''){
    const b=el(parent,'button',kelas,text);b.onclick=fn;return b;
  }
  let s,r,audio,raf,tarik,config,diamSuara=true,aksi='',rusak=false;
  async function ambil(){
    try{
      if(!contoh){
        const list=await (await fetch(dir,{signal,cache:'no-store'})).text();
        if(list.includes('Directory listing')&&!/href="coba\.json"/i.test(list))return;
      }
      const res=await fetch(contoh?new URL('./contoh-dudukan-hp.json',import.meta.url):dir+'coba.json',{signal,cache:'no-store'});
      if(res.status===404)return;
      if(res.ok){const str=await res.text();if(str.length<100000)return baca(model,JSON.parse(str))}
      rusak=true;
    }catch{rusak=true}
  }
  function standar(){
    const cfg=baca(model,{aksi:[
      {nama:'Dorong',jenis:'dorong',id:'model',N:2,arah:[1,0,0],detik:.1,lulus:{tegak:35}},
      {nama:'Jatuhkan',jenis:'jatuh',id:'model',mm:100,lulus:{tegak:35}}
    ]});
    if(cfg.lantai){
      const [dorong,jatuh]=cfg.aksi,{x,y,z}=cfg.ukuran;
      const berat=cfg.bodies[0].data.massa*9.81;
      dorong.N=.65*berat;dorong.detik=.2;
      jatuh.mm=Math.min(100,.05*z,1e6/berat);
      const tegak=Math.min(35,Math.atan2(.1*Math.min(x,y),z)*180/Math.PI);
      dorong.lulus={tegak,geser:.02*Math.max(x,y)};
      jatuh.lulus={tegak,geser:.01*Math.max(x,y)};
    }
    return cfg;
  }
  function siap([mj,c]){
    if(signal.aborted)return;
    try{s=mesin(mj,config=c??standar())}
    catch(e){if(!c)throw e;rusak=true;c=null;s=mesin(mj,config=standar())}
    r=ruang(area,config,diam);
    const {cam,canvas,orbit,obj,akar}=r,atas=el(area,'div','bar atas'),bawah=el(area,'div','bar bawah');
    tombol(atas,'Posisi awal',()=>{orbit.autoRotate=false;putar.setAttribute('aria-pressed',false);r.awal()});
    const putar=tombol(atas,'Putar',()=>putar.setAttribute('aria-pressed',orbit.autoRotate=!orbit.autoRotate));
    tombol(bawah,'Ulang',()=>{
      s.ulang();aksi='';tarik=null;orbit.enabled=true;
      if(pilihan)for(const b of pilihan.children)b.ariaPressed=false;
      for(const x of miring){setel(x,x[2]);if(config.beroda)s.mulai(x[0])}
    });
    const suara=tombol(bawah,'Suara mati',()=>{
      audio??=new AudioContext();audio.resume();diamSuara=!diamSuara;
      suara.textContent=diamSuara?'Suara mati':'Suara aktif';suara.setAttribute('aria-pressed',!diamSuara);
    });
    const form=el(area,'div','form'),note=el(form,'textarea');form.hidden=true;note.rows=3;note.maxLength=900;note.placeholder='Apa yang perlu diubah?';
    function ubah(teks){form.hidden=false;note.value=teks;note.focus()}
    tombol(bawah,'Ubah',()=>ubah(''));tombol(form,'Batal',()=>form.hidden=true);
    const kirim=tombol(form,'Kirim',async()=>{
      if(!note.value.trim())return note.focus();
      kirim.disabled=true;
      try{
        r.gambar(s);
        const state={aksi,hasil:s.hasil,derajat:s.sudut*180/Math.PI,detik:s.d.time,benda:config.bodies.map(({o},i)=>[o.id,o.gram,s.posisi(i+2).toArray(),s.rot(i+2).toArray()])};
        const teks=note.value+'\nPerkiraan Coba (mm, kuaternion xyzw) '+JSON.stringify(state,(_,v)=>typeof v==='number'?+v.toFixed(4):v);
        await post('/ubah',{m,versi,teks:teks.slice(0,2000),gambar:canvas.toDataURL(),part:[]});
        form.hidden=true;aksi='Terkirim';note.value='';
      }catch{kirim.textContent='Kirim lagi'}finally{kirim.disabled=false}
    },'minta');
    if(!c)tombol(data,'Minta AI siapkan percobaannya',()=>ubah('Buat coba.json untuk proyek ini sesuai coba/FORMAT.md.'),'minta');
    const pins=new Map(),miring=[];
    const setel=([a,input],v)=>{a.derajat=v;input.value=v;input.nextSibling.textContent=v+'°'};
    const pilihan=config.bodies.some(b=>b.o.sendi?.induk)?el(data,'div','percobaan'):null;
    function jalankan(a){
      aksi=a.nama;
      // Dorong berjalan di lantai datar. Parkir sesudahnya kembali ke tanjakan semula.
      if(config.beroda)for(const x of miring){
        if(a.jenis==='dorong'){x[3]??=x[0].derajat;setel(x,0)}
        else if(a.jenis==='parkir'&&x[3]!=null){setel(x,x[3]);x[3]=null;s.mulai(x[0])}
      }
      s.mulai(a);
      if(pilihan)for(const b of pilihan.children)b.ariaPressed=b.textContent===a.nama;
    }
    for(const a of config.aksi){
      if(config.slider.some(b=>config.aksi[b.aksi]===a&&a.jenis==='miring'))continue;
      if(pilihan){tombol(pilihan,a.nama,()=>jalankan(a));continue}
      const i=s.id(a.id);
      if(!pins.has(i)){
        const g=obj[i],p=i===1?new T.Vector3(-85,-60,0):g.worldToLocal(new T.Box3().setFromObject(g,true).getCenter(new T.Vector3()));
        pins.set(i,{p,menu:el(area,'div','pin'),line:el(area,'div','garis')});
      }
      tombol(pins.get(i).menu,a.nama,()=>jalankan(a));
    }
    for(const b of config.slider){
      const a=b.benda?config.benda.find(x=>x.id===b.benda):config.aksi[b.aksi],key=b.nilai;
      const label=el(data,'label','',b.nama),input=el(label,'input'),out=el(label,'output');
      Object.assign(input,{type:'range',min:b.min,max:b.max,step:b.langkah??1,value:a[key]});
      const tampil=()=>out.textContent=input.value+({gram:' g',N:' N',mm:' mm',derajat:'°'})[key];tampil();
      input.oninput=()=>{tampil();a[key]=+input.value;if(a.jenis==='miring'){for(const x of miring)if(x[0]===a)x[3]=null;jalankan(a)}};
      if(a.jenis==='miring'){
        miring.push([a,input,a.derajat,null]);
        if(config.beroda)jalankan(a);
      }
      if(b.benda)input.onchange=()=>{
        const lama=s;s=mesin(mj,config);lama.tutup();for(const [a] of miring)jalankan(a);
      };
    }
    const ray=new T.Raycaster(),bidang=new T.Plane(),V=T.Vector3;
    function tunjuk(e){
      const b=canvas.getBoundingClientRect();
      ray.setFromCamera({x:(e.clientX-b.left)*2/b.width-1,y:1-(e.clientY-b.top)*2/b.height},cam);
    }
    canvas.addEventListener('pointerdown',e=>{
      if(e.button||tarik)return;
      tunjuk(e);const hit=ray.intersectObjects(obj.slice(2))[0];if(!hit)return;
      let g=hit.object;while(g.parent!==akar)g=g.parent;
      bidang.setFromNormalAndCoplanarPoint(cam.getWorldDirection(new V()),hit.point);
      tarik={i:obj.indexOf(g),lokal:g.worldToLocal(hit.point.clone()),target:akar.worldToLocal(hit.point),N:0,pointer:e.pointerId};
      orbit.enabled=false;canvas.setPointerCapture(e.pointerId);e.stopImmediatePropagation();
    },{capture:true,signal});
    canvas.addEventListener('pointermove',e=>{
      if(tarik?.pointer!==e.pointerId)return;tunjuk(e);
      const p=ray.ray.intersectPlane(bidang,new V());if(p)tarik.target=akar.worldToLocal(p);
    },{signal});
    canvas.addEventListener('lostpointercapture',()=>{tarik=null;orbit.enabled=true},{signal});
    function pegas(){
      const {i,lokal,target,last}=tarik,p=s.dunia(i,lokal),massa=s.m.body_mass[i];
      const f=target.clone().sub(p).multiplyScalar(massa*.55);
      if(last)f.addScaledVector(p.clone().sub(last),-massa*28);
      f.clampLength(0,config.lantai?massa*15:Math.min(80,massa*70));tarik.last=p;tarik.N=f.length();s.gaya(i,f,p);
    }
    function letak(){
      if(!pins.size)return;
      const w=area.clientWidth,h=area.clientHeight;
      for(const [i,{p,menu,line}] of pins){
        const v=obj[i].localToWorld(p.clone()).project(cam),x=(1+v.x)*w/2,y=(1-v.y)*h/2;
        const kanan=i!==1,a=menu.offsetWidth,b=menu.offsetHeight;
        const u=Math.max(7,Math.min(w-a-7,x+(kanan?Math.min(108,w*.2):-a-45)));
        const z=Math.max(55,Math.min(h-b-57,config.lantai?y-h*.24-b/2:y-b/2+(kanan?-38:22)));
        menu.style.left=u+'px';menu.style.top=z+'px';
        const dx=u+(kanan?0:a)-x,dy=z+b/2-y;
        Object.assign(line.style,{left:x+'px',top:y+'px',width:Math.hypot(dx,dy)+'px',transform:'rotate('+Math.atan2(dy,dx)+'rad)'});
      }
    }
    let lalu=0,sisa=0,akhir=0;
    function loop(t){
      sisa+=lalu?Math.max(0,Math.min(.25,(t-lalu)/1000)):0;lalu=t;
      while(sisa>=dt){
        const n=s.d.ncon;s.langkah(tarik?pegas:null);sisa-=dt;
        if(!diamSuara&&s.d.ncon>n&&t-akhir>120&&s.d.qvel.some(x=>Math.abs(x)>.12)){
          akhir=t;const o=audio.createOscillator(),g=audio.createGain(),now=audio.currentTime;
          o.frequency.value=230;o.frequency.exponentialRampToValueAtTime(75,now+.055);
          g.gain.value=.13;g.gain.exponentialRampToValueAtTime(.0001,now+.08);
          o.connect(g).connect(audio.destination);o.start();o.stop(now+.09);
        }
      }
      r.gambar(s);letak();
      const teks=(rusak?'Data rusak · ':'')+'Perkiraan · '+(tarik?tarik.N.toFixed(2)+' N':aksi==='Terkirim'?aksi:s.hasil||'Seret benda untuk mencoba');
      if(info.textContent!==teks)info.textContent=teks;
      raf=requestAnimationFrame(loop);
    }
    if(uji)uji.coba=()=>({s,r,config});
    raf=requestAnimationFrame(loop);
  }
  Promise.all([muat(),ambil()]).then(siap).catch(e=>{if(!signal.aborted){info.textContent='Simulasi belum bisa dimuat.';if(uji)uji.galat=String(e)}});
  return {tutup(){
    if(signal.aborted)return;
    ac.abort();cancelAnimationFrame(raf);audio?.close();r?.tutup();s?.tutup();root.replaceChildren();root.remove();r=s=config=tarik=null;
    if(uji)delete uji.coba;
  }};
}
