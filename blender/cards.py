# Снимает «фото» веток с отсканированных деревьев (Poly Haven): из этих карточек собраны кроны, кусты и трава.
import bpy, sys, os, math, random, bmesh, numpy as np
from mathutils import Vector, Matrix
A = sys.argv[-1]; O = A+'/hgen'; D = bpy.data; random.seed(4); rng = np.random.default_rng(1)
def shot(id, pick, R, out, seed, aspect=1, up=False, noise=.25, tint=(1, 1, 1), N=900):
    bpy.ops.wm.read_factory_settings(use_empty=True); random.seed(seed); sc = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=f'{A}/m/{id}/{id}.gltf')
    ob = [o for o in D.objects if o.type == 'MESH']; pts = []
    if up:                                                         # трава: собираем крупные пучки в один
        for o in ob[:]:
            if 'mid' not in o.name: ob.remove(o); D.objects.remove(o)
            else: o.location.x = random.uniform(-.16, .16); o.location.y = 0
        bpy.context.view_layer.update()
    P = []
    for o in ob:
        n = len(o.data.vertices); co = np.empty(n*3, np.float32); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); m = np.array(o.matrix_world); co = co@m[:3, :3].T+m[:3, 3]; P.append(co)
        if any(pick in s.material.name for s in o.material_slots): pts.append(co)
    L = np.concatenate(pts); print('SRC', id, [o.name for o in ob], L.min(0).round(2), L.max(0).round(2), flush=True)
    if up: c = Vector((L[:, 0].mean(), L[:, 1].mean(), 0)); q = Matrix.Identity(3)
    else:
        cand = L[rng.integers(0, len(L), 60)]; dens = [(np.sum((L-p)**2, 1) < (R*.8)**2).sum() for p in cand]; c = Vector(cand[int(np.argsort(dens)[-3-seed % 9])]); v = (c-Vector(L.mean(0))).normalized(); q = v.to_track_quat('Z', 'Y').to_matrix()
    M = np.array(q.transposed()); keep = []
    for o, co in zip(ob, P):                                       # берём только грани внутри неровного шара
        l = (co-np.array(c))@M.T; ang = np.arctan2(l[:, 1], l[:, 0]); r = R*(1-noise*.5+noise*.5*np.sin(ang*5+seed)*np.sin(ang*3+2)); ok = (np.hypot(l[:, 0], l[:, 1]) < r) & (np.abs(l[:, 2]) < R*.42) if not up else np.ones(len(l), bool)
        bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v, k in zip(bm.verts, ok) if not k], context='VERTS'); trunk = [i for i, s in enumerate(o.material_slots) if s.material.name == id and len(o.material_slots) > 1]; bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in trunk], context='FACES'); bm.to_mesh(o.data); bm.free()
        w = o.matrix_world.copy(); o.parent = None; o.matrix_world = w
        for s in o.material_slots:
            n = s.material.node_tree; b = next(x for x in n.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0
            for k in list(n.links):
                if k.to_node == b and k.to_socket.name in ('Roughness', 'Metallic'): n.links.remove(k)
    w = D.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = next(x for x in w.node_tree.nodes if x.type == 'BACKGROUND'); bg.inputs[0].default_value = (*tint, 1); bg.inputs[1].default_value = 1.15
    ca = D.cameras.new('c'); ca.type = 'ORTHO'; co = D.objects.new('c', ca); sc.collection.objects.link(co); sc.camera = co
    if up: h = .34; ca.ortho_scale = h*aspect; co.location = c+Vector((0, -5, h/2)); co.rotation_euler = (math.pi/2, 0, 0)
    else: ca.ortho_scale = R*2.08; co.matrix_world = Matrix.Translation(c+q@Vector((0, 0, R*3))) @ q.to_4x4()
    sc.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); [setattr(d, 'use', d.type == 'OPTIX') for d in p.devices]; sc.cycles.device = 'GPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = N; sc.render.resolution_y = N//aspect; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
which = sys.argv[-2]
if which == 'a': shot('island_tree_02', 'leaves', .42, O+'/c_plane.png', 3)
if which == 'b': shot('tree_small_02', 'leaves', .36, O+'/c_fruit.png', 2)
if which == 'b': shot('tree_small_02', 'leaves', .27, O+'/c_small.png', 5)
if which == 'c': shot('periwinkle_plant', '', .22, O+'/c_rose.png', 2); shot('grass_medium_01', '', .5, O+'/c_blades.png', 1, 2, True)
print('CARDS OK')
