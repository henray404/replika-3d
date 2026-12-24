"""Dijalankan Blender lewat "r3d potret": adegan Cycles dari adegan.json buatan foto.adegan(). 1 unit = 10 mm, jalur berkas relatif terhadap folder proyek.
Bahan dan atribut titik yang dibacanya:
kulit    warna, kasar, basah, sss, bening, suhu (0..1, retakan membara), arang      par: sss_mm, sss_warna, pori, butir, lapis, bara (kuat cahaya), dingin (retakan biru), skala
es       beku                     par: warna, serap, rapat, beku, noda
selaput  warna, tembus, kasar     par: tembus
tanah    warna, kasar, suhu       par: bara, dingin  salju    warna     par: butir
mata     uv                       par: tekstur (png), pendar          kornea, retak, polos: tanpa atribut"""
import json, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector

S = .1; J = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8")); berkas = lambda p: str(Path(p).resolve())
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene


class N:
    """Penulis simpul: n("ShaderNodeX", {masukan: nilai atau soket}, atur=...) -> simpul."""
    def __init__(s, nama): s.m = bpy.data.materials.new(nama); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.k = s("ShaderNodeOutputMaterial"); s.lp = s("ShaderNodeLightPath").outputs
    def __call__(s, jenis, masuk=None, **atur):
        q = s.t.nodes.new(jenis); [setattr(q, a, b) for a, b in atur.items()]; [s.isi(q, a, b) for a, b in (masuk or {}).items()]; return q
    def isi(s, q, a, b):
        k = q.inputs[a]; b = b.outputs[0] if isinstance(b, bpy.types.Node) else b
        if isinstance(b, bpy.types.NodeSocket): s.t.links.new(b, k)
        else: k.default_value = (*b, 1.) if hasattr(b, "__len__") and len(b) == 3 and k.type == "RGBA" else b
    def attr(s, n, warna=False): return s("ShaderNodeAttribute", attribute_name=n).outputs["Color" if warna else "Fac"]
    def hit(s, op, a, b=0., clamp=False): return s("ShaderNodeMath", {0: a, 1: b}, operation=op, use_clamp=clamp).outputs[0]
    def kali(s, a, b): return s.hit("MULTIPLY", a, b)
    def rentang(s, x, a, b, c=0., d=1.): return s("ShaderNodeMapRange", {"Value": x, "From Min": a, "From Max": b, "To Min": c, "To Max": d}, interpolation_type="SMOOTHSTEP").outputs[0]
    def koord(s): return s("ShaderNodeTexCoord").outputs["Object"]
    def derau(s, skala, rinci=4., kasar=.55): return s("ShaderNodeTexNoise", {"Vector": s.koord(), "Scale": skala, "Detail": rinci, "Roughness": kasar}).outputs[0]
    def sel(s, skala, keluar="Distance"): return s("ShaderNodeTexVoronoi", {"Vector": s.koord(), "Scale": skala}).outputs[keluar]
    def terang(s, c, f): return s("ShaderNodeVectorMath", {0: c, "Scale": f}, operation="SCALE").outputs[0]
    def bump(s, h, kuat, jarak, n=None): return s("ShaderNodeBump", {"Height": h, "Strength": kuat, "Distance": jarak} | ({"Normal": n} if n else {})).outputs[0]
    def pbr(s, **k): return s("ShaderNodeBsdfPrincipled", {a.replace("_", " "): b for a, b in k.items()})
    def gabung(s, f, a, b): return s("ShaderNodeMixShader", {0: f, 1: a, 2: b})
    def bara(s, suhu, kuat, dingin=False):
        """Warna dan kuat pijar dari suhu 0..1: merah tua, jingga, kuning; dingin: biru tua, biru, putih kebiruan. Sela yang lebih dingin tetap gelap."""
        q = s("ShaderNodeValToRGB", {0: suhu}); e = q.color_ramp.elements; W = ((.001, .01, .06), (.004, .07, .42), (.03, .32, .95), (.50, .85, 1.)) if dingin else ((.10, .002, 0), (.75, .035, .003), (1., .16, .012), (1., .50, .10))
        e[0].color = (*W[0], 1); e[1].position = .95; e[1].color = (*W[3], 1); e.new(.35).color = (*W[1], 1); e.new(.65).color = (*W[2], 1)
        return dict(Emission_Color=q.outputs[0], Emission_Strength=s.kali(s.hit("POWER", suhu, 1.7), kuat))
    def jadi(s, q): s.isi(s.k, "Surface", q); return s.m


