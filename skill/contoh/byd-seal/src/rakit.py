"""Blender: rakit mobil dari src/bagian.npz, ekspor GLB/STL/.blend, dan render.
blender -b -P src/rakit.py -- [glb] [kamera=nama,..] [mode=studio|zebra] [lebar=1200]"""
import bpy,sys,os,json,numpy as np,mathutils
sys.path.insert(0,'src')
import rupa
A=sys.argv[sys.argv.index('--')+1:]; OP=dict(x.split('=') for x in A if '=' in x)
rupa.bersih(); KOL=bpy.context.scene.collection
def mat(nm,warna,metal=0,kasar=.4,coat=0,alpha=1,emis=0,spek=.5):
    m=bpy.data.materials.new(nm); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; I=p.inputs; I['Base Color'].default_value=(*warna,1); I['Metallic'].default_value=metal; I['Roughness'].default_value=kasar
    I['Specular IOR Level'].default_value=spek
    if coat: I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.03
    if alpha<1: I['Alpha'].default_value=alpha; m.surface_render_method='BLENDED'
    if emis: I['Emission Color'].default_value=(*warna,1); I['Emission Strength'].default_value=emis
    return m
M=dict(cat=mat('Cat Arctic Blue',(.25,.40,.55),.7,.32,1),hitam=mat('Hitam kilap',(.008,.008,.009),0,.16,0,1,0,.35),doff=mat('Hitam doff',(.02,.02,.022),0,.75,0,1,0,.12),kaca=mat('Kaca gelap',(.006,.009,.011),0,.03,0,.86,0,.35),kacalap=mat('Kaca atap',(.005,.006,.008),0,.05,0,1,0,.4),lensa=mat('Lensa lampu',(.008,.010,.013),0,.05,0,1,0,.45),
 drl=mat('Lampu putih',(1,1,1),0,.3,0,1,1.2),merah=mat('Lampu merah',(.55,.01,.015),0,.2,.5,1,.35),gelap=mat('Rongga gelap',(.006,.006,.007),0,.9,0,1,0,.02),ban=mat('Karet ban',(.012,.012,.013),0,.8,0,1,0,.2),perak=mat('Aluminium poles',(.80,.81,.83),.55,.3),pelek=mat('Pelek hitam',(.03,.031,.034),.4,.3),rem=mat('Baja rem',(.35,.35,.36),1,.35),merahn=mat('Merah menyala',(.9,.02,.04),0,.3,0,1,.9),putihg=mat('Garis putih',(.82,.82,.78),0,.35,0,1,.25),perakm=mat('Reflektor lampu',(.35,.37,.4),.6,.3),jok=mat('Jok terang',(.30,.30,.30),0,.8,0,1,0,.1),pelat=mat('Pelat hitam',(.02,.022,.026),0,.4),krom=mat('Krom',(.85,.86,.88),1,.08),kelabu=mat('Kaliper abu',(.42,.43,.44),.3,.4))
OBJ=[]
def objek(nm,V,T,N=None,m='cat',cermin=False):
    """V mm. cermin=True menggabungkan salinan sisi kanan ke objek yang sama."""
    V=np.asarray(V,float)/1000; T=np.asarray(T)
    if cermin: n=len(V); V=np.r_[V,V*[1,-1,1]]; T=np.r_[T,T[:,::-1]+n]; N=None if N is None else np.r_[N,N*[1,-1,1]]
    me=bpy.data.meshes.new(nm); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.astype(np.float32).ravel()); k=T.shape[1]; me.loops.add(T.size); me.loops.foreach_set('vertex_index',T.astype(np.int32).ravel()); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start',np.arange(len(T),dtype=np.int32)*k); me.update(); me.validate()
    me.shade_smooth()
    if N is not None: me.normals_split_custom_set_from_vertices(N.astype(np.float32).tolist())
    o=bpy.data.objects.new(nm,me); KOL.objects.link(o); me.materials.append(M[m]); OBJ.append(o); return o
Z=np.load('src/bagian.npz')
TENGAH=dict(kap=('Kap mesin','cat'),bumper_dpn=('Bemper depan','cat'),bumper_blk=('Bemper belakang','cat'),bagasi=('Pintu bagasi','cat'),kaca_dpn=('Kaca depan','kaca'),kaca_atas=('Atap kaca','kacalap'),kaca_blk=('Kaca belakang','kaca'),bingkai_kaca=('Bingkai kaca','hitam'),lampu_blk=('Lampu belakang','lensa'),trim_dpn=('Trim bawah depan','hitam'),trim_blk=('Difuser belakang','hitam'),intake=('Lubang udara depan','gelap'),drl=('DRL','drl'),lampu_dpn=('Lampu depan','lensa'),ambang=('Ambang samping','hitam'),trim_jendela=('Bingkai jendela','hitam'),rangka=('Rangka dalam','gelap'),celah=('Celah panel','gelap'),ventilasi=('Ventilasi fender','hitam'),kisi=('Kisi dan difuser','doff'))
SAMPING=dict(fender=('Fender depan','cat'),pintu_dpn=('Pintu depan','cat'),pintu_blk=('Pintu belakang','cat'),panel_samping=('Panel samping','cat'),kaca_pintu_dpn=('Kaca pintu depan','kaca'),kaca_pintu_blk=('Kaca pintu belakang','kaca'),kaca_segitiga=('Kaca segitiga','kaca'))
ada=lambda k: 'P_'+k in Z.files
for k,(nm,m) in TENGAH.items():
    if ada(k): objek(nm,Z['P_'+k],Z['T_'+k],Z['N_'+k],m,True)
