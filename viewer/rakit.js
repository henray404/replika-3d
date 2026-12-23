import * as T from 'three';
import {OrbitControls} from 'a/controls/OrbitControls.js';
import {RoomEnvironment} from 'a/environments/RoomEnvironment.js';
import {ekspor} from './berkas.js';
import {bacaPanduan,daftarPart,tata,gram} from './rakit-model.js';

const $=id=>document.getElementById(id);
const printer=[
  ['Bambu A1 / P1 / X1',256,256,256],['Bambu A1 mini',180,180,180],
  ['Prusa MK4',250,210,220],['Ender 3',220,220,250],['Ukuran sendiri']
];
const dim=a=>a.map(x=>+x.toFixed(2)).join(' × ')+' mm';
function el(tag,teks,kelas){
  const e=document.createElement(tag);
  if(teks!=null)e.textContent=teks;
  if(kelas)e.className=kelas;
  return e;
}
function tombol(teks,fn,id,kelas){
  const e=el('button',teks,kelas);
  if(id)e.id=id;
  e.onclick=fn;
  return e;
}
function pelat([w,h]){
  const g=new T.Group();
  const alas=new T.Mesh(new T.BoxGeometry(w,h,1.6),new T.MeshBasicMaterial({color:0x55575d}));
  alas.position.set(w/2,h/2,-.86);g.add(alas);
  for(const utama of [true,false]){
    const titik=[];
    for(let x=0;x<=w;x+=5)if((x%25===0)===utama)titik.push(x,0,-.05,x,h,-.05);
    for(let y=0;y<=h;y+=5)if((y%25===0)===utama)titik.push(0,y,-.05,w,y,-.05);
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(titik,3));
    g.add(new T.LineSegments(geo,new T.LineBasicMaterial({color:0xffffff,transparent:true,opacity:utama?.28:.095})));
  }
  return g;
}

let renderer,pantulan;
function panggung(model){
  const ruang=$('panggung'),dunia=new T.Scene(),cam=new T.OrthographicCamera();
  renderer ||= new T.WebGLRenderer({antialias:true,alpha:true});
  const R=renderer;
  if(!pantulan){
    const pm=new T.PMREMGenerator(R),s=new RoomEnvironment();
    pantulan=pm.fromScene(s,.03).texture;s.dispose();pm.dispose();
  }
  dunia.environment=pantulan;dunia.environmentIntensity=.6;dunia.environmentRotation.x=Math.PI/2;
  const lampu=new T.DirectionalLight(0xffffff,2.4);
  lampu.position.set(-2,-2,4);dunia.add(lampu);
  R.toneMapping=T.ACESFilmicToneMapping;
  R.setPixelRatio(Math.min(2,devicePixelRatio));ruang.prepend(R.domElement);
  cam.up.set(0,0,1);
  const orbit=new OrbitControls(cam,R.domElement),pusat=new T.Vector3();
  let isi,papan,radius=1;
  function ukuran(){
    const w=ruang.clientWidth,h=ruang.clientHeight;
    if(!w||!h)return;
    R.setSize(w,h);
    const skala=radius/Math.min(w,h);
    cam.left=-w*skala;cam.right=w*skala;cam.top=h*skala;cam.bottom=-h*skala;
    cam.updateProjectionMatrix();
  }
  const resize=new ResizeObserver(ukuran);resize.observe(ruang);
  function lepas(){
    isi?.removeFromParent();
    if(papan){
      papan.removeFromParent();
      papan.children.forEach(o=>{o.geometry.dispose();o.material.dispose()});
      papan=null;
    }
  }
  function lihat(g,batas){
    lepas();isi=g;dunia.add(g);
    const kotak=new T.Box3().setFromObject(g,true);
    if(batas){papan=pelat(batas);dunia.add(papan);kotak.expandByObject(papan)}
    const d=kotak.getSize(new T.Vector3());kotak.getCenter(pusat);
    radius=Math.max(.01,d.length()*(batas?.55:.57));
    orbit.target.copy(pusat);
    cam.position.copy(pusat).addScaledVector(new T.Vector3(.76,-1,.76).normalize(),radius*4);
    cam.near=.001;cam.far=radius*12;cam.zoom=1;orbit.update();ukuran();
  }
  function tutup(){
    R.setAnimationLoop(null);resize.disconnect();orbit.dispose();lepas();R.domElement.remove();
    model.traverse(x=>{if(x.isMesh){x.geometry.dispose();[].concat(x.material).forEach(m=>m.dispose())}});
  }
  return {lihat,tutup,loop:fn=>R.setAnimationLoop(t=>{fn(t);orbit.update();R.render(dunia,cam)})};
}