def kulit(p):
    n = N("kulit"); z = 1 / p.get("skala", 1.); ks, ar = n.attr("basah"), n.attr("arang"); suhu = n.attr("suhu"); w = n.terang(n.attr("warna", True), n.rentang(n.derau(34 * z, 6, .65), .25, .75, .74, 1.24)); kering = n.hit("SUBTRACT", 1., n.kali(ks, .75))
    nm = n.bump(n.derau(95 * z, 5, .62), n.kali(kering, p.get("pori", .5)), .012 / z); nm = n.bump(n.sel(60. * z), n.kali(kering, p.get("butir", .22)), .010 / z, nm); nm = n.bump(n.derau(28 * z, 8, .75), n.kali(ar, .7), .05 / z, nm)
    r = n.hit("ADD", n.attr("kasar"), n.rentang(n.derau(22 * z, 5, .7), .3, .7, -.10, .10)); lap = n.kali(n.hit("MAXIMUM", ks, p.get("lapis", .30)), n.hit("SUBTRACT", 1., ar, True))
    return n.jadi(n.pbr(Base_Color=w, Roughness=r, Normal=nm, Subsurface_Weight=n.attr("sss"), Subsurface_Radius=p.get("sss_warna", (.9, .55, .4)), Subsurface_Scale=p.get("sss_mm", .7) * S, Coat_Weight=lap, Coat_Roughness=n.rentang(ks, 0., .7, .34, .06), Coat_IOR=1.38,
                        Transmission_Weight=n.attr("bening"), IOR=1.45, **n.bara(suhu, p.get("bara", 9.), p.get("dingin", False))))


def es(p):
    """Es bening: badan tembus dan retakannya terlihat; bunga es tipis hanya di atribut beku. Bagian buram berupa butiran kasar yang tetap tembus, bukan hamburan rata, karena itu yang terbaca sebagai susu."""
    n = N("es"); b = n.hit("ADD", n.attr("beku"), n.rentang(n.derau(16, 6, .7), .56, .80, 0., p.get("noda", .10)), True); b = n.kali(b, n.rentang(n.derau(38, 7, .75), .34, .60, .25, 1.)); b = n.kali(b, p.get("beku", .75))
    nm = n.bump(n.derau(5, 5, .6), .35, .05); nm = n.bump(n.derau(60, 6, .8), b, .02, nm); bening = n.pbr(Base_Color=p.get("warna", (.965, .985, .99)), Roughness=n.hit("ADD", .02, n.kali(b, .45)), IOR=1.31, Transmission_Weight=1., Normal=nm)
    kabut = n.pbr(Base_Color=(.86, .91, .94), Roughness=.6, Transmission_Weight=.55, IOR=1.31, Normal=n.bump(n.sel(110), .8, .02, nm)); f = n.gabung(n.kali(b, .6), bening, kabut)
    f = n.gabung(n.kali(n.lp["Is Shadow Ray"], n.hit("SUBTRACT", 1., n.kali(b, .6))), f, n("ShaderNodeBsdfTransparent", {"Color": (.86, .94, .97)})); n.isi(n.k, "Volume", n("ShaderNodeVolumeAbsorption", {"Color": p.get("serap", (.45, .80, .92)), "Density": p.get("rapat", .45)})); return n.jadi(f)


def retak(p):
    """Celah udara di dalam es: bidang berkilat yang putus-putus, sebagian besar tembus."""
    n = N("retak"); nm = n.bump(n.derau(24, 6, .7), .8, .05); pinggir = n.rentang(n("ShaderNodeLayerWeight", {"Blend": .35}).outputs["Facing"], .2, 1., .45, 1.); f = n.kali(n.rentang(n.derau(9, 6, .72), .36, .60, .04, .95), pinggir)
    return n.jadi(n.gabung(f, n("ShaderNodeBsdfTransparent"), n("ShaderNodeBsdfGlossy", {"Color": (.95, .98, 1.), "Roughness": .16, "Normal": nm})))


