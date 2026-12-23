"""Dijalankan Blender lewat r3d: render model dari kamera foto. Mode cek (EEVEE), zebra (EEVEE), akhir (Cycles)."""
import bpy, json, sys
import numpy as np
from mathutils import Matrix, Vector

J = json.loads(open(sys.argv[sys.argv.index("--") + 1]).read()); mode = J["mode"]
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
if J["model"].lower().endswith(".stl"): bpy.ops.wm.stl_import(filepath=J["model"], global_scale=.001)
else: bpy.ops.import_scene.gltf(filepath=J["model"])
O = [o for o in s.objects if o.type == "MESH"]; V = np.array([o.matrix_world @ Vector(c) for o in O for c in o.bound_box]); lo, hi = V.min(0), V.max(0); T = (lo + hi) / 2; D = float(np.linalg.norm(hi - lo))


def bahan(nama, warna, kasar, metal=0):
    m = bpy.data.materials.new(nama); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"].inputs; p["Base Color"].default_value = (*warna, 1); p["Roughness"].default_value = kasar; p["Metallic"].default_value = metal; return m


if mode == "zebra" or not any(o.data.materials for o in O):
    m = bahan("zebra", (.9, .9, .9), .03, 1) if mode == "zebra" else bahan("polos", (.45, .5, .55), .4)
    for o in O: o.data.materials.clear(); o.data.materials.append(m)
w = s.world = bpy.data.worlds.new("w"); w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; tc = n.new("ShaderNodeTexCoord"); sp = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Generated"], sp.inputs[0]); r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; h = n.new("ShaderNodeMath")
if mode == "zebra":
    h.operation = "MULTIPLY"; h.inputs[1].default_value = 14; q = n.new("ShaderNodeMath"); q.operation = "SINE"; l.new(sp.outputs["Z"], h.inputs[0]); l.new(h.outputs[0], q.inputs[0]); l.new(q.outputs[0], r.inputs[0]); e[1].position = .12; e[0].color = (.02, .02, .02, 1)
else:
    h.operation = "MULTIPLY_ADD"; h.inputs[1].default_value = h.inputs[2].default_value = .5; l.new(sp.outputs["Z"], h.inputs[0]); l.new(h.outputs[0], r.inputs[0]); e[0].color = (.05, .05, .055, 1); e[1].position = .49; e[1].color = (.09, .09, .095, 1)
    for p, c in ((.51, .2), (.585, .26), (.62, .85), (.8, 1.1), (1, .9)): e.new(p).color = (c, c, c * 1.02, 1)
l.new(r.outputs[0], n["Background"].inputs[0]); s.view_settings.view_transform = "Standard"
if mode == "akhir":
    s.render.engine = "CYCLES"; s.cycles.samples = 24; s.cycles.use_denoising = True; s.cycles.max_bounces = 8; s.render.use_persistent_data = True
    p = bpy.context.preferences.addons["cycles"].preferences; s.cycles.device = "CPU"
    for jenis in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try: p.compute_device_type = jenis
        except TypeError: continue  # jenis ini tidak ada di sistem operasi ini
        p.get_devices()
        if any(d.type == jenis for d in p.devices):
            for d in p.devices: d.use = d.type in (jenis, "CPU") if jenis == "METAL" else d.type == jenis
            s.cycles.device = "GPU"; break
    bpy.ops.mesh.primitive_plane_add(size=12 * D, location=(T[0], T[1], lo[2])); lantai = bpy.context.object; lantai.data.materials.append(bahan("lantai", (.16, .165, .17), .45))
    lampu = []
    for x, y, z, a, b, en in ((0, 0, 1, .5, 1.3, 9), (-1.3, 0, .6, .3, 1.5, 5), (1.3, 0, .6, .3, 1.5, 5), (0, -1.6, .6, .8, .25, 2), (0, 1.6, .6, .8, .25, 2)):
        k = bpy.data.lights.new("k", "AREA"); k.shape = "RECTANGLE"; k.size = a * D; k.size_y = b * D; k.energy = en * D * D; q = bpy.data.objects.new("k", k); s.collection.objects.link(q); lampu.append((q, x, y, z))
else: s.render.engine = "BLENDER_EEVEE"; s.eevee.taa_render_samples = 16
def cam_vec(M): v, a = Matrix(M).to_quaternion().to_axis_angle(); return np.array(v) * a


for f in J["foto"].values():
    if "sudut" in f:  # sudut bebas: kamera 85 mm mengarah ke tengah benda, jarak secukupnya supaya seluruhnya masuk
        az, el, zoom = f["sudut"]; az, el = np.radians([az, el]); q = Matrix.Rotation(az, 3, "Z") @ Matrix.Rotation(np.pi / 2 - el, 3, "X"); Rm = np.diag([1, -1, -1.]) @ np.array(q).T
        W, H = 4, 3; fo = 85 / 36 * W; f["wh"] = W, H; f["kamera"] = [np.log(fo), *cam_vec(Rm), *(-Rm @ T * 1000 + [0, 0, 3.3 * D * 1000 / zoom])]
    c = np.array(f["kamera"]); W, H = f["wh"]; a = np.linalg.norm(c[1:4]); Rm = np.array(Matrix.Rotation(a, 3, Vector(c[1:4] / a))); t = -Rm.T @ c[4:7] / 1000; M = Rm.T @ np.diag([1, -1, -1.])
    if mode == "akhir":  # kamera di bawah lantai hanya melihat lantai, jadi lantainya disembunyikan dan lampunya dibalik ke bawah
        bawah = bool(t[2] < lo[2]); lantai.hide_render = bawah
        for q, x, y, z in lampu: q.location = Vector(T) + Vector((x, y, -z if bawah else z)) * D; q.rotation_euler = (Vector(T) - q.location).to_track_quat("-Z", "Y").to_euler()
    cd = bpy.data.cameras.new("k"); o = bpy.data.objects.new("k", cd); s.collection.objects.link(o); o.matrix_world = Matrix([[*M[i], t[i]] for i in range(3)] + [[0, 0, 0, 1]])
    cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36; cd.lens = float(np.exp(c[0])) * 36 / W; cd.clip_start = D / 100; cd.clip_end = 100 * D + float(np.linalg.norm(t)); s.camera = o; s.render.resolution_x = J["lebar"]; s.render.resolution_y = round(J["lebar"] * H / W); s.render.resolution_percentage = 100; s.render.filepath = f["keluar"]; bpy.ops.render.render(write_still=True)