async function panduan(dir){
  const list=await (await fetch(dir,{cache:'no-store'})).text();
  if(list.includes('Directory listing')&&!/href="rakit\.json"/i.test(list))return null;
  const r=await fetch(dir+'rakit.json',{cache:'no-store'});
  if(r.status===404)return null;
  if(!r.ok)throw Error('Panduan belum bisa dibaca.');
  return bacaPanduan(await r.json());
}

export function bukaRakit({model,versi,terbaru,dir,m,post,diam,uji,gambar}){
  const isi=$('isi-rakit'),aksi=$('aksi-rakit'),pesan=$('pesan-rakit'),nomor=$('nomor-bed');
  const langkah=$('langkah-rakit'),part=$('part-rakit');
  const panggung3D=panggung(model);
  let pandu=bacaPanduan({}),rusak='',daftar=[],halaman='langkah',pilihan=0,bed=[],lebih=[],lembar=0;
  let putar=false,mulai=0,tutup=false,memuat=true;
  let khusus=[220,220,250],setelan=[3,.45,15];
  const asal=model.children.map(o=>o.position.clone());
  try{
    const j=JSON.parse(localStorage.getItem('printer-rakit'));
    if(j&&printer[j.pilihan]&&Number.isInteger(j.pilihan))pilihan=j.pilihan;
    if(Array.isArray(j?.khusus)&&j.khusus.length===3&&j.khusus.every(x=>Number.isFinite(x)&&x>=1&&x<=3000))khusus=j.khusus;
  }catch{}
  const batas=()=>pilihan===4?khusus:printer[pilihan].slice(1);
  const bobot=p=>gram(p,...setelan);
  function kabar(t,btn){
    if(tutup)return;
    pesan.hidden=!t;pesan.textContent=t;
    if(btn)pesan.append(btn);
    if(t)pesan.append(tombol('Tutup',()=>kabar('')));
  }
  function kerja(btn,fn){
    btn.onclick=async()=>{
      btn.disabled=true;
      try{await fn()}catch(e){kabar(e.message)}
      finally{btn.disabled=false}
    };
    return btn;
  }
  function simpan(nama,data){
    return post('/simpan',{nama,ke:'ekspor'},data);
  }
  const dasar=m.slice(0,42)+'-'+versi;
  async function unduh(p,tipe){
    const nama=dasar+'-'+p.asal.replace(/[^a-z0-9_-]/gi,'_').slice(0,33)+'.'+tipe;
    const data=tipe==='pdf'?(await import('./rakit-pola.js')).polaPDF(p):await ekspor(p.objek,tipe);
    kabar('Tersimpan di ekspor · '+(await simpan(nama,data)).nama);
  }
  function minta(lama){
    return kerja(tombol(lama?'Perbarui':'Minta AI buatkan langkah',null,'minta-rakit'),async()=>{
      const teks=(lama?'Perbarui':'Buatkan')+' rakit.json untuk '+terbaru+' dengan langkah perakitan, arah masuk, alat, bahan, belanja, dan orientasi cetak setiap part.';
      const j=await post('/ubah',{versi,teks,part:[],gambar:gambar()});
      if(j.terkirim)kabar('Terkirim ke chat AI.');
      else kabar('Belum terkirim.',kerja(tombol('Salin pesan'),async()=>{await navigator.clipboard.writeText(j.pesan);kabar('Pesan disalin.')}));
    });
  }
  function peringatan(){
    if(rusak)isi.append(el('p',rusak,'info awas'));
    if(/^v[0-9]+$/.test(pandu.versi)&&Number(pandu.versi.slice(1))<Number(terbaru.slice(1))){
      const box=el('div','Langkah ini dibuat untuk '+pandu.versi,'info');
      box.append(minta(true));isi.append(box);
    }
    if(!pandu.part.length&&halaman==='part')isi.append(el('p','Belum ada daftar bahan. Semua part dianggap dicetak dengan PLA.'));
  }
  function kosong(){
    putar=false;
    isi.replaceChildren();aksi.replaceChildren();nomor.replaceChildren();nomor.hidden=true;
    langkah.ariaPressed=halaman==='langkah';part.ariaPressed=halaman!=='langkah';
  }
  function utuh(){
    model.children.forEach((o,i)=>{o.visible=true;o.position.copy(asal[i])});
    panggung3D.lihat(model);
  }
  let urutan=[],sekarang=-1,daftarTombol=[];
  function pilihLangkah(i,manual=true){
    if(manual)putar=false;
    sekarang=i;mulai=performance.now();
    daftarTombol.forEach((b,j)=>b.setAttribute('aria-current',i===j?'step':'false'));
    gulir();
    tombolGerak(i);
    gerak(mulai);
  }
  function gulir(){
    if(halaman!=='langkah')return;
    const l=daftarTombol[sekarang];
    if(l){
      const a=l.getBoundingClientRect(),b=isi.getBoundingClientRect();
      if(a.bottom>b.bottom)isi.scrollTop+=a.bottom-b.bottom+5;
      if(a.top<b.top)isi.scrollTop+=a.top-b.top-5;
    }else if(sekarang===-1)isi.scrollTop=0;
  }
  const ukuranLaci=new ResizeObserver(gulir);
  ukuranLaci.observe(isi);
  function tombolGerak(i){
    $('mundur-rakit').disabled=i<=-1;
    $('lanjut-rakit').disabled=i===pandu.langkah.length-1;
    $('putar-rakit').textContent=putar?'Jeda':i===pandu.langkah.length-1?'Putar ulang':'Putar';
  }
  function gerak(t){
    if(sekarang===-1){model.children.forEach((o,i)=>{o.visible=true;o.position.copy(asal[i])});return}
    const s=pandu.langkah[sekarang],f=diam?0:Math.pow(1-Math.min(1,Math.max(0,t-mulai)/850),3);
    model.children.forEach((o,i)=>{
      o.visible=urutan[i]>=0&&urutan[i]<=sekarang;
      o.position.copy(asal[i]);
      if(urutan[i]===sekarang)o.position.addScaledVector(s.arah,f);
    });
    if(putar&&t-mulai>3300){
      if(sekarang===pandu.langkah.length-1){putar=false;$('putar-rakit').textContent='Putar ulang'}
      else pilihLangkah(sekarang+1,false);
    }
  }
  function tampilLangkah(){
    halaman='langkah';kosong();utuh();
    isi.append(el('h2','Sebelum mulai'));peringatan();
    for(const a of pandu.sebelum)isi.append(el('h3',a.judul),el('p',a.catatan));
    if(pandu.alat.length)isi.append(el('p','Alat · '+pandu.alat.join(', ')));
    if(!pandu.langkah.length){
      sekarang=-1;
      isi.append(el('p','Belum ada panduan perakitan. Lihat daftar komponen di Part.'));
      if(!$('minta-rakit')){const b=minta(false);b.className='utama';aksi.append(b)}
      return;
    }
    urutan=model.children.map(o=>pandu.langkah.findIndex(s=>s.pola.some(r=>r.test(o.name))));
    daftarTombol=pandu.langkah.map((s,i)=>{
      s.arah=new T.Vector3(...s.dari);
      const b=tombol('',()=>pilihLangkah(i),'','langkah');
      const label=el('span',s.judul);
      if(s.catatan)label.append(el('small',s.catatan));
      if(s.alat.length)label.append(el('small','Alat · '+s.alat.join(', ')));
      b.append(el('span',i+1),label);isi.append(b);return b;
    });
    const kembali=tombol('←',()=>pilihLangkah(sekarang-1),'mundur-rakit'),lanjut=tombol('→',()=>pilihLangkah(sekarang+1),'lanjut-rakit');
    kembali.ariaLabel='Sebelumnya';lanjut.ariaLabel='Berikutnya';
    aksi.append(kembali,tombol('Putar',()=>{
      putar=!putar;
      if(putar&&(sekarang<0||sekarang===pandu.langkah.length-1))pilihLangkah(0,false);
      else{$('putar-rakit').textContent=putar?'Jeda':'Putar';mulai=performance.now()-900}
    },'putar-rakit','utama'),lanjut);
    pilihLangkah(-1);
  }
  function belanja(){
    const alat=[...new Set([...pandu.alat,...pandu.langkah.flatMap(s=>s.alat)])];
    const beli=pandu.beli.map(x=>x.jumlah+' × '+x.nama+(x.catatan?' — '+x.catatan:''));
    if(!beli.length)for(const d of daftar.filter(x=>x.cara==='beli'))beli.push(d.jumlah+' × '+d.nama);
    if(!alat.length&&!beli.length)return;
    const text=[];
    for(const [judul,baris] of [['Alat',alat],['Belanja',beli]])if(baris.length){
      isi.append(el('h3',judul));text.push(judul);
      for(const s of baris){isi.append(el('p',s));text.push('• '+s)}
    }
    isi.append(kerja(tombol('Salin alat dan belanja',null,'salin-rakit','lebar-penuh'),async()=>{
      await navigator.clipboard.writeText(text.join('\n'));kabar('Daftar disalin.');
    }));
  }
  function baris(d,printer=false){
    const p=d.benda[0],row=el('div',null,'baris-part'),input=el('input'),label=el('label',d.nama+' × '+d.jumlah);
    input.type='checkbox';input.checked=d.centang;input.ariaLabel=d.nama;
    label.htmlFor=input.id='cek-rakit-'+daftar.indexOf(d);
    label.append(el('small',[dim(p.uk),p.bahan].filter(Boolean).join(' · ')));
    if(d.catatan&&!printer)label.append(el('small',d.catatan));
    if(d.cara==='cetak'){
      const berat=d.unit.reduce((s,x)=>s+bobot(x),0);
      label.append(el('small','Perkiraan '+(+berat.toFixed(2))+' g'));
      const area=d.unit.reduce((s,x)=>s+x.stat.bawah,0);
      if(area>.001)label.append(el('small','Mungkin perlu penyangga · '+Math.ceil(area)+' mm²','awas'));
    }
    row.append(input,label);
    const file=d.cara==='cetak'?'stl':d.cara==='potong'?'pdf':'';
    if(file&&!printer){
      const b=tombol(file.toUpperCase());
      b.title=file==='stl'?'Unduh STL':'Pola A4 1:1';
      row.append(kerja(b,async()=>{
        for(const unit of d.benda)await unduh(unit,file);
      }));
    }
    input.onchange=()=>{
      d.centang=input.checked;
      if(printer){lihatBed(true);$(input.id)?.focus({preventScroll:true})}
      else if($('lihat-bed'))$('lihat-bed').disabled=!daftar.some(x=>x.cara==='cetak'&&x.centang);
    };
    return row;
  }
  function tampilPart(){
    halaman='part';kosong();utuh();
    isi.append(el('h2','Daftar part'));peringatan();
    for(const [key,judul] of [['cetak','Dicetak'],['potong','Dipotong'],['beli','Dibeli']]){
      const grup=daftar.filter(x=>x.cara===key);if(!grup.length)continue;
      isi.append(el('h3',judul));
      if(key==='potong')isi.append(el('p','Pola PDF A4 · cetak 100% (1:1).'));
      grup.forEach(d=>isi.append(baris(d)));
    }
    belanja();
    if(daftar.some(x=>x.cara==='cetak')){
      const lihat=tombol('Lihat di bed',()=>lihatBed(),'lihat-bed','utama');
      lihat.disabled=!daftar.some(x=>x.cara==='cetak'&&x.centang);
      aksi.append(lihat);
    }
  }
  function angka(label,a,min,max,step){
    const box=el('div',null,'dim');
    label.forEach((s,i)=>{
      const l=el('label',s),input=el('input');
      Object.assign(input,{type:'number',min:min[i],max:max[i],step:step[i],value:a[i],required:true});
      input.onchange=()=>{
        if(!input.reportValidity()){input.value=a[i];return}
        // Simpan fokus di kolom yang sama ketika Tab menyelesaikan perubahan.
        const nomor=[...isi.querySelectorAll('input[type=number]')].indexOf(input);
        a[i]=input.valueAsNumber;lihatBed(true);
        isi.querySelectorAll('input[type=number]')[nomor]?.focus({preventScroll:true});
      };
      l.append(input);box.append(l);
    });
    return box;
  }
  function pilihBed(i){
    lembar=i;nomor.replaceChildren();
    if(!bed.length){panggung3D.lihat(new T.Group(),batas());nomor.hidden=true;return}
    panggung3D.lihat(bed[i].model,batas());
    nomor.hidden=bed.length<2;
    const prev=tombol('←',()=>pilihBed(i-1)),next=tombol('→',()=>pilihBed(i+1));
    prev.ariaLabel='Bed sebelumnya';next.ariaLabel='Bed berikutnya';
    prev.disabled=i===0;next.disabled=i===bed.length-1;
    nomor.append(prev,el('span','Bed '+(i+1)+' / '+bed.length),next);
  }
  function lihatBed(pertahankan=false){
    const y=pertahankan?isi.scrollTop:0,detail=isi.querySelector('details')?.open;
    halaman='bed';kosong();
    try{localStorage.setItem('printer-rakit',JSON.stringify({pilihan,khusus}))}catch{}
    ({bed,lebih}=tata(daftar,batas()));
    pilihBed(Math.min(pertahankan?lembar:0,Math.max(0,bed.length-1)));
    const semua=bed.flatMap(b=>b.part),berat=semua.reduce((s,p)=>s+bobot(p),0);
    isi.append(tombol('‹  '+semua.length+' part untuk dicetak',tampilPart,'kembali-part','balik'));
    isi.append(el('p','Perkiraan '+(+berat.toFixed(2))+' g · '+bed.length+' bed'));
    const label=el('label','Printer','pilih-printer'),select=el('select');select.id='printer';
    printer.forEach(([s],i)=>select.add(new Option(s,i)));
    select.selectedIndex=pilihan;
    select.onchange=()=>{pilihan=select.selectedIndex;lihatBed(true);$('printer').focus({preventScroll:true})};
    label.append(select);isi.append(label);
    if(pilihan===4)isi.append(angka(['X (mm)','Y (mm)','Z (mm)'],khusus,[1,1,1],[3000,3000,3000],['any','any','any']));
    else isi.append(el('p',dim(batas())));
    for(const {p,selisih} of lebih)isi.append(el('p',p.nama+' tidak muat. Kelebihan '+selisih.map((n,i)=>n>.0001?'XYZ'[i]+' '+(Math.ceil((n-.0001)*100)/100)+' mm':'').filter(Boolean).join(', ')+'.','info awas'));
    const rincian=el('details');rincian.open=!!detail;
    rincian.append(el('summary',setelan[0]+' dinding × '+setelan[1]+' mm · isian '+setelan[2]+'%'),
      angka(['Dinding','Lebar (mm)','Isian (%)'],setelan,[0,.01,0],[30,5,100],[1,'any',1]),
      el('p','Perkiraan dari volume dan kulit luar. Bahan yang tidak dikenal memakai massa jenis PLA. Penyangga dihitung dari muka bawah >45° di luar bed. Cek ulang di slicer.'));
    isi.append(rincian);
    for(const d of daftar)if(d.cara==='cetak')isi.append(baris(d,true));
    const unduhBed=kerja(tombol('Unduh 3MF'+(bed.length>1?' ('+bed.length+')':''),null,'unduh-bed','utama'),async()=>{
      const daftarBed=bed,hasil=[];
      for(const [i,b] of daftarBed.entries()){
        const j=await simpan(dasar+'-bed-'+(i+1)+'.3mf',await ekspor(b.model,'3mf'));hasil.push(j.nama);
      }
      kabar('Tersimpan di ekspor · '+hasil.join(', '));
    });
    unduhBed.disabled=!bed.length;
    aksi.append(unduhBed);isi.scrollTop=y;
  }
  langkah.onclick=tampilLangkah;part.onclick=tampilPart;
  langkah.disabled=part.disabled=true;kabar('');
  panggung3D.lihat(model);
  panggung3D.loop(t=>{if(!memuat&&halaman==='langkah')gerak(t)});
  panduan(dir).then(j=>{if(j)pandu=j}).catch(()=>{rusak='rakit.json tidak bisa dibaca. Periksa data dan pola nama part.'}).finally(()=>{
    if(tutup)return;
    daftar=daftarPart(model,pandu);
    memuat=false;langkah.disabled=part.disabled=false;tampilLangkah();
  });
  if(uji)uji.rakit=()=>({model,daftar,halaman,sekarang,bed,lebih,lembar,batas:batas()});
  return {tutup(){
    tutup=true;pesan.replaceChildren();ukuranLaci.disconnect();nomor.replaceChildren();panggung3D.tutup();isi.replaceChildren();aksi.replaceChildren();nomor.hidden=true;
    langkah.onclick=part.onclick=null;
    if(uji)delete uji.rakit;
  }};
}