def mata(p):
    n = N("mata"); t = n("ShaderNodeTexImage", image=bpy.data.images.load(berkas(p["tekstur"]))).outputs[0]
    return n.jadi(n.pbr(Base_Color=t, Roughness=.6, Specular_IOR_Level=.05, Subsurface_Weight=.12, Subsurface_Scale=.3 * S, Normal=n.bump(t, .5, .02), Emission_Color=t, Emission_Strength=p.get("pendar", .15)))


def kornea(p):
    """Selaput air dan kornea. Pantulannya lingkungan HDRI sungguhan (langit, tanah, dan kelopaknya sendiri), dikuatkan tanpa lampu titik."""
    n = N("kornea"); nm = n.bump(n.derau(3.5, 3, .5), p.get("riak", .10), .02); kaca = n.pbr(Roughness=.01, IOR=p.get("ior", 1.36), Transmission_Weight=1., Normal=nm); f = n.hit("MULTIPLY", n("ShaderNodeFresnel", {"IOR": 1.38, "Normal": nm}), p.get("pantul", 2.6), True)
    q = n.gabung(f, kaca, n("ShaderNodeBsdfGlossy", {"Roughness": .02, "Normal": nm})); return n.jadi(n.gabung(n.hit("MAXIMUM", n.lp["Is Shadow Ray"], n.lp["Is Diffuse Ray"]), q, n("ShaderNodeBsdfTransparent")))


def selaput(p):
    """Tipis dan tembus cahaya dari belakang. Warna tembus terpisah dari warna permukaan, keduanya tidak rata."""
    n = N("selaput"); w = n.terang(n.attr("warna", True), n.rentang(n.derau(18, 6, .7), .3, .7, .74, 1.24)); nm = n.bump(n.derau(70, 5, .65), .35, .012)
    return n.jadi(n.gabung(p.get("tembus", .5), n.pbr(Base_Color=w, Roughness=n.attr("kasar"), Normal=nm), n("ShaderNodeBsdfTranslucent", {"Color": n.attr("tembus", True), "Normal": nm})))


def tanah(p):
    n = N("tanah"); w = n.terang(n.attr("warna", True), n.rentang(n.derau(30, 8, .75), .28, .72, .55, 1.4)); nm = n.bump(n.derau(14, 10, .75), .8, .10); nm = n.bump(n.sel(45), .5, .03, nm); return n.jadi(n.pbr(Base_Color=w, Roughness=n.attr("kasar"), Normal=nm, **n.bara(n.attr("suhu"), p.get("bara", 9.), p.get("dingin", False))))


def salju(p):
    """Butiran kristal, bukan permukaan mulus: sel kecil dengan arah acak, sebagian berkilat."""
    n = N("salju"); z = 1 / p.get("butir", .35) * 10; acak = n("ShaderNodeSeparateColor", {0: n.sel(z, "Color")}).outputs; nm = n.bump(n.sel(z), .9, .03); nm = n.bump(acak[1], .35, .02, nm); nm = n.bump(n.derau(z / 6, 6, .7), .6, .06, nm)
    return n.jadi(n.pbr(Base_Color=n.terang(n.attr("warna", True), n.rentang(acak[2], 0., 1., .82, 1.02)), Roughness=n.rentang(acak[0], .90, .97, .62, .12), Subsurface_Weight=.6, Subsurface_Radius=(.7, .85, 1.), Subsurface_Scale=.8 * S, Normal=nm))


def polos(p): n = N("polos"); return n.jadi(n.pbr(Base_Color=p.get("warna", (.05, .045, .04)), Roughness=p.get("kasar", .85), Normal=n.bump(n.derau(20, 6, .7), .7, .05)))


