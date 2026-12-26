# Печёт свет. Большие поверхности: картинки (карты света). Мебель и листва: цвет в вершинах. В вершинах храним корень из яркости / 6.
import sys, os, time, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stage import *
OUT = sys.argv[-1]; Q = float(os.environ.get('Q', 1)); PART = os.environ.get('PART', 'vm'); gpu(); ready(); enc = lambda a: np.sqrt(np.clip(a/6, 0, 1))
sel = lambda o: (bpy.ops.object.select_all(action='DESELECT'), o.select_set(True), setattr(bpy.context.view_layer.objects, 'active', o))
def attr(me): c = me.color_attributes.get('Color') or me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = c; me.color_attributes.render_color_index = me.color_attributes.find('Color'); return c
def vbake(o, spp): sel(o); attr(o.data); sc.cycles.samples = max(4, int(spp*Q)); bpy.ops.object.bake(type='DIFFUSE', target='VERTEX_COLORS', pass_filter={'DIRECT', 'INDIRECT'})
def get(me): c = me.color_attributes['Color']; a = np.empty(len(c.data)*4, np.float32); c.data.foreach_get('color', a); return a.reshape(-1, 4)
def put(me, a): a[:, 3] = 1; me.color_attributes['Color'].data.foreach_set('color', a.astype(np.float32).ravel())
def canvas(me, a):      # углы холста спрятаны под рамой и выходят чёрными: берём свет с лицевой стороны рамы рядом
    names = [m.name for m in me.materials]; co = np.array([v.co for v in me.vertices]) if any(n.endswith('_canvas') for n in names) else None
    for p in me.polygons:
        n = names[p.material_index]
        if not n.endswith('_canvas'): continue
        fr = np.array(sorted({v for q in me.polygons if names[q.material_index] == n[:-7] for v in q.vertices})); fr = fr[np.linalg.norm(co[fr]-np.array(p.center), axis=1) < .7]; L = np.percentile(a[fr, :3], 75, axis=0); print('CANVAS OK', me.name, len(fr), L.round(3), flush=True)
        a[list(p.vertices), :3] = L