for k,(nm,m) in SAMPING.items():
    P,N,T=Z['P_'+k],Z['N_'+k],Z['T_'+k]; objek(nm+' kiri',P,T,N,m); objek(nm+' kanan',P*[1,-1,1],T[:,::-1],N*[1,-1,1],m)
for f in ('roda','detail'):
    if os.path.exists(f'src/{f}.py'): exec(compile(open(f'src/{f}.py').read(),f'src/{f}.py','exec'))
def satukan(nm,cocok):
    """Gabungkan beberapa objek menjadi satu part bernama nm; bahannya tetap terpisah."""
    L=[o for o in OBJ if cocok(o.name)]; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active=L[0]; bpy.ops.object.join(); L[0].name=nm; L[0].data.name=nm
    for o in L[1:]: OBJ.remove(o)
for s in ('depan kiri','depan kanan','belakang kiri','belakang kanan'):
    PL=[o.name for o in OBJ if o.name.endswith(s) and o.name.split()[0] not in ('Ban','Fender','Pintu','Kaca','Panel','Spion')]; satukan('Pelek '+s,lambda n: n in PL)
for s in ('depan','belakang'): satukan('Pelat '+s,lambda n: n in ('Pelat '+s,'Tulisan pelat '+s))
for nm,r in (('Rangka dalam',.12),('Lapisan dalam',.12),('Celah panel',.6)):
    o=bpy.data.objects[nm]; q=o.modifiers.new('d','DECIMATE'); q.ratio=r; bpy.context.view_layer.update(); m=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data=m
for o in OBJ:   # kaca transparan digambar menurut jarak titik pusat objek, jadi pusatnya harus di kaca itu sendiri
    if o.data.materials[0]==M['kaca']:
        c=np.array([v.co for v in o.data.vertices]).mean(0); o.data.transform(mathutils.Matrix.Translation(-c)); o.location=c
bpy.context.view_layer.update()
for nm,L in {'Nyala lampu belakang':('Lampu belakang merah','Lampu belakang garis putih','Titik lampu belakang'),'Reflektor belakang':('Reflektor merah','Lampu mundur'),'Isi lampu depan':('Garis lampu depan','Proyektor lampu depan'),
             'Bibir dan kisi depan':('Bibir dan sirip depan','Bilah kisi'),'Rangka dan kolong':('Rangka dalam','Lapisan dalam','Kolong'),'Dasbor, setir, dan layar':('Dasbor dan setir','Layar tengah')}.items(): satukan(nm,lambda n,L=L: n in L)
print('part',len(OBJ))
def ekspor():
    # X belakang, Y kanan, Z atas -> glTF: Y atas, moncong +Z, kiri mobil +X. Blender Z-atas: moncong ke -Y.
    R=mathutils.Matrix(((0,-1,0,0),(1,0,0,-1.53),(0,0,1,0),(0,0,0,1)))
    for o in OBJ: o.matrix_world=R@o.matrix_world
    bpy.context.view_layer.update(); bpy.ops.export_scene.gltf(filepath='byd-seal.glb',export_format='GLB',export_apply=True,export_yup=True,export_texcoords=False)
    for o in OBJ: o.matrix_world=R.inverted()@o.matrix_world
    bpy.context.view_layer.update()
print('objek',len(OBJ),'segitiga',sum(len(o.data.polygons)*(2 if len(o.data.polygons) and o.data.polygons[0].loop_total==4 else 1) for o in OBJ))
if 'stl' in A: bpy.ops.wm.stl_export(filepath='/tmp/r/model.stl',global_scale=1000,apply_modifiers=True)
if 'glb' in A: ekspor()
if 'blend' in A: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('byd-seal.blend'),compress=True)
if 'kamera' in OP:
    mode=OP.get('mode','studio'); rupa.dunia(mode); rupa.mesin(int(OP.get('sampel',24)))
    if mode=='zebra':
        for m in M.values(): p=m.node_tree.nodes['Principled BSDF'].inputs; p['Metallic'].default_value=1; p['Roughness'].default_value=.03; p['Base Color'].default_value=(.9,.9,.9,1); p['Alpha'].default_value=1; p['Emission Strength'].default_value=0
    s=bpy.context.scene
    if OP.get('mutu')=='akhir':   # render akhir: Cycles, lantai studio, lampu kotak besar
        s.render.engine='CYCLES'; s.cycles.samples=int(OP.get('sampel',96)); s.cycles.use_denoising=True; s.cycles.max_bounces=8
        pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='METAL'; pr.get_devices()
        for d in pr.devices: d.use=True
        s.cycles.device='GPU'; bpy.ops.mesh.primitive_plane_add(size=60,location=(1.5,0,0)); bpy.context.object.data.materials.append(mat('Lantai',(.16,.165,.17),0,.45,0,1,0,.3))
        for x,y,z,sx,sy,e in ((1.5,0,5.5,7,2.6,250),(1.5,-7,3.5,8,1.6,140),(1.5,7,3.5,8,1.6,140),(-7,0,3.2,4,1.2,60),(10,0,3.2,4,1.2,60)):
            l=bpy.data.lights.new('k','AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=e; q=bpy.data.objects.new('k',l); KOL.objects.link(q); q.location=(x,y,z); q.rotation_euler=(mathutils.Vector((1.5,0,.6))-q.location).to_track_quat('-Z','Y').to_euler()
    s.render.film_transparent=OP.get('latar')=='0'
    for c in OP['kamera'].split(','): rupa.kamera(c,int(OP.get('lebar',1200))); s.render.filepath=f"/tmp/r/{OP.get('awalan','m')}_{c}.png"; bpy.ops.render.render(write_still=True)