BAHAN = {f.__name__: f for f in (kulit, es, retak, mata, kornea, selaput, tanah, salju, polos)}; jadi = {}
def bahan(d):
    k = json.dumps([d["bahan"], d.get("par") or {}], sort_keys=True)
    if d["bahan"] not in BAHAN: sys.exit(f"bahan tidak dikenal: {d['bahan']}. Yang ada: {', '.join(BAHAN)}")
    if k not in jadi: jadi[k] = BAHAN[d["bahan"]](d.get("par") or {})
    return jadi[k]


for d in J["part"]:
    A = np.load(berkas(d["npz"])); v, t = A["v"] * S, A["t"]; m = bpy.data.meshes.new(d["nama"]); m.vertices.add(len(v)); m.vertices.foreach_set("co", v.ravel()); m.loops.add(t.size); m.loops.foreach_set("vertex_index", t.ravel()); m.polygons.add(len(t)); m.polygons.foreach_set("loop_start", np.arange(len(t), dtype=np.int32) * 3); m.update(calc_edges=True); m.polygons.foreach_set("use_smooth", np.ones(len(t), bool))
    for k in set(A.files) - {"v", "t"}:
        a = A[k]
        if k == "uv": m.uv_layers.new(name="uv").data.foreach_set("uv", a[t.ravel()].ravel())
        elif a.ndim == 2: m.attributes.new(k, "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[a, np.ones(len(a))].astype(np.float32).ravel())
        else: m.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", a.ravel())
    m.materials.append(bahan(d)); sc.collection.objects.link(bpy.data.objects.new(d["nama"], m))

g = np.random.default_rng(5)
for d in J.get("tabur", []):  # gelembung bulat, atau butiran tanah dan salju yang bentuknya tidak rata
    B = np.array(d["titik"], float); bulat = d.get("bulat", False); M = []
    if not len(B): continue
    for i in range(1 if bulat else 6):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2); o = bpy.context.object; m = o.data; bpy.data.objects.remove(o); q = np.array([x.co for x in m.vertices]); q = q if bulat else q * (1 + .22 * np.sin(q @ g.normal(0, 2.2, (3, 3)) + g.uniform(0, 6, 3))) * g.uniform(.65, 1.1, 3)
        m.vertices.foreach_set("co", q.astype(np.float32).ravel()); m.polygons.foreach_set("use_smooth", np.full(len(m.polygons), bulat)); m.attributes.new("warna", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.tile([*d.get("warna", (.5, .5, .5)), 1.], len(q)).astype(np.float32)); m.attributes.new("kasar", "FLOAT", "POINT").data.foreach_set("value", np.full(len(q), .8, np.float32)); m.materials.append(bahan(d)); M.append(m)
    for i, b in enumerate(B): q = bpy.data.objects.new("tabur", M[i % len(M)]); q.location = b[:3] * S; q.scale = [b[3] * S] * 3; q.rotation_euler = g.uniform(0, 6.28, 3); sc.collection.objects.link(q)