if 'v' in PART:
    t = time.time(); probe = D.materials.new('probe'); probe.use_nodes = True
    far = {}
    for o in [o for o in D.objects if o.type == 'MESH' and (o.name[:2] in ('P0', 'P1', 'P2') or o.name in ('remote',) or o.name.split('.')[0] in ('tree', 'far', 'green', 'vines', 'pots'))]:
        me = o.data; leaf = me.materials[0].name in ('leaves', 'vine')
        if me.name in far: continue
        far[me.name] = 1
        if not leaf: vbake(o, 160 if o.name[0] == 'P' else 48); a = get(me); canvas(me, a); a[:, :3] = enc(np.maximum(a[:, :3], .02)); put(me, a); continue
        # лист прозрачный, поэтому меряем свет маленькой площадкой перед каждой карточкой и смешиваем обе её стороны (лист просвечивает)
        n = len(me.polygons); c = np.empty(n*3, np.float32); me.polygons.foreach_get('center', c); c = c.reshape(-1, 3); nr = np.empty(len(me.corner_normals)*3, np.float32); me.corner_normals.foreach_get('vector', nr); nr = nr.reshape(-1, 4, 3).mean(1); nr /= np.linalg.norm(nr, axis=1, keepdims=True)
        res = []
        for sg in (1, -1):
            m = nr*sg; h = np.where(np.abs(m[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); u = np.cross(h, m); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(m, u); k = c+m*.05; e = .02
            V = np.stack([k-u*e-v*e, k+u*e-v*e, k+u*e+v*e, k-u*e+v*e], 1).reshape(-1, 3); pm = D.meshes.new('pr'); pm.from_pydata(V, [], np.arange(n*4).reshape(-1, 4)); pm.materials.append(probe); p = D.objects.new('pr', pm); sc.collection.objects.link(p); p.matrix_world = o.matrix_world; p.visible_shadow = p.visible_diffuse = p.visible_glossy = p.visible_transmission = False
            vbake(p, 40); res.append(get(pm)[:, :3].reshape(n, 4, 3).mean(1)); D.objects.remove(p); D.meshes.remove(pm)
        L = res[0]*.72+res[1]*.38; L = np.maximum(L, L.mean(0)*.22); attr(me); a = np.ones((n*4, 4), np.float32); a[:, :3] = np.repeat(enc(L), 4, 0); put(me, a)
    print('BAKED вершины', round(time.time()-t), 's', flush=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in D.objects:
        if o.type == 'MESH' and o.name[:3] != 'car': o.hide_render = False; o.select_set(True)
    for n in ('G', 'E', 'I1', 'I2', 'N', 'tufts'): l = D.objects[n].data.uv_layers; l.active = l['LM']; l['UVMap'].active_render = True
    bpy.ops.export_scene.gltf(filepath=OUT+'/house.glb', use_selection=True, export_format='GLB', export_image_format='AUTO', export_yup=True, export_lights=False, export_cameras=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True); ready(); print('EXPORT OK', flush=True)
for m in [m for m in D.materials if m.node_tree]:
    for l in list(m.node_tree.links):
        if l.to_socket.name == 'Normal' and l.to_node.type == 'BSDF_PRINCIPLED': m.node_tree.links.remove(l)
def bake(n, res, spp):
    t = time.time(); o = D.objects[n]; name = 'lm'+n; im = D.images.new(name, res, res, float_buffer=True, alpha=False); sc.cycles.samples = max(1, int(spp*Q)); sel(o); o.data.uv_layers.active = o.data.uv_layers['LM']
    for m in o.data.materials: q = m.node_tree.nodes.get('LMT') or m.node_tree.nodes.new('ShaderNodeTexImage'); q.name = 'LMT'; q.image = im; m.node_tree.nodes.active = q
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=4, margin_type='EXTEND', uv_layer='LM', use_clear=True)
    g = D.node_groups.new('c'+name, 'CompositorNodeTree'); g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); i = g.nodes.new('CompositorNodeImage'); i.image = im; dn = g.nodes.new('CompositorNodeDenoise'); go = g.nodes.new('NodeGroupOutput')
    g.links.new(i.outputs[0], dn.inputs[0]); g.links.new(dn.outputs[0], go.inputs[0]); sc.compositing_node_group = g; sc.render.use_compositing = True; s = sc.render.image_settings; s.file_format = 'OPEN_EXR'; s.color_mode = 'RGB'; s.color_depth = '16'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0; sc.render.resolution_x = sc.render.resolution_y = res; sc.render.filepath = f'{OUT}/{name}.exr'; bpy.ops.render.render(write_still=True)
    print('BAKED', name, round(time.time()-t), 's', flush=True)
    D.images.remove(im)
if 'm' in PART:
    for a in (('I1', 3072, 240), ('I2', 3072, 240), ('N', 2048, 60), ('E', 4096, 60), ('G', 4096, 60)): bake(*a) if a[0] in os.environ.get('MAPS', 'I1 I2 N E G').split() else None
if 'e' in PART:      # карты света в 8 бит: корень 4-й степени даёт тени больше ступеней яркости, иначе на стенах видны пятна
    for n in ('I1', 'I2', 'N', 'E', 'G'):
        f = f'{OUT}/lm{n}.exr'
        if not os.path.exists(f): continue
        e = D.images.load(f); r = e.size[0]; p = np.empty(r*r*4, np.float32); e.pixels.foreach_get(p); p = p.reshape(-1, 4); p[:, :3] = np.clip(p[:, :3]/6, 0, 1)**.25; p[:, 3] = 1
        w = D.images.new('w'+n, r, r); w.colorspace_settings.name = 'Non-Color'; w.pixels.foreach_set(p.ravel()); w.filepath_raw = f'{OUT}/lm{n}.png'; w.file_format = 'PNG'; w.save(); print('ENC OK', n, flush=True)
print('BAKE OK')