# dunia: satu HDRI untuk cahaya, pantulan, dan latar; terangnya bisa berbeda
C = J["cahaya"]; w = sc.world = bpy.data.worlds.new("dunia"); w.use_nodes = True; T = w.node_tree; T.nodes.clear(); L = T.links.new; X = T.nodes.new; tc = X("ShaderNodeTexCoord"); mp = X("ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = math.radians(C.get("putar", 0)); L(tc.outputs["Generated"], mp.inputs[0]); lp = X("ShaderNodeLightPath").outputs
gb = bpy.data.images.load(berkas(C["hdri"])); W, H = gb.size
def sumber(gambar, kuat):
    e = X("ShaderNodeTexEnvironment"); e.image = gambar; e.interpolation = "Cubic"; L(mp.outputs[0], e.inputs[0]); b = X("ShaderNodeBackground"); L(e.outputs[0], b.inputs[0]); b.inputs[1].default_value = kuat; return b
def pilih(sinar, a, b): x = X("ShaderNodeMixShader"); L(lp[sinar], x.inputs[0]); L(a.outputs[0], x.inputs[1]); L(b.outputs[0], x.inputs[2]); return x
kuat = C.get("kuat", .45)
if C.get("latar", "hdri") == "hdri":  # HDRI diperkecil supaya latar kabur halus, tidak berpiksel di lensa panjang
    k = max(1, W // 1024); a = np.empty(W * H * 4, np.float32); gb.pixels.foreach_get(a); a = a.reshape(H, W, 4)[:H // k * k, :W // k * k].reshape(H // k, k, W // k, k, 4).mean((1, 3)); kb = bpy.data.images.new("kabur", W // k, H // k, float_buffer=True); kb.colorspace_settings.name = gb.colorspace_settings.name; kb.pixels.foreach_set(a.astype(np.float32).ravel()); kb.update(); lt = sumber(kb, C.get("terang_latar", kuat))
else:
    r = X("ShaderNodeValToRGB"); [setattr(e, "color", (*c, 1)) for e, c in zip(r.color_ramp.elements, C["latar"])]; sx = X("ShaderNodeSeparateXYZ"); L(tc.outputs["Window"], sx.inputs[0]); L(sx.outputs[1], r.inputs[0]); lt = X("ShaderNodeBackground"); L(r.outputs[0], lt.inputs[0])
L(pilih("Is Camera Ray", pilih("Is Glossy Ray", sumber(gb, kuat), sumber(gb, C.get("pantul", kuat))), lt).outputs[0], X("ShaderNodeOutputWorld").inputs[0])

R = sc.render; R.engine = "CYCLES"; c = sc.cycles; c.device = "CPU"; pr = bpy.context.preferences.addons["cycles"].preferences
for jenis in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
    try: pr.compute_device_type = jenis
    except TypeError: continue  # jenis ini tidak ada di sistem operasi ini
    pr.get_devices()
    if any(q.type == jenis for q in pr.devices): [setattr(q, "use", q.type == jenis) for q in pr.devices]; c.device = "GPU"; break
for a, b in dict(samples=J.get("sampel", 64), use_denoising=True, denoiser="OPENIMAGEDENOISE", use_adaptive_sampling=True, adaptive_threshold=.02, max_bounces=14, transmission_bounces=14, transparent_max_bounces=24, sample_clamp_indirect=6, caustics_refractive=False, caustics_reflective=False, blur_glossy=.5).items(): setattr(c, a, b)
R.use_persistent_data = True; R.image_settings.file_format = "PNG"; V = sc.view_settings; V.view_transform = "AgX"; V.look = "AgX - " + J.get("gaya", "Medium High Contrast"); V.exposure = J.get("pajanan", 0.)
kam = bpy.data.cameras.new("k"); ko = bpy.data.objects.new("k", kam); sc.collection.objects.link(ko); sc.camera = ko; kam.clip_end = 1e5; kam.clip_start = .01; kam.dof.use_dof = True; kam.sensor_width = 360  # sensor dan lensa 10 kali: sudutnya sama, bukaannya sama dengan lensa asli pada 1 unit = 10 mm
hadap = lambda o, ke: setattr(o, "rotation_euler", (Vector(ke) * S - o.location).to_track_quat("-Z", "Y").to_euler())
for f in J["foto"].values():
    [bpy.data.objects.remove(o) for o in list(sc.objects) if o.type == "LIGHT"]
    for d in f["lampu"]:
        l = bpy.data.lights.new(d["nama"], "AREA"); l.shape = "DISK"; l.size = d["ukuran"] * S; l.energy = d["daya"]; l.color = d["warna"]; o = bpy.data.objects.new(d["nama"], l); sc.collection.objects.link(o); o.location = Vector(d["dari"]) * S; hadap(o, f["ke"]); o.visible_camera = False
    ko.location = Vector(f["dari"]) * S; hadap(ko, f["ke"]); kam.lens = f["lensa"] * 10; kam.dof.focus_distance = (Vector(f["fokus"]) * S - ko.location).length; kam.dof.aperture_fstop = max(.1, f["f"] / 10); R.resolution_x, R.resolution_y = f["ukuran"]; R.resolution_percentage = J.get("persen", 100); R.filepath = berkas(f["keluar"]); bpy.ops.render.render(write_still=True)
