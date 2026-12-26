# Собирает дом и участок по plan.json. Z вверх, метры, x восток, y север.
# Группы: G участок, E дом снаружи, I1/I2 внутри этажей, V зелень, cap1/cap2 «срез» стен.
import bpy, bmesh, sys, math, random, json
from mathutils import Vector, Matrix
A, OUT, PLAN = sys.argv[-3:]; P = json.load(open(PLAN, encoding='utf8')); random.seed(11); D = bpy.data
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; V3 = Vector
F1, F2 = P['z']['floor']; C1, C2 = P['z']['ceil']; RZ = P['z']['roof']; S = P['site']

def mat(name, tex=None, nor=None, col=(.8,)*3, rough=.6, metal=0, emit=0, ns=1, alpha=False):
    m = D.materials.new(name); m.use_nodes = True; n = m.node_tree; b = next(x for x in n.nodes if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    def img(f, data):
        t = n.nodes.new('ShaderNodeTexImage'); t.image = D.images.load(f'{A}/{f}', check_existing=True)
        if data: t.image.colorspace_settings.name = 'Non-Color'
        return t
    if tex:
        t = img(tex, 0); n.links.new(t.outputs[0], b.inputs['Base Color'])
        if alpha:
            c = n.nodes.new('ShaderNodeMath'); c.operation = 'GREATER_THAN'; c.inputs[1].default_value = .45; n.links.new(t.outputs[1], c.inputs[0]); n.links.new(c.outputs[0], b.inputs['Alpha'])
    if nor: k = n.nodes.new('ShaderNodeNormalMap'); k.inputs[0].default_value = ns; n.links.new(img(nor, 1).outputs[0], k.inputs[1]); n.links.new(k.outputs[0], b.inputs['Normal'])
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m
M = dict(
 brick=mat('brick', 'hgen/brick.jpg', 'tex/yellow_brick_nor.jpg', rough=.9), pave=mat('pave', 'hgen/pave.jpg', 'tex/herringbone_brick_02_nor.jpg', rough=.85), stone=mat('stone', 'hgen/stone.jpg', 'tex/rectangular_paving_nor.jpg', rough=.55),
 grass=mat('grass', 'hgen/grass.jpg', 'tex/sparse_grass_nor.jpg', rough=1), plinth=mat('plinth', 'hgen/plinth.jpg', 'tex/stone_tile_wall_nor.jpg', rough=.7), asphalt=mat('asphalt', 'hgen/asphalt.jpg', 'tex/clean_asphalt_nor.jpg', rough=.9),
 stucco=mat('stucco', nor='tex/white_stucco_nor.jpg', col=(.74, .69, .60), rough=.95, ns=.5), timber=mat('timber', 'hgen/timber.jpg', 'tex/smoke_speckled_veneer_nor.jpg', rough=.5), carved=mat('carved', 'hgen/carved.jpg', rough=.5),
 tile=mat('tile', 'hgen/tile.jpg', rough=.15), panjara=mat('panjara', 'hgen/panjara.png', rough=.6, alpha=True), bronze=mat('bronze', col=(.045, .035, .028), rough=.4, metal=.5), soil=mat('soil', col=(.07, .045, .03), rough=1),
 roofg=mat('roofg', nor='tex/white_stucco_nor.jpg', col=(.36, .34, .31), rough=1), solar=mat('solar', col=(.008, .014, .04), rough=.12), base=mat('base', col=(.10, .085, .075), rough=.8), clay=mat('clay', col=(.46, .30, .19), rough=.95),
 lamp=mat('lamp', col=(1, .75, .42), emit=3), cushR=mat('cushR', 'hgen/clothR.jpg', 'tex/rough_linen_nor.jpg', rough=1), cushB=mat('cushB', 'hgen/clothB.jpg', 'tex/rough_linen_nor.jpg', rough=1), linen=mat('linen', 'gen/linen.jpg', rough=.95), taupe=mat('taupe', 'gen/taupe.jpg', rough=.95), boucle=mat('boucle', 'gen/boucle.jpg', 'tex/curly_teddy_natural_nor.jpg', rough=.95),
 plaster=mat('plaster', col=(.80, .75, .67), rough=.95), parquet=mat('parquet', 'hgen/parquet.jpg', 'tex/herringbone_parquet_nor.jpg', rough=.4), marble=mat('marble', 'gen/marble.jpg', rough=.15), white=mat('white', col=(.82, .81, .78), rough=.3), rug=mat('rug', 'gen/rug.jpg', rough=1), rugR=mat('rugR', 'hgen/gilam.jpg', rough=1),
 black=mat('black', col=(.012,)*3, rough=.25), glass=mat('glass', col=(.03, .04, .045), rough=.04), water=mat('water', col=(.02, .22, .27), rough=.05), cap=mat('cap', col=(.02, .018, .017), rough=1),
 leaves=mat('leaves', 'hgen/leaves.png', rough=.75, alpha=True), vine=mat('vine', 'hgen/vine.png', rough=.75, alpha=True), blades=mat('blades', 'hgen/blades.png', rough=1, alpha=True), bark=mat('bark', 'tex/bark_willow_diff.jpg', 'tex/bark_willow_nor.jpg', rough=1), barkP=mat('barkP', 'tex/bark_platanus_diff.jpg', 'tex/bark_platanus_nor.jpg', rough=1), curt=mat('curt', 'gen/linen.jpg', col=(.8, .77, .7), rough=1), rooft=mat('rooft', 'tex/clay_roof_tiles_02_diff.jpg', 'tex/clay_roof_tiles_02_nor.jpg', rough=.9), roofm=mat('roofm', 'tex/grey_roof_01_diff.jpg', 'tex/grey_roof_01_nor.jpg', rough=.6),
 stucco2=mat('stucco2', nor='tex/white_stucco_nor.jpg', col=(.62, .50, .36), rough=.95, ns=.5), nwin=mat('nwin', col=(.02, .025, .03), rough=.1), chrome=mat('chrome', col=(.75, .75, .75), rough=.15, metal=1), mirror=mat('mirror', col=(.9, .9, .9), rough=.02, metal=1), screen=mat('screen', col=(.004,)*3, rough=.12), btn=mat('btn', col=(.10, .095, .09), rough=.55), pwr=mat('pwr', col=(.5, .02, .01), rough=.4), green=mat('green', col=(.05, .13, .10), rough=.35))
TILE = dict(brick=1.5, pave=1.6, stone=2.4, grass=3, plinth=1.6, asphalt=4, stucco=2, timber=1.6, carved=.55, tile=.42, panjara=.46, roofg=2, linen=.7, taupe=.6, boucle=.7, parquet=1.9, marble=2, rug=1, rugR=.42, cushR=.5, cushB=.5, curt=.7, rooft=2.4, roofm=2.4, stucco2=2, bark=1.2, barkP=1.4)
G = {k: [] for k in ('G', 'E', 'I1', 'I2', 'N', 'P0', 'P1', 'P2', 'V', 'screen', 'remote', 'cap1', 'cap2', 'glass', 'water')}

def boxuv(me, t, swap=False):
    u = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        n = p.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; u.data[l].uv = ([(c.z/t, c.y/t), (c.z/t, c.x/t), (c.y/t, c.x/t)] if swap else [(c.y/t, c.z/t), (c.x/t, c.z/t), (c.x/t, c.y/t)])[ax]
def add(me, m, g, uv=True):
    o = D.objects.new(m, me); sc.collection.objects.link(o); me.materials.clear(); me.materials.append(M[m])
    if uv: d = [max(v.co[i] for v in me.vertices)-min(v.co[i] for v in me.vertices) for i in range(3)]; boxuv(me, TILE.get(m, 1), m == 'timber' and (d[2] > max(d[:2]) or d[1] > max(d[0], d[2])))   # волокна вдоль доски
    G[g].append(o); return o
def fin(bm, bev=0, seg=2, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .6], offset=bev, segments=seg, profile=.5, affect='EDGES'); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = D.meshes.new('m'); bm.to_mesh(me); bm.free()
    if bev or smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(42))
    return me
def box(g, m, x0, y0, z0, x1, y1, z1, bev=0, rot=0, seg=2):
    if x1-x0 < 1e-4 or y1-y0 < 1e-4 or z1-z0 < 1e-4: return
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); c = V3(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2))
    for v in bm.verts: v.co = V3((v.co.x*(x1-x0), v.co.y*(y1-y0), v.co.z*(z1-z0)))
    sw = m == 'timber' and (z1-z0 > max(x1-x0, y1-y0) or y1-y0 > max(x1-x0, z1-z0)); me = fin(bm, bev, seg); o = add(me, m, g, False); boxuv(me, TILE.get(m, 1), sw) if rot else None
    me.transform(Matrix.Translation(c) @ Matrix.Rotation(rot, 4, 'Z'))
    if not rot: boxuv(me, TILE.get(m, 1), sw)
    return o
def lathe(g, m, pts, x, y, z, n=24, a0=0, a1=math.tau):
    full = a1-a0 > 6.28; k = n if full else n+1
    bm = bmesh.new(); R = [[bm.verts.new((x+r*math.cos(a0+(a1-a0)*t/n), y+r*math.sin(a0+(a1-a0)*t/n), z+h)) for t in range(k)] for r, h in pts]
    for a, b in zip(R, R[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i+1) % k], b[(i+1) % k], b[i]))
    if full: bm.faces.new(R[0]); bm.faces.new(R[-1])
    else: bm.faces.new([r[0] for r in R]); bm.faces.new([r[-1] for r in R]); [bm.faces.new((R[-1][i], R[-1][i+1], R[0][i+1], R[0][i])) for i in range(n)]
    return add(fin(bm, smooth=True), m, g)

# ================= СТЕНЫ
WALLH = [(.42, F2, C1), (F2, RZ, C2)]
def segs(w, s, e, zlo, zhi, fz):
    """куски стены между проёмами: (от, до, низ, верх)"""
    p = s; r = []
    for o in sorted(w['o'], key=lambda o: o['at']):
        a, b = o['at']-o['w']/2, o['at']+o['w']/2; r.append((p, a, zlo, zhi)); r.append((a, b, zlo, fz+o['sill'])) if o['sill'] else (r.append((a, b, zlo, fz)) if zlo < fz else 0); r.append((a, b, fz+o['head'], zhi)); p = b
    return r+[(p, e, zlo, zhi)]
def put(g, m, w, seg, t0, t1):
    a, b, lo, hi = seg; box(g, m, a, t0, lo, b, t1, hi) if w['dir'] == 'x' else box(g, m, t0, a, lo, t1, b, hi)
def trim(ws, w, v):
    if any(q['dir'] != w['dir'] and abs(q['c']-v) < .01 and q['out'] in ('N', 'S', 'E', 'W') and q['a'] <= w['c'] <= q['b'] for q in ws): return .4
    return .1
for fi, f in enumerate(P['floors']):
    zlo, zhi, zc = WALLH[fi]; fz = P['z']['floor'][fi]; I = f'I{fi+1}'; cap = f'cap{fi+1}'; ws = f['walls']; zcut = fz+P['cut']
    for w in ws:
        ext = w['out'] in ('N', 'S', 'E', 'W'); c = w['c']; s, e = w['a'], w['b']
        if ext:
            inn = 1 if w['out'] in ('S', 'W') else -1; t0, t1 = sorted((c, c+inn*.385)); k0, k1 = sorted((c+inn*.385, c+inn*.4)); wing = c == 3
            if w['dir'] == 'y': s += .4; e -= 0 if wing else .4
            for q in segs(w, s, e, zlo, zhi, fz): put('E', 'brick' if fi == 0 else 'stucco', w, q, t0, t1)
            for q in segs(w, w['a']+.4, w['b']-(.0 if w['dir'] == 'x' and w['b'] == 3 else .4), fz, zc, fz): put(I, 'plaster', w, q, k0, k1)
            lo, hi = sorted((c, c+inn*.4))
        else:
            s += .1 if w['out'] == 'IN' else trim(ws, w, s); e -= trim(ws, w, e); lo, hi = c-.1, c+.1
            for q in segs(w, s, e, fz, zc, fz): put(I, 'plaster', w, q, lo, hi)
        for q in segs(w, s, e, zcut-.02, zcut, zcut-9): pass
        p = s                                        # тёмный срез стен на высоте 1,5 м, с пропуском окон и дверей
        for o in sorted(w['o'], key=lambda o: o['at'])+[None]:
            q = (p, o['at']-o['w']/2 if o else e)
            put(cap, 'cap', w, (*q, zcut-.012, zcut-.002), lo, hi)
            if o: p = o['at']+o['w']/2; put(cap, 'cap', w, (q[1], p, zcut-.012, zcut-.002), lo, hi) if o['sill'] > P['cut'] else None
        for o in w['o']:                             # рамы, стёкла, двери
            a, b = o['at']-o['w']/2, o['at']+o['w']/2; z0, z1 = fz+o['sill'], fz+o['head']; mid = c+(inn*.2 if ext else 0); g = 'E' if ext else I
            T = lambda gg, m, u0, u1, h0, h1, d0, d1, **k: box(gg, m, u0, mid+d0, h0, u1, mid+d1, h1, **k) if w['dir'] == 'x' else box(gg, m, mid+d0, u0, h0, mid+d1, u1, h1, **k)
            inn2 = inn if ext else 1; side = lambda d0, d1: sorted((d0*inn2, d1*inn2))
            if o['kind'] == 'win':
                fr = .055; n = max(1, round(o['w']/1.0)); T('E', 'bronze', a, b, z0, z0+fr, -.045, .045); T('E', 'bronze', a, b, z1-fr, z1, -.045, .045)
                for i in range(n+1): u = a+(b-a-fr)*i/n; T('E', 'bronze', u, u+fr, z0+fr, z1-fr, -.04, .04)
                T('glass', 'glass', a+fr, b-fr, z0+fr, z1-fr, -.004, .004)
                if o['sill'] and ext: d = -inn; T('E', 'stone', a-.06, b+.06, z0-.05, z0, *sorted((d*.18, d*.26))); T(I, 'marble', a-.04, b+.04, z0-.03, z0, *side(.06, .27))
            elif o['kind'] == 'glassdoor':                   # раздвижная дверь открыта: обе створки стоят слева, справа проход
                fr = .07; h = o['at']+.03; T('E', 'bronze', a, b, z1-fr, z1, -.09, .09); T('E', 'bronze', a, a+.05, z0, z1-fr, -.09, .09); T('E', 'bronze', b-.05, b, z0, z1-fr, -.09, .09)
                for d in (-.045, .045):
                    T('E', 'bronze', a+.05, a+.05+fr, z0, z1-fr, d-.03, d+.03); T('E', 'bronze', h-fr, h, z0, z1-fr, d-.03, d+.03); T('E', 'bronze', a+.05+fr, h-fr, z0, z0+fr, d-.03, d+.03)
                T('glass', 'glass', a+.05+fr, h-fr, z0+fr, z1-fr, -.05, -.042)
            elif o['kind'] in ('main', 'door'):
                gg = 'E' if ext else I; e_ = .21 if ext else .115; q = .09 if ext else .05
                T(gg, 'timber', a-.0, a+q, z0, z1, -e_, e_); T(gg, 'timber', b-q, b, z0, z1, -e_, e_); T(gg, 'timber', a+q, b-q, z1-q, z1, -e_, e_)
                for hinge, L, sg in (((a+q, (b-a)/2-q, 1), (b-q, (b-a)/2-q, -1)) if ext else ((a+q, b-a-2*q, 1),)):   # полотно распахнуто внутрь
                    u0, u1 = sorted((hinge, hinge+sg*.045)); T(gg, 'carved' if ext else 'timber', u0, u1, z0+.01, z1-q-.01, *side(e_ if ext else .1, (e_ if ext else .1)+L)); k0, k1 = sorted((u1 if sg > 0 else u0-.05, (u1 if sg > 0 else u0-.05)+.05)); T(gg, 'chrome', k0, k1, z0+1.0, z0+1.03, *side(e_+L-.16, e_+L-.04))
            # шторы
            if ext and o['w'] >= 1.2 and o['kind'] in ('win', 'glassdoor') and fz+o['sill'] < fz+1.2:
                c_ = c+inn*.52; hz = min(z1+.16, zc-.1); lo_, hi_ = a-.42, b+.42
                other = [q for q in w['o'] if q is not o]
                if all(abs(q['at']-o['at']) > (q['w']+o['w'])/2+.3 for q in other): spans = ((lo_, a-.02), (b+.02, hi_))
                else: spans = ()
                for u0, u1 in spans:
                    bm = bmesh.new(); n = 22; row = [[bm.verts.new((u, c_+.035*math.sin(i*1.75)+.01*math.sin(i*.9), h_) if w['dir'] == 'x' else (c_+.035*math.sin(i*1.75)+.01*math.sin(i*.9), u, h_)) for i, u in ((i, u0+(u1-u0)*i/n) for i in range(n+1))] for h_ in (fz+.02, hz)]
                    [bm.faces.new((row[0][i], row[0][i+1], row[1][i+1], row[1][i])) for i in range(n)]; me = D.meshes.new('c'); bm.to_mesh(me); bm.free(); me.shade_smooth(); add(me, 'curt', I)['nocol'] = 1
                if spans: q = (lo_-.05, c_-.012, hz, hi_+.05, c_+.012, hz+.024) if w['dir'] == 'x' else (c_-.012, lo_-.05, hz, c_+.012, hi_+.05, hz+.024); box(I, 'bronze', *q)
        # плинтус и карниз
        for sd in ((inn*.4,) if ext else (.1, -.1)):
            g0, g1 = sorted((c+sd, c+sd+math.copysign(.014, sd))); k0, k1 = sorted((c+sd, c+sd+math.copysign(.05, sd))); e0, e1 = (w['a']+.4, w['b']-(0 if w['dir'] == 'x' and w['b'] == 3 else .4)) if ext else (s, e)
            for q in segs(w, e0, e1, fz, fz+.1, fz):
                if q[2] == fz and q[3] == fz+.1: put(I, 'white', w, q, g0, g1)
            put(I, 'white', w, (e0, e1, zc-.07, zc), k0, k1)

# ================= ДОМ СНАРУЖИ
av, te, sx = P['aivan'], P['terrace'], P['stairs']
for x0, y0, x1, y1 in ((-8.06, 3.94, 9.06, 14.06), (2.94, -3.06, 9.06, 3.94)): box('E', 'plinth', x0, y0, -.02, x1, y1, .42)
box('E', 'stone', av['x0']-.06, av['y0']-.1, 0, 2.94, 3.94, .45, .01)                          # пол айвана и ступени
for i, d in enumerate((.35, .7)): box('E', 'stone', .2, .9-d, 0, 2.94, .9-d+.36, .30-.15*i, .008)
box('E', 'tile', .2, .895, .06+.25, 2.94, .902, .42)
def column(x, y, z0, z1):                                                                       # резная колонна: каменная база, «кувшин», сужение кверху
    box('E', 'stone', x-.24, y-.24, z0, x+.24, y+.24, z0+.3, .02); h = z1-z0
    prof = [(.13, .30), (.17, .34), (.20, .42), (.225, .56), (.21, .72), (.15, .86), (.105, .95), (.12, .99), (.12, 1.03), (.105, 1.07), (.155, 1.25), (.16, 1.6), (.15, h*.6), (.125, h-.75), (.15, h-.72), (.15, h-.66), (.115, h-.62), (.13, h-.5), (.20, h-.36), (.25, h-.3)]
    lathe('E', 'timber', prof, x, y, z0, 20); box('E', 'carved', x-.27, y-.27, z1-.3, x+.27, y+.27, z1-.12, .01); box('E', 'timber', x-.5, y-.11, z1-.12, x+.5, y+.11, z1, .01)
for x in av['cols']: column(x, av['cy'], .45, 7.32)
box('E', 'timber', -8.2, av['cy']-.13, 7.32, 3.3, av['cy']+.13, 7.65, .01)
# балкон второго этажа и перила-панджара
by = P['balcony']['y0']; box('E', 'timber', -8, by, 3.80, 3, 3.999, 3.98); box('E', 'stone', -8, by-.03, 3.98, 3, 3.999, 4.05)
def rail(x0, y0, x1, y1, z, g='E'):
    L = math.dist((x0, y0), (x1, y1)); n = max(1, round(L/1.4)); ax = abs(x1-x0) > abs(y1-y0)
    for i in range(n+1): x, y = x0+(x1-x0)*i/n, y0+(y1-y0)*i/n; box(g, 'timber', x-.035, y-.035, z, x+.035, y+.035, z+1.02)
    e = .045; q = (x0, y0-e, x1, y0+e) if ax else (x0-e, y0, x0+e, y1); box(g, 'timber', q[0], q[1], z+1.02, q[2], q[3], z+1.08); bm = bmesh.new(); bm.faces.new([bm.verts.new(v) for v in ((x0, y0, z+.08), (x1, y1, z+.08), (x1, y1, z+1.02), (x0, y0, z+1.02))]); add(fin(bm), 'panjara', g)
rail(-7.95, by+.04, 2.95, by+.04, 4.05); rail(-7.95, by+.04, -7.95, 3.98, 4.05); rail(2.95, by+.04, 2.95, 3.98, 4.05)
def screen(x0, y0, x1, y1, z0, z1, g='E'):                                                      # панель-панджара в раме
    ax = abs(x1-x0) > abs(y1-y0); r = .05; bm = bmesh.new(); bm.faces.new([bm.verts.new(v) for v in ((x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1))]); add(fin(bm), 'panjara', g)
    b = lambda u0, u1, h0, h1: box(g, 'timber', u0, y0-r/2, h0, u1, y0+r/2, h1) if ax else box(g, 'timber', x0-r/2, u0, h0, x0+r/2, u1, h1)
    a, c = (x0, x1) if ax else (y0, y1); b(a, c, z0, z0+r); b(a, c, z1-r, z1); b(a, a+r, z0+r, z1-r); b(c-r, c, z0+r, z1-r)
for x0, x1 in ((-7.75, -7.22), (-4.58, -3.92), (-1.28, -.25)): screen(x0, 3.93, x1, 3.93, 4.1, 6.85)
for x0, x1 in ((3.35, 4.65), (7.35, 8.65)): screen(x0, 3.93, x1, 3.93, 4.12, 6.85)
for y0, y1 in ((5.2, 6.25), (7.35, 8.4)): screen(-8.07, y0, -8.07, y1, F2+.25, F2+2.8)
for y0, y1 in ((5.0, 5.75), (6.65, 7.4), (10.6, 11.2), (12.0, 12.6)): screen(9.07, y0, 9.07, y1, F2+.55, F2+2.8)
# изразцовый пояс между этажами и над входом
for a in ((-8.02, 3.985, 4.4, 9.02, 13.99),): pass
box('E', 'tile', -8.015, 13.995, 3.80, 9.015, 14.015, 4.22); box('E', 'tile', 9.0, 4.0, 3.80, 9.015, 13.995, 4.22); box('E', 'tile', -8.015, 4.0, 3.80, -8.0, 13.995, 4.22)
box('E', 'tile', .0, 3.985, 3.24, 2.0, 4.0, 3.66)
# мехмонхона: парапет, терраса на крыше, пергола
box('E', 'stone', 3, -3, 3.95, 9, 4, 4.05); box('E', 'timber', 3.3, -2.7, 4.05, 8.7, 3.98, 4.09)
for q in ((3, -3, 9, -2.72), (3, -2.72, 3.28, 3.98), (8.72, -2.72, 9, 3.98)): box('E', 'brick', *q[:2], 4.05, *q[2:], 4.62)
for q in ((2.96, -3.04, 9.04, -2.68), (2.96, -2.68, 3.32, 3.98), (8.68, -2.68, 9.04, 3.98)): box('E', 'stone', *q[:2], 4.62, *q[2:], 4.69)
for x in (3.6, 8.4):
    for y in (-2.35, .9): box('E', 'timber', x-.07, y-.07, 4.09, x+.07, y+.07, 6.6)
for x in (3.6, 8.4): box('E', 'timber', x-.06, -2.7, 6.6, x+.06, 1.3, 6.8)
for i in range(14): y = -2.6+i*.29; box('E', 'timber', 3.2, y, 6.8, 8.8, y+.06, 6.93)
box('E', 'taupe', 4.0, -2.3, 4.09, 6.6, -1.45, 4.5, .06); box('E', 'taupe', 4.0, -2.36, 4.3, 6.6, -2.1, 4.85, .06); box('E', 'marble', 4.7, -.7, 4.35, 5.9, .1, 4.4, .01); box('E', 'bronze', 5.1, -.5, 4.09, 5.5, -.1, 4.35)
# крыша: тонкая плита с большим свесом, деревянный подшив, солнечные панели
rx0, rx1, ry0, ry1 = -9.5, 10.2, .15, 15.2
box('E', 'timber', rx0+.05, ry0+.05, 7.65, rx1-.05, ry1-.05, 7.70); box('E', 'bronze', rx0, ry0, 7.70, rx1, ry1, 8.02, .015); box('E', 'roofg', rx0+.25, ry0+.25, 8.02, rx1-.25, ry1-.25, 8.04)
for i in range(6):
    for j in range(2):
        x, y = -4.6+i*1.75, 8.2+j*2.9; me = fin((lambda b: (bmesh.ops.create_cube(b, size=1), b)[1])(bmesh.new())); me.transform(Matrix.Translation((x, y, 8.50)) @ Matrix.Rotation(math.radians(24), 4, 'X') @ Matrix.Diagonal((1.62, 2.0, .04, 1))); add(me, 'solar', 'E')
        for dy, h in ((-.75, .16), (.75, .82)): box('E', 'bronze', x-.7, y+dy-.02, 8.04, x+.7, y+dy+.02, 8.04+h-.02)
box('E', 'stucco', 5.8, 11.2, 8.04, 7.2, 12.6, 9.0); box('E', 'bronze', 5.7, 11.1, 9.0, 7.3, 12.7, 9.08)
def lampw(x, y, z, dx, dy): box('E', 'bronze', x-.05, y-.05, z, x+.05, y+.05, z+.3, .005); box('E', 'lamp', x-.035+dx*.03, y-.035+dy*.03, z-.03, x+.035+dx*.03, y+.035+dy*.03, z)
for x in (-7.6, -4.25, -.75, 2.4): lampw(x, 3.93, 2.7, 0, -1)
for x in (3.5, 8.5): lampw(x, -3.07, 2.7, 0, -1)
# водосток, кондиционеры не показываем

# ================= УЧАСТОК
def slabs(g, m, z0, z1, *r):
    for q in r: box(g, m, q[0], q[1], z0, q[2], q[3], z1)
po, ga, gr, pg, be = P['pool'], P['gate'], P['garage'], P['pergola'], P['bench']
holes = [(po['x0'], po['y0'], po['x1'], po['y1']), (-8, 1, 9, 14), (3, -3, 9, 4)]
xs = sorted({S['x0'], S['x1'], *[h[i] for h in holes for i in (0, 2)]}); ys = sorted({S['y0'], S['y1'], *[h[i] for h in holes for i in (1, 3)]})
bm = bmesh.new(); vg = {}
gv = lambda x, y: vg.setdefault((x, y), bm.verts.new((x, y, 0))) if (x, y) not in vg else vg[x, y]
for x0, x1 in zip(xs, xs[1:]):
    for y0, y1 in zip(ys, ys[1:]):
        cx, cy = (x0+x1)/2, (y0+y1)/2
        if not any(h[0] < cx < h[2] and h[1] < cy < h[3] for h in holes): bm.faces.new((gv(x0, y0), gv(x1, y0), gv(x1, y1), gv(x0, y1)))
LAWN = add(fin(bm), 'grass', 'G')
if LAWN.data.polygons[0].normal.z < 0: LAWN.data.flip_normals()
# улица: тротуар, арык с мостиками, дорога
X0, X1 = S['x0'], S['x1']
box('G', 'stone', X0, -20, -.5, X1, -18, .0); box('G', 'grass', X0, -21.9, -.5, X1, -20.55, -.03); box('G', 'asphalt', X0, -25, -.5, X1, -22.05, -.12); box('G', 'plinth', X0, -22.05, -.5, X1, -21.9, .02)
box('G', 'plinth', X0, -20.55, -.5, X1, -20, -.36); G['water'].append(box('water', 'water', X0, -20.45, -.3, X1, -20.1, -.2)); G['water'].pop()
for a, b in ((-20.55, -20.45), (-20.1, -20)): box('G', 'stone', X0, a, -.36, X1, b, .02)
for a, b in ((ga['x']-1.1, ga['x']+1.1), (gr['x0']-.1, gr['x1']+.1)): box('G', 'stone', a, -22.0, -.02, b, -19.98, .035)
# дорожки
slabs('G', 'pave', .0, .035, (ga['x']-.8, -17.7, ga['x']+.8, .2), (gr['x0'], -17.9, gr['x1'], gr['y1']), (-9.0, -.8, ga['x']-.8, .9), (-9.3, .9, -8.06, 15.6), (-8.06, 14.06, 10.4, 15.6), (9.06, -3.6, 10.4, 14.06), (ga['x']+.8, -4.4, 10.4, -3.06), (pg['x1'], -11.9, be['x']-be['r']+.1, -10.5), (be['x']+be['r']-.1, -11.9, ga['x']-.8, -10.5), (-9.0, -10.5, -8.2, -.8))
lathe('G', 'pave', [(.001, 0), (be['r'], 0), (be['r'], .04), (.001, .04)], be['x'], be['y'], 0, 64); lathe('G', 'tile', [(be['r'], 0), (be['r']+.16, 0), (be['r']+.16, .05), (be['r'], .05)], be['x'], be['y'], 0, 64) if 0 else None
# хауз: изразцовая чаша, каменный борт
a, b, c, d = po['x0'], po['y0'], po['x1'], po['y1']
box('G', 'tile', a, b, -1.35, c, d, -1.3)
for q in ((a-.02, b, a, d), (c, b, c+.02, d), (a, b-.02, c, b), (a, d, c, d+.02)): box('G', 'tile', q[0], q[1], -1.35, q[2], q[3], 0)
for q in ((a-.55, b-.55, c+.55, b+.0), (a-.55, d, c+.55, d+.55), (a-.55, b, a, d), (c, b, c+.55, d)): box('G', 'stone', q[0], q[1], .0, q[2], q[3], .09, .012)
box('water', 'water', a, b, -.12, c, d, -.10)
for x in (-6.6, -4.9): # шезлонги
    box('G', 'timber', x-.34, -7.95+.0, .22, x+.34, -6.7, .29, .01); box('G', 'linen', x-.3, -7.9, .29, x+.3, -6.75, .37, .03); o = box('G', 'linen', -.3, -.35, -.04, .3, .35, .04, .03); o.data.transform(Matrix.Translation((x, -8.18, .52)) @ Matrix.Rotation(math.radians(-48), 4, 'X'))
    for dx in (-.28, .28):
        for y in (-7.8, -6.8): box('G', 'timber', x+dx-.03, y-.03, 0, x+dx+.03, y+.03, .22)
# скамейка вокруг чинары: сиденье и спинка из реек, проход на юг
a0, a1 = math.radians(-62), math.radians(242)
for r0, r1 in ((.95, 1.05), (1.07, 1.17), (1.19, 1.29), (1.31, 1.41)): lathe('G', 'timber', [(r0, .43), (r1, .43), (r1, .47), (r0, .47)], be['x'], be['y'], .04, 48, a0, a1)
for z in (.58, .70, .82): lathe('G', 'timber', [(.86, z), (.90, z), (.90, z+.09), (.86, z+.09)], be['x'], be['y'], .04, 48, a0, a1)
for i in range(10):
    t = a0+(a1-a0)*(i+.02)/9.04; me = D.meshes.new('x')
    for r, w, z0, z1 in ((.92, .03, 0, .92), (1.34, .03, 0, .43)): box('G', 'bronze', be['x']+r*math.cos(t)-w, be['y']+r*math.sin(t)-w, .04, be['x']+r*math.cos(t)+w, be['y']+r*math.sin(t)+w, .04+z1)
lathe('G', 'soil', [(.001, 0), (.7, 0), (.7, .05), (.001, .09)], be['x'], be['y'], .02, 24)
# прямая скамья у дорожки
def bench(x, y, rot):
    st = len(G['G'])
    for i in range(4): box('G', 'timber', -.85, -.22+i*.115, .42, .85, -.12+i*.115, .46, .005)
    for i in range(3): box('G', 'timber', -.85, .25, .54+i*.13, .85, .285, .64+i*.13, .005)
    for dx in (-.7, .7): box('G', 'bronze', dx-.03, -.2, 0, dx+.03, -.14, .42); box('G', 'bronze', dx-.03, .2, 0, dx+.03, .25, .92); box('G', 'bronze', dx-.03, -.2, .38, dx+.03, .24, .42)
    for o in G['G'][st:]: o.data.transform(Matrix.Translation((x, y, .035)) @ Matrix.Rotation(rot, 4, 'Z'))
bench(3.35, -10.2, -math.pi/2); bench(3.35, -6.2, -math.pi/2)
# ишком (виноградник) и топчан
px0, px1, py0, py1 = pg['x0'], pg['x1'], pg['y0'], pg['y1']; box('G', 'pave', px0, py0, 0, px1, py1, .035)
ny = 5
for i in range(ny):
    y = py0+.15+(py1-py0-.3)*i/(ny-1)
    for x in (px0+.12, px1-.12): box('G', 'timber', x-.06, y-.06, .035, x+.06, y+.06, 2.7)
    box('G', 'timber', px0-.2, y-.05, 2.7, px1+.2, y+.05, 2.84)
for i in range(9): x = px0+.0+(px1-px0)*i/8; box('G', 'timber', x-.025, py0-.2, 2.84, x+.025, py1+.2, 2.89)
tx, ty = (px0+px1)/2, -6.2; box('G', 'timber', tx-1.2, ty-1.1, .42, tx+1.2, ty+1.1, .52, .01)
for dx in (-1.1, 1.1):
    for dy in (-1, 1): lathe('G', 'timber', [(.04, 0), (.06, .1), (.045, .3), (.06, .42), (.05, .9), (.065, .95), (.02, 1.0)], tx+dx, ty+dy, .035, 12)
for q in ((-1.1, .95, 1.1, 1.0), (-1.12, -.95, -1.07, .95), (1.07, -.95, 1.12, .95)): box('G', 'panjara', tx+q[0], ty+q[1], .55, tx+q[2], ty+q[3], .88) if 0 else box('G', 'timber', tx+q[0], ty+q[1], .80, tx+q[2], ty+q[3], .87)
for i, q in enumerate(((-1.05, .4, 1.05, .93), (-1.05, -.95, -.5, .4), (.5, -.95, 1.05, .4))): box('G', ('cushR', 'cushB', 'cushB')[i], tx+q[0], ty+q[1], .52, tx+q[2], ty+q[3], .62, .035)
for i in range(4): box('G', ('cushB', 'cushR')[i % 2], tx-.95+i*.5, ty+.72, .60, tx-.52+i*.5, ty+.93, .86, .05)
box('G', 'timber', tx-.38, ty-.45, .70, tx+.38, ty+.25, .74, .01); box('G', 'timber', tx-.3, ty-.4, .52, tx+.3, ty+.2, .70); lathe('G', 'tile', [(.04, 0), (.07, .02), (.085, .08), (.05, .13), (.03, .16)], tx, ty-.1, .74, 16)
# тандыр и грядки на заднем дворе
lathe('G', 'clay', [(.55, 0), (.6, .1), (.58, .5), (.42, .85), (.28, .98), (.24, .98), (.24, .9)], 6.2, 16.9, .0, 28); box('G', 'brick', 5.4, 16.2, 0, 7.0, 17.6, .12)
for x in (-6.5, -4.1, -1.7): box('G', 'timber', x-1, 16.2, 0, x+1, 17.2, .35, .01); box('G', 'soil', x-.93, 16.27, .34, x+.93, 17.13, .36)
# забор: кирпич с нишами, калитка и ворота с навесом
def fence(x0, y0, x1, y1):
    ax = x1-x0 > y1-y0; box('G', 'brick', x0, y0, 0, x1, y1, 2.35); e = .05; box('G', 'stone', x0-e, y0-e, 2.35, x1+e, y1+e, 2.43)
    L = (x1-x0) if ax else (y1-y0); n = max(1, round(L/3.6))
    for i in range(n+1):
        t = i/n; x, y = (x0+(x1-x0)*t, (y0+y1)/2) if ax else ((x0+x1)/2, y0+(y1-y0)*t); box('G', 'brick', x-.2, y-.2, 0, x+.2, y+.2, 2.48); box('G', 'stone', x-.25, y-.25, 2.48, x+.25, y+.25, 2.56)
fy0, fy1 = -18, -17.75
fence(-14, fy0, ga['x']-1.0, fy1); fence(ga['x']+1.0, fy0, gr['x0']-.2, fy1); fence(gr['x1']+.2, fy0, 14, fy1); fence(-14, -17.55, -13.75, 17.75); fence(13.75, -17.55, 14, 17.75); fence(-14, 17.75, 14, 18)
gx = ga['x']; [box('G', 'brick', gx+s-.22, -18.15, 0, gx+s+.22, -17.6, 2.9) for s in (-1.02, 1.02)]; box('G', 'timber', gx-1.7, -18.7, 2.9, gx+1.7, -17.1, 3.02, .01); box('G', 'bronze', gx-1.8, -18.8, 3.02, gx+1.8, -17.0, 3.1, .01); box('G', 'tile', gx-1.7, -18.7, 3.1, gx+1.7, -17.1, 3.12); box('G', 'tile', gx-.8, -17.98, 2.45, gx+.8, -17.9, 2.87); box('G', 'carved', gx-.8, -17.88, .06, gx-.74, -17.1, 2.45); box('G', 'carved', gx+.74, -17.88, .06, gx+.8, -17.1, 2.45)
x0, x1 = gr['x0'], gr['x1']
for i in range(24): y = .12+i*.095; box('G', 'timber', x0+.02, -17.93, y, x1-.02, -17.88, y+.08)
for x in (x0-.1, x1+.1): box('G', 'brick', x-.2, -18.1, 0, x+.2, -17.6, 2.75)
for x in (x0+.15, x1-.15):
    for y in (gr['y1']-.2, -14.0): box('G', 'timber', x-.08, y-.08, .03, x+.08, y+.08, 2.6)
box('G', 'timber', x0-.2, -17.5, 2.6, x1+.2, gr['y1']+.3, 2.72); box('G', 'bronze', x0-.3, -17.6, 2.72, x1+.3, gr['y1']+.4, 2.86, .01); [box('G', 'timber', x0-.2+i*.31, -17.5, 2.86, x0+.06+i*.31, gr['y1']+.3, 2.9) for i in range(20)]
for x, y in ((1.0-.15, -14.5), (1.0-.15, -9.6), (1.0-.15, -4.6), (-8.0, -9.4), (-3.4, -13.3)): box('G', 'bronze', x-.05, y-.05, 0, x+.05, y+.05, .62); box('G', 'lamp', x-.045, y-.045, .62, x+.045, y+.045, .72); box('G', 'bronze', x-.06, y-.06, .72, x+.06, y+.06, .75)

# ================= ВНУТРИ
def fl(g, m, x0, y0, x1, y1, z): box(g, m, x0, y0, z-.03, x1, y1, z)
st = sx; LIGHTS = []
for g, z in (('I1', F1), ('I2', F2)):
    for n, x0, y0, x1, y1 in P['floors'][0 if g == 'I1' else 1]['rooms']:
        m = 'stone' if n in ('Kitchen', 'Bathroom', 'Master bath') or (g == 'I1' and n in ('Hall', 'Corridor')) else 'parquet'
        up = g == 'I2' and n == 'Hall'; ceil = C1 if g == 'I1' else C2
        if up: fl(g, m, x0, y0, x1, st['y0'], z); box(g, 'plaster', x0, st['y0']-.04, C1, x1, st['y0'], z-.03)
        else: fl(g, m, x0, y0, x1, y1, z)
        box(g, 'plaster', x0, y0, ceil, x1, st['y0'] if g == 'I1' and n == 'Hall' else y1, ceil+.02)
        k = 2 if (x1-x0)*(y1-y0) > 20 else 1; LIGHTS.append((g, (x0+x1)/2, (y0+min(y1, 9.7 if n == 'Hall' else y1))/2, ceil, 34 if k == 2 else 16, min(x1-x0, y1-y0)*.45))
        nx, ny = max(1, round((x1-x0)/1.7)), max(1, round((y1-y0)/1.7))
        for i in range(nx):
            for j in range(ny):
                x, y = x0+(x1-x0)*(i+.5)/nx, y0+(y1-y0)*(j+.5)/ny
                if n == 'Hall' and y > 9.4 and g == 'I1' or n == 'Guest hall': continue
                lathe(g, 'white', [(.055, -.006), (.07, -.006), (.07, 0), (.055, 0)], x, y, ceil, 16); lathe(g, 'lamp', [(.055, -.003), (.055, 0)], x, y, ceil, 16)
LIGHTS.append(('I2', 1, 11.8, C2, 16, 1.4))
# лестница с балясинами
for q in ((-.6+.0, 13.58, 2.95, 13.6), (-.9, 9.7, -.88, 13.6), (2.88, 9.7, 2.9, 13.6)): box('I2', 'plaster', *q[:2], C1-.02, *q[2:], F2)
n = st['n']; rise = (F2-F1)/(2*n); tr = (st['y1']-st['y0'])/(n-1); xa, xb = st['x0']+st['w'], st['x1']-st['w']; zm = F1+n*rise
def baluster(x, y, z): box('I2', 'bronze', x-.012, y-.012, z, x+.012, y+.012, z+.92)
def slope(x, ya, za, yb, zb):
    d = V3((0, yb-ya, zb-za)); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); me = fin(bm); me.transform(Matrix.Translation((x, (ya+yb)/2, (za+zb)/2)) @ Matrix.Rotation(math.atan2(d.z, d.y), 4, 'X') @ Matrix.Diagonal((.055, d.length+.05, .05, 1))); add(me, 'timber', 'I2')['nocol'] = 1
for i in range(n): z1_ = F1+(i+1)*rise; y_ = st['y0']+i*tr; box('I1', 'timber', st['x0'], y_, F1, xa, y_+tr if i < n-1 else 13.6, z1_); baluster(xa-.05, y_+tr*.5, z1_)
box('I1', 'timber', xa, st['y1'], zm-.2, st['x1'], 13.6, zm)
for i in range(n-1): z = F1+(n+1+i)*rise; box('I1', 'timber', xb, st['y1']-(i+1)*tr, z-.25, st['x1'], st['y1']-i*tr, z); baluster(xb+.05, st['y1']-(i+.5)*tr, z)
slope(xa-.05, st['y0'], F1+rise+.92, st['y1'], zm+.92); slope(xb+.05, st['y1'], zm+rise+.92, st['y0'], F2+.92)
for i in range(18): x = st['x0']+.05+i*(xb-st['x0'])/17; baluster(x, st['y0']-.05, F2)
box('I2', 'timber', st['x0'], st['y0']-.08, F2+.92, xb+.08, st['y0']-.02, F2+.97)
LIB = {}
def put_model(id, x, y, z, rot, g, s=1, cap=3500):
    if id not in LIB:
        old = set(D.objects); bpy.ops.import_scene.gltf(filepath=f'{A}/m/{id}/{id}.gltf' if __import__('os').path.exists(f'{A}/m/{id}') else f'{A}/{id}/{id}.gltf'); ms = [o for o in set(D.objects)-old if o.type == 'MESH' and 'dirt' not in o.name]; tot = sum(len(o.data.polygons) for o in ms); LIB[id] = []
        bpy.context.view_layer.update()
        for o in ms:
            me = o.data; me.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix()
            if tot > cap: k = o.modifiers.new('d', 'DECIMATE'); k.ratio = cap/tot; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
            o.data.uv_layers[0].name = 'UVMap'; [setattr(m, 'name', m.name.split('.')[0]) for m in o.data.materials]
            for i, m in enumerate(o.data.materials): o.data.materials[i] = D.materials[m.name.split('.')[0]]
            LIB[id].append(o.data)
        for o in set(D.objects)-old: D.objects.remove(o)
    for me in LIB[id]:
        me = me.copy(); me.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(s, 4)); o = D.objects.new(id, me); sc.collection.objects.link(o); G[g].append(o)
def cushion(g, m, x, y, z, w, rot, lean=.35):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=12, y_segments=12, size=1); top = []
    me = D.meshes.new('q'); bm2 = bmesh.new(); N_ = 12; vs = {}
    for sd in (1, -1):
        for i in range(N_+1):
            for j in range(N_+1):
                u, v = i/N_*2-1, j/N_*2-1; e_ = max(abs(u), abs(v)); h = .30*(1-u**4)**.6*(1-v**4)**.6; k = 1-.07*(1-abs(u*v))*(e_**3)
                if e_ < 1 or sd == 1: vs[sd, i, j] = bm2.verts.new((u*w/2*k, sd*h*w/2, v*w/2*k+w/2))
                else: vs[sd, i, j] = vs[1, i, j]
        for i in range(N_):
            for j in range(N_): bm2.faces.new((vs[sd, i, j], vs[sd, i+1, j], vs[sd, i+1, j+1], vs[sd, i, j+1]))
    bm.free(); me = fin(bm2, smooth=True); me.shade_smooth(); me.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Rotation(-lean, 4, 'X')); add(me, m, g)
def bed(g, x0, y0, x1, y1, z, head, c='taupe'):
    box(g, 'timber', x0-.05, y0-.05, z+.08, x1+.05, y1+.05, z+.28, .02); box(g, 'linen', x0, y0, z+.27, x1, y1, z+.52, .08, seg=4)
    a0 = 1 if head == 'E' else 0; f = lambda a, b: sorted((x1+(x0-x1)*a if a0 else x0+(x1-x0)*a, x1+(x0-x1)*b if a0 else x0+(x1-x0)*b))
    u = f(.33, 1.02); box(g, 'white', u[0], y0-.05, z+.33, u[1], y1+.05, z+.565, .07, seg=4); u = f(.66, 1.03); box(g, c, u[0], y0-.07, z+.36, u[1], y1+.07, z+.585, .06, seg=4)
    h = (x1+.05, x1+.17) if a0 else (x0-.17, x0-.05); m_ = max(1, round((y1-y0)/.45)); 
    for i in range(m_): w_ = (y1-y0+.2)/m_; box(g, 'taupe', h[0], y0-.1+i*w_+.004, z+.2, h[1], y0-.1+(i+1)*w_-.004, z+1.2, .04, seg=3)
    k = 2 if y1-y0 > 1.3 else 1
    for i in range(k): yy = y0+(y1-y0)*(i+.5)/k; xx = f(.09, .09)[0]; cushion(g, 'linen', xx, yy, z+.50, .52, -math.pi/2 if a0 else math.pi/2, .75); cushion(g, c, f(.17, .17)[0], yy, z+.52, .40, -math.pi/2 if a0 else math.pi/2, .6)
def desk(g, x0, y0, x1, y1, z, h=.75):
    box(g, 'timber', x0, y0, z+h-.04, x1, y1, z+h, .006); [box(g, 'bronze', *q) for x in (x0+.06, x1-.1) for q in ((x, y0+.05, z, x+.04, y0+.09, z+h-.04), (x, y1-.09, z, x+.04, y1-.05, z+h-.04), (x, y0+.09, z, x+.04, y1-.09, z+.04))]
def fronts(g, m, x0, x1, y, z0, z1, w=.6, pull=True):                       # фасады кухни и шкафов с зазорами, смотрят на юг
    k = max(1, round((x1-x0)/w)); w = (x1-x0)/k
    for i in range(k): box(g, m, x0+i*w+.002, y-.02, z0, x0+(i+1)*w-.002, y, z1, .002); box(g, 'bronze', x0+(i+1)*w-.05, y-.045, (z0+z1)/2-.09, x0+(i+1)*w-.038, y-.02, (z0+z1)/2+.09) if pull else None
def wardrobe(g, x0, y0, x1, y1, z, h=2.5): box(g, 'timber', x0, y0+.02, z, x1, y1, z+h); fronts(g, 'timber', x0, x1, y0+.02, z+.08, z+h-.02, .55)
def pic(x, y, z, rot, g, s=1.5): put_model('fancy_picture_frame_02', x, y, z, rot, g, s, 2500)
H_ = math.pi/2; W = math.pi
# --- первый этаж
z = F1; g = 'I1'; p = 'P1'
box(g, 'rug', -7.0, 5.2, z, -3.5, 8.5, z+.012); put_model('Sofa_01', -5.3, 5.75, z, W, p, 1.32, 4100); put_model('throw_pillows_01', -5.75, 5.62, z+.57, W, p, .8, 2500)
put_model('ArmChair_01', -7.0, 7.7, z, H_-.25, p, 1, 3500); put_model('ArmChair_01', -3.55, 7.5, z, -H_+.2, p, 1, 3500); put_model('modern_coffee_table_01', -5.3, 7.35, z+.012, H_, p, 1.1, 2500); put_model('modern_wooden_cabinet', -5.3, 9.3, z, 0, p, 1, 6000)
put_model('mantel_clock_01', -6.2, 9.32, z+.68, 0, p, 1, 1800); put_model('ceramic_vase_01', -4.35, 9.32, z+.68, 0, p, .9); put_model('Chandelier_03', -5.0, 7.1, C1, 0, p, 1.15, 9000); put_model('potted_plant_02', -7.1, 4.95, z, 1, p, 1.5, 9000); put_model('potted_plant_01', -7.1, 9.1, z, 2, p, 1.2, 9000); pic(-1.105, 8.7, z+1.65, -H_, p)
box(g, 'black', -6.1, 9.53, z+1.02, -4.5, 9.585, z+1.94, .006)
bm = bmesh.new(); u_ = bm.loops.layers.uv.new('UVMap'); fc = bm.faces.new([bm.verts.new(v) for v in ((-6.08, 9.528, z+1.04), (-4.52, 9.528, z+1.04), (-4.52, 9.528, z+1.92), (-6.08, 9.528, z+1.92))]); [setattr(l[u_], 'uv', q) for l, q in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1)))]; me = D.meshes.new('s'); bm.to_mesh(me); bm.free(); add(me, 'screen', 'screen', False)
# пульт на журнальном столике, перед смотрит на телевизор
rx, ry, rz = -5.05, 7.3, z+.445; box('remote', 'black', rx-.024, ry-.095, rz, rx+.024, ry+.095, rz+.015, .005, seg=3)
def key(dx, dy, r_, m): lathe('remote', m, [(r_, 0), (r_, .002), (.0005, .0026)], rx+dx, ry+dy, rz+.0145, 16)
key(-.013, .078, .005, 'pwr'); key(0, .044, .0155, 'btn'); key(0, .044, .006, 'chrome'); [key((c_-1)*.0135, .012-r_*.0145, .0045, 'btn') for r_ in range(4) for c_ in range(3)]
# кухня
box(g, 'black', -7.55, 13.08, z, -2.0, 13.55, z+.1); box(g, 'green', -7.55, 13.04, z+.1, -2.0, 13.58, z+.88); fronts(g, 'green', -7.55, -2.0, 13.04, z+.12, z+.86); box(g, 'marble', -7.58, 12.98, z+.88, -2.0, 13.59, z+.92, .003); box(g, 'marble', -7.58, 13.575, z+.92, -1.95, 13.59, z+.899+.02) if 0 else None
box(g, 'black', -4.95, 13.08, z+.921, -4.2, 13.5, z+.928); box(g, 'chrome', -4.95, 13.0, z+.2, -4.25, 13.019, z+.8, .004); box(g, 'black', -4.9, 12.996, z+.3, -4.3, 13.0, z+.66)
box(g, 'chrome', -6.4, 13.1, z+.921, -5.7, 13.48, z+.925); lathe(g, 'chrome', [(.018, 0), (.016, .3), (.0, .3)], -6.05, 13.52, z+.92, 12); box(g, 'chrome', -6.062, 13.3, z+1.2, -6.038, 13.53, z+1.225)
box(g, 'chrome', -1.98, 12.92, z, -1.12, 13.58, z+2.05, .008); box(g, 'black', -1.553, 12.915, z+.05, -1.547, 12.925, z+2.0)
box(g, 'green', -4.6, 11.7, z+.08, -2.0, 12.4, z+.88); box(g, 'black', -4.55, 11.74, z, -2.05, 12.36, z+.08); box(g, 'marble', -4.68, 11.4, z+.88, -1.92, 12.46, z+.93, .004); [put_model('bar_chair_round_01', x, 11.25, z, W, p, .92, 5000) for x in (-4.0, -3.3, -2.6)]; [put_model('modern_ceiling_lamp_01', x, 11.95, C1-1.17*1.1, 0, p, 1.1, 1800) for x in (-4.1, -3.3, -2.5)]
put_model('wooden_bowl_01', -2.7, 12.0, z+.93, 0, p, 1.5, 2500); put_model('potted_plant_04', -7.2, 13.3, z+.92, 0, p, 1.2, 3500); put_model('brass_vase_04', -2.6, 13.35, z+.92, 0, p, .8)
desk(g, -6.95, 10.45, -5.85, 12.35, z); [put_model('dining_chair_02', x, y, z, r_, p, 1, 2600) for y in (10.8, 11.4, 12.0) for x, r_ in ((-7.18, H_), (-5.62, -H_))]; put_model('ceramic_vase_02', -6.4, 11.4, z+.75, 0, p, .8)
# холл
box(g, 'rugR', .35, 4.9, z, 1.65, 9.2, z+.012); box(g, 'timber', -.88, 7.95, z+.72, -.5, 9.25, z+.8, .008); [box(g, 'bronze', x, y, z, x+.03, y+.03, z+.72) for x in (-.86, -.55) for y in (8.0, 9.17)]; put_model('ceramic_vase_01', -.7, 9.0, z+.8, 0, p); put_model('ornate_mirror_01', -.885, 8.6, z+1.75, H_, p, 1.7, 4500); put_model('lantern_chandelier_01', 1, 6.6, C1, 0, p, 1.35, 5000); put_model('potted_plant_02', 2.5, 4.95, z, 3, p, 1.3, 9000)
# кабинет
box(g, 'rug', 4.5, 5.2, z, 7.9, 7.6, z+.012); desk(g, 5.4, 5.6, 7.3, 6.45, z); put_model('mid_century_lounge_chair', 6.3, 7.05, z, 0, p, .95, 5000); put_model('desk_lamp_arm_01', 5.7, 6.0, z+.83, .6, p, .8, 4000); put_model('book_encyclopedia_set_01', 6.5, 5.85, z+.75, 0, p, 1, 5000)
[put_model('wooden_bookshelf_worn', x, 8.1, z, 0, p, 1.05, 3500) for x in (5.3, 6.8)]; put_model('sofa_02', 3.6, 6.15, z, H_, p, .85, 2700); pic(3.105, 6.15, z+1.7, H_, p)
# мехмонхона: курпача вдоль стен, низкий стол, балки на потолке
box(g, 'rugR', 4.0, -2.0, z, 7.9, 3.0, z+.012); box(g, 'timber', 5.15, -1.2, z+.30, 6.85, 2.2, z+.36, .012); [box(g, 'timber', x-.05, y-.05, z, x+.05, y+.05, z+.30, .008) for x in (5.35, 6.65) for y in (-1.0, 2.0)]
for q, c in (((7.72, -2.5, 8.56, 3.6), 'cushR'), ((4.2, -2.56, 7.68, -1.75), 'cushB'), ((4.7, 2.95, 7.68, 3.85), 'cushB')):
    k = round(max(q[2]-q[0], q[3]-q[1])/1.15); ax = q[2]-q[0] > q[3]-q[1]
    for i in range(k): w_ = ((q[2]-q[0]) if ax else (q[3]-q[1]))/k; b_ = (q[0]+i*w_+.006, q[1], q[0]+(i+1)*w_-.006, q[3]) if ax else (q[0], q[1]+i*w_+.006, q[2], q[1]+(i+1)*w_-.006); box(g, c, b_[0], b_[1], z+.012, b_[2], b_[3], z+.17, .06, seg=4)
for i in range(6): cushion(g, ('cushB', 'rugR', 'linen')[i % 3], 8.25, -2.0+i*1.0, z+.16, .5, -H_, .3)
for i in range(3): cushion(g, ('rugR', 'linen', 'cushR')[i], 4.8+i*1.05, -2.27, z+.16, .5, W, .3); cushion(g, ('linen', 'cushR', 'rugR')[i], 5.2+i*.95, 3.55, z+.16, .5, 0, .3)
put_model('tea_set_01', 6, .5, z+.36, H_, p, 1.1, 8000); put_model('wooden_bowl_01', 6, 1.6, z+.36, 1, p, 1.4, 2500); put_model('Chandelier_03', 6, .5, C1-.1, 0, p, 1.25, 9000)
for i in range(11): y = -2.5+i*.62; box(g, 'timber', 3.4, y-.05, C1-.14, 8.6, y+.05, C1, .008)
box(g, 'carved', 3.4, -2.6, C1-.24, 8.6, -2.52, C1-.0); box(g, 'carved', 3.4, 3.82, C1-.24, 8.6, 3.9, C1); pic(8.0, 3.895, z+1.75, 0, p, 1.2) if 0 else None
def bath(g, z, x0, x1, p):
    box(g, 'tile', x0+.11, 13.585, z, x1-.11, 13.598, z+1.4); box(g, 'white', x0+.2, 12.65, z, x1-.2, 13.5, z+.56, .1, seg=4); box(g, 'black', x0+.3, 12.75, z+.555, x1-.3, 13.4, z+.562) if 0 else None
    box(g, 'timber', x0+.11, 10.6, z+.4, x0+.6, 12.0, z+.8, .006); box(g, 'marble', x0+.11, 10.6, z+.8, x0+.62, 12.0, z+.84, .003); lathe(g, 'white', [(.08, 0), (.19, .11), (.21, .14), (.17, .14), (.02, .05)], x0+.37, 11.3, z+.84, 28); lathe(g, 'chrome', [(.014, 0), (.014, .28), (0, .28)], x0+.18, 11.3, z+.84, 10); box(g, 'mirror', x0+.105, 10.75, z+1.15, x0+.115, 11.85, z+2.0); box(g, 'bronze', x0+.1, 10.73, z+1.13, x0+.106, 11.87, z+2.02)
    lathe(g, 'white', [(.12, 0), (.13, .2), (.2, .38), (.2, .42), (.0, .42)], x1-.42, 12.2, z, 24); box(g, 'white', x1-.3, 11.98, z+.36, x1-.11, 12.42, z+.82, .03)
bath('I1', F1, 3, 5.4, 'P1'); bath('I2', F2, 3, 5.4, 'P2')
bed(g, 6.5, 11.4, 8.4, 13.1, z, 'E', 'taupe'); wardrobe(g, 5.55, 13.0, 6.4, 13.58, z); box(g, 'rug', 5.7, 10.9, z, 8.2, 13.0, z+.012); put_model('ClassicNightstand_01', 8.2, 10.95, z, -H_, p, .8, 1600)
# --- второй этаж
z = F2; g = 'I2'; p = 'P2'
box(g, 'rug', -6.6, 5.0, z, -3.0, 8.9, z+.012); put_model('GothicBed_01', -6.15, 6.9, z, H_, p, 1.32, 11000); [put_model('ClassicNightstand_01', -7.25, y, z, H_, p, .9, 1600) for y in (5.35, 8.45)]; put_model('ArmChair_01', -2.2, 5.3, z, -H_-.6, p, 1, 3500); put_model('Ottoman_01', -3.1, 5.0, z, .3, p, .8, 2500); put_model('drawer_cabinet', -1.38, 6.7, z, -H_, p, 1, 5000); put_model('lantern_chandelier_01', -4.4, 6.9, C2, 0, p, 1.3, 5000); put_model('potted_plant_01', -7.1, 9.2, z, 1, p, 1.1, 9000); pic(-4.4, 9.595, z+1.7, 0, p)
wardrobe(g, -7.55, 13.0, -4.52, 13.58, z); box(g, 'timber', -7.58, 10.9, z, -7.05, 12.9, z+2.5); put_model('Ottoman_01', -5.6, 11.7, z, 0, p, .9, 2500); put_model('ornate_mirror_01', -4.52, 11.6, z+1.3, -H_, p, 2, 4500); box(g, 'rug', -6.5, 10.9, z, -4.8, 12.5, z+.012)
box(g, 'tile', -4.29, 13.585, z, -1.11, 13.598, z+1.4); box(g, 'white', -3.9, 12.4, z, -1.9, 13.3, z+.58, .14, seg=5); box(g, 'timber', -4.29, 10.5, z+.4, -3.78, 12.1, z+.8, .006); box(g, 'marble', -4.29, 10.5, z+.8, -3.76, 12.1, z+.84, .003); box(g, 'mirror', -4.295, 10.6, z+1.15, -4.285, 12.0, z+2.0); [lathe(g, 'white', [(.08, 0), (.19, .11), (.21, .14), (.17, .14), (.02, .05)], -4.02, y, z+.84, 28) for y in (10.9, 11.7)]; lathe(g, 'white', [(.12, 0), (.13, .2), (.2, .38), (.2, .42), (.0, .42)], -1.55, 10.8, z, 24); box(g, 'white', -1.32, 10.58, z+.36, -1.11, 11.02, z+.82, .03)
box(g, 'rug', -.6, 4.8, z, 2.0, 7.6, z+.012); put_model('sofa_02', -.45, 6.1, z, H_, p, 1.0, 2700); put_model('modern_coffee_table_01', .75, 6.1, z+.012, 0, p, .95, 2500); put_model('lantern_chandelier_01', 1, 6.6, C2, 0, p, 1.3, 5000); pic(-.895, 6.1, z+1.75, H_, p); put_model('potted_plant_02', 2.5, 4.95, z, 2, p, 1.3, 9000)
bed(g, 6.5, 6.5, 8.45, 7.9, z, 'E', 'cushB'); desk(g, 3.15, 5.0, 3.75, 6.5, z); put_model('dining_chair_02', 4.05, 5.75, z, -H_, p, 1, 2600); put_model('drawer_cabinet', 4.7, 8.15, z, 0, p, 1, 5000); box(g, 'rugR', 4.6, 5.3, z, 7.0, 7.4, z+.012); pic(3.105, 5.75, z+1.6, H_, p, 1.1)
bed(g, 6.5, 12.0, 8.45, 13.3, z, 'E', 'cushR'); desk(g, 5.52, 10.1, 6.1, 11.3, z); put_model('dining_chair_02', 6.4, 10.7, z, -H_, p, 1, 2600); wardrobe(g, 5.52, 13.0, 6.4, 13.58, z); box(g, 'rugR', 6.6, 10.4, z, 8.2, 11.8, z+.012)
# --- улица
put_model('outdoor_table_chair_set_01', -6.7, 2.7, .45, .2, 'P0', 1, 4500); put_model('outdoor_table_chair_set_01', -6.9, 3.35, F2, H_, 'P0', .9, 4500); put_model('potted_plant_04', 5.3, -.3, 4.4, 0, 'P0', 1.3, 3500); [put_model('street_lamp_01', x, -20.9 if 0 else -18.6, 0, 0, 'P0', 1, 4000) for x in (-1.4, )]

# ================= ЗЕЛЕНЬ
ATL = {'small': (0, 0), 'rose': (.5, 0), 'plane': (0, .5), 'fruit': (.5, .5)}; SUN = V3((-.62, -.66, .70)).normalized()
class Foliage:                                                      # карточки с листьями, нормали смотрят от центра кроны
    def __init__(s, g=-99): s.g = g; s.v, s.f, s.uv, s.n, s.c = [], [], [], [], []
    def card(s, p, size, cen, kind, ao, up=.35, flat=False):
        q = V3((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized() if not flat else V3((random.gauss(0, .3), random.gauss(0, .3), 1)).normalized()
        a = q.orthogonal().normalized(); a.rotate(Matrix.Rotation(random.random()*6.28, 3, q)); b = q.cross(a); h = size/2; i = len(s.v); q4 = [p-a*h-b*h, p+a*h-b*h, p+a*h+b*h, p-a*h+b*h]; up_ = V3((0, 0, max(0, s.g-min(c.z for c in q4)))); s.v += [c+up_ for c in q4]; s.f.append((i, i+1, i+2, i+3))
        u, w = ATL[kind] if kind in ATL else (0, 0); e = .5 if kind in ATL else 1; s.uv += [(u, w), (u+e, w), (u+e, w+e), (u, w+e)]
        for k in range(4): s.n.append(((s.v[i+k]-cen).normalized()+V3((0, 0, up))).normalized()); s.c.append(ao)
    def mesh(s, m):
        me = D.meshes.new('leaf'); me.from_pydata(s.v, [], s.f); u = me.uv_layers.new(name='UVMap'); [setattr(u.data[l.index], 'uv', s.uv[l.vertex_index]) for l in me.loops]
        c = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); [setattr(c.data[i], 'color', (a, a, a, 1)) for i, a in enumerate(s.c)]
        me.shade_smooth(); me.normals_split_custom_set_from_vertices(s.n); me.materials.append(M[m]); return me
def tube(bm, pts, k):                                               # ветка одним куском: сечения плавно поворачиваются, без щелей
    a = (pts[1][0]-pts[0][0]).orthogonal().normalized(); old = None
    for i, (c, r) in enumerate(pts):
        d = (pts[min(i+1, len(pts)-1)][0]-pts[max(i-1, 0)][0]).normalized(); a = (a-d*a.dot(d)).normalized(); b = d.cross(a); R = [bm.verts.new(c+(a*math.cos(t*math.tau/k)+b*math.sin(t*math.tau/k))*r) for t in range(k)]
        if old: [bm.faces.new((old[j], old[(j+1) % k], R[(j+1) % k], R[j])) for j in range(k)]
        old = R
def tree(kind, H, trunk, spread, seed, leaf, ncl, bark):
    random.seed(seed); bm = bmesh.new(); tips = []
    def grow(p, d, L, r, lv):
        n = 3 if lv else 6; w = .13 if lv else .05; pts = [(p, r*(1 if lv else 1.35))]
        for i in range(n):
            p = p+d*(L/n); r *= .86 if lv else .93; pts.append((p, r)); d = (d+V3((random.gauss(0, w), random.gauss(0, w), .05))).normalized()
            if lv >= 2: tips.append(p.copy())
        tube(bm, pts, (12, 7, 4, 3)[lv])
        if lv == 3: return
        k = (5, 4, 3)[lv]
        for i in range(k):
            a = i/k*math.tau+random.random()*1.2; o = d.orthogonal().normalized(); o.rotate(Matrix.Rotation(a, 3, d)); grow(p, (d*(.75-.12*lv)+o*spread*random.uniform(.7, 1.15)+V3((0, 0, .16))).normalized(), L*random.uniform(.58, .74), r*.66, lv+1)
    grow(V3((0, 0, 0)), V3((random.gauss(0, .04), random.gauss(0, .04), 1)).normalized(), trunk, H*.021, 0)
    zs = [t.z for t in tips]; cen = V3((sum(t.x for t in tips), sum(t.y for t in tips), sum(zs)))/len(tips); R = max((t-cen).length for t in tips); f = Foliage()
    for i in range(ncl):
        t = random.choice(tips)+V3((random.gauss(0, .3), random.gauss(0, .3), random.gauss(0, .22)))*leaf; d = (t-cen).length/R; f.card(t, leaf*random.uniform(.8, 1.25), cen-V3((0, 0, R*.3)), kind, min(1, .30+.65*d+.18*(t.z-cen.z)/R))
    s = H/(max(zs)+leaf*.4); b = fin(bm, smooth=True); b.materials.append(M[bark]); c = b.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); [setattr(x, 'color', (.75, .75, .75, 1)) for x in c.data]; boxuv(b, TILE[bark]); l = f.mesh('leaves')
    for m in (b, l): m.transform(Matrix.Scale(s, 4))
    print('TREE', kind, len(b.polygons), len(l.polygons)); return b, l
KIND = {'plane': [tree('plane', 8.6, 3.0, .75, s, .92, 2500, 'barkP') for s in (5, 23)], 'fruit': [tree('fruit', 4.4, 1.5, .95, s, .66, 1300, 'bark') for s in (8, 31)], 'street': [tree('plane', 6.4, 2.6, .55, 77, .8, 1700, 'barkP')], 'far': [tree('plane', 7, 2.4, .7, 41, 1.7, 330, 'barkP'), tree('fruit', 4.6, 1.5, .9, 42, 1.3, 230, 'bark')]}
random.seed(2)
for i, (k, x, y, s) in enumerate(P['trees']):
    b, l = KIND[k][i % len(KIND[k])]; r = random.random()*6.28
    for me in (b.copy(), l.copy()): o = D.objects.new('tree', me); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation((x, y, -.03)) @ Matrix.Rotation(r, 4, 'Z') @ Matrix.Scale(s, 4); G['V'].append(o)
F = Foliage(.04); FV = Foliage(.04); FH = Foliage()                      # FH: горшки на доме, их срезаем вместе с домом
def bush(x, y, z, rx, ry, rz, kind, n, size, F=F):
    cen = V3((x, y, z+rz*.45)); F.g = z+.04                            # ни один лист не ниже земли
    for i in range(n):
        d = V3((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()*random.uniform(.72, 1); p = V3((x+d.x*rx, y+d.y*ry, z+rz*.5+d.z*rz*.5)); F.card(p, size*random.uniform(.8, 1.2), cen-V3((0, 0, rz*.3)), kind, min(1, .42+.58*(p.z-z)/rz))
def hedge(x0, y0, x1, y1, h, n, kind='small', size=.34):
    cen = V3(((x0+x1)/2, (y0+y1)/2, h*.3)); 
    for i in range(n):
        p = V3((random.uniform(x0, x1), random.uniform(y0, y1), random.uniform(.08, h)))
        if random.random() < .8: k = random.randrange(5); p[(0, 0, 1, 1, 2)[k]] = (x0, x1, y0, y1, h)[k]
        c = V3((min(max(p.x, x0+.25), x1-.25) if x1-x0 > .6 else (x0+x1)/2, min(max(p.y, y0+.25), y1-.25) if y1-y0 > .6 else (y0+y1)/2, h*.45)); F.card(p, size, c, kind, .42+.58*p.z/h)
for i in range(15):                                                 # туи вдоль северного забора
    x = -13+i*1.86
    if 5 < x < 7.6: continue
    F.g = .04
    for j in range(300): t = random.random()**.8; r = .46*(1-t)**.6*(.9+.2*random.random()); a = random.random()*6.28; F.card(V3((x+r*math.cos(a), 17.3+r*.8*math.sin(a), .15+t*3.6)), .44, V3((x, 17.3, .15+t*3.6-.5)), 'small', .45+.5*t)
F.g = .04
HEDGE = ((-13.1, -17.25, .3, -16.85, .75, 620), (12.8, -9.8, 13.2, 13, .8, 850), (-13.2, -3.2, -12.8, 13.6, .8, 640)); [hedge(*h) for h in HEDGE]
for y in range(8): bush(.5, -16.2+y*1.55, 0, .3, .5, .62, 'rose', 34, .42)
for y in range(3): bush(3.3, -16.4+y*1.3, 0, .3, .45, .62, 'rose', 30, .42)
for x in range(6): bush(3.6+x*1.0, -5.02, 0, .42, .3, .6, 'rose', 32, .42)
for x in range(8): bush(-7.6+x*.98, -1.38, 0, .36, .22, .42, 'small', 20, .3)
for x, y, r in ((-12.6, -15.4, .8), (-10.6, -15.8, .6), (-2.4, -15.4, .7), (12.7, -8.2, .7), (12.4, 4.2, .75), (12.6, 9.2, .65), (-12.6, 4.4, .8), (-12.3, 10.4, .7), (6.2, -10.0, .6)): bush(x, y, 0, r, r, r*1.25, 'small', 90, .42)
for x in (-6.5, -4.1, -1.7): [bush(x-.7+k*.36, 16.7, .35, .2, .35, .4, 'fruit', 10, .32) for k in range(5)]
for x, y in ((8.2, -2.2), (3.8, 3.3), (8.3, 3.2)): lathe('E', 'clay', [(.2, 0), (.28, .4), (.3, .45), (.26, .45), (.24, .38)], x, y, 4.09, 20); bush(x, y, 4.45, .4, .4, .7, 'fruit', 36, .42, FH)
for x in (-6.3, -3.65, -.95): lathe('E', 'clay', [(.2, 0), (.3, .45), (.33, .52), (.28, .52), (.26, .42)], x, 1.35, .45, 24); bush(x, 1.35, .9, .36, .36, .62, 'rose', 34, .4, FH)
for i in range(620): x, y = random.uniform(px0-.25, px1+.25), random.uniform(py0-.25, py1+.25); FV.card(V3((x, y, random.uniform(2.82, 3.08))), .7, V3((x, y, 1.6)), 'vine', random.uniform(.6, 1), flat=random.random() < .75)
for i in range(ny):
    y = py0+.15+(py1-py0-.3)*i/(ny-1); [FV.card(V3((px0+.12+random.gauss(0, .1), y+random.gauss(0, .1), random.uniform(.3, 2.8))), .5, V3((px0+.6, y, 1.5)), 'vine', .7) for _ in range(16)]
for i in range(4): FV.card(V3((0, 0, -50)), .01, V3((0, 0, -51)), 'vine', 1)
F.g = .04; [hedge(*h) for h in HEDGE]                               # второй слой, чтобы изгородь была сплошной
for f, m, n in ((F, 'leaves', 'green'), (FV, 'vine', 'vines'), (FH, 'leaves', 'pots')): o = D.objects.new(n, f.mesh(m)); sc.collection.objects.link(o); G['V'].append(o)

# ================= КВАРТАЛ: улица, соседи, сквер напротив
random.seed(9)
EXT = [(-130, X0), (X1, 130)]
for a_, b_ in EXT:
    box('N', 'stone', a_, -20, -.5, b_, -18, .0); box('N', 'grass', a_, -21.9, -.5, b_, -20.0, -.03); box('N', 'asphalt', a_, -25, -.5, b_, -22.05, -.12); box('N', 'plinth', a_, -22.05, -.5, b_, -21.9, .02)
box('N', 'asphalt', -130, -30, -.5, 130, -25, -.12); box('N', 'plinth', -130, -30.15, -.5, 130, -30, .02); box('N', 'stone', -130, -32.2, -.5, 130, -30.15, .0)
box('N', 'grass', -130, -130, -.5, 130, -32.2, -.02); box('N', 'stone', -3, -80, -.4, 0, -32.2, .0)
for q in ((-130, -18, -14, 130), (14, -18, 130, 130), (-14, 18, 14, 130)): box('N', 'grass', q[0], q[1], -.5, q[2], q[3], -.03)
def nh(x0, y0, w_, d_, h, kind, wall, two=0):
    x1, y1 = x0+w_, y0+d_; box('N', 'plinth', x0-.05, y0-.05, 0, x1+.05, y1+.05, .4); box('N', wall, x0, y0, .4, x1, y1, h)
    for lv in range(1+two):
        zz = 1.3+lv*3.1
        for i in range(max(1, int(w_/3))): u = x0+(i+.5)*w_/max(1, int(w_/3)); [(box('N', 'nwin', u-.6, *q, u+.6, *t_), box('N', 'white', u-.7, q[0]-.02, zz-.1, u+.7, t_[0]+.02, zz)) for q, t_ in (((y0-.03, zz), (y0, zz+1.4)), ((y1, zz), (y1+.03, zz+1.4)))]
        for i in range(max(1, int(d_/3))): u = y0+(i+.5)*d_/max(1, int(d_/3)); [box('N', 'nwin', q[0], u-.6, zz, q[1], u+.6, zz+1.4) for q in ((x0-.03, x0), (x1, x1+.03))]
    e_ = .7; a_, b_, c_, d2 = x0-e_, y0-e_, x1+e_, y1+e_; rh = min(w_, d_)*.26; bm = bmesh.new(); k = min(w_, d_)/2+e_
    base = [bm.verts.new(v) for v in ((a_, b_, h), (c_, b_, h), (c_, d2, h), (a_, d2, h))]; r_ = [bm.verts.new(v) for v in (((a_+k, (b_+d2)/2, h+rh), (c_-k-.01, (b_+d2)/2, h+rh)) if w_ >= d_ else (((a_+c_)/2, b_+k, h+rh), ((a_+c_)/2, d2-k-.01, h+rh)))]
    if w_ >= d_: fs_ = ((0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4))
    else: fs_ = ((0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5))
    al = base+r_; [bm.faces.new([al[i] for i in f_]) for f_ in fs_]; bm.faces.new(base[::-1]); add(fin(bm), kind, 'N')
def yard(x0, y0, x1, y1, seed):
    random.seed(seed); t = .2
    for q in ((x0, y0, x1, y0+t), (x0, y1-t, x1, y1), (x0, y0+t, x0+t, y1-t), (x1-t, y0+t, x1, y1-t)): box('N', ('brick', 'stucco', 'stucco2')[seed % 3], q[0], q[1], -.03, q[2], q[3], 2.2)
    box('N', 'carved' if seed % 2 else 'timber', (x0+x1)/2-1.5, y0-.04, 0, (x0+x1)/2+1.5, y0, 2.25)
    w_, d_ = random.uniform(9, 12.5), random.uniform(8, 11); two = seed % 4 == 1; ox, oy = random.uniform(1, max(1.1, x1-x0-w_-1)), random.uniform(7, max(7.5, y1-y0-d_-2)); nh(x0+ox, y0+oy, w_, d_, 6.6 if two else 3.7, ('rooft', 'roofm')[(seed//2) % 2], ('stucco', 'brick', 'stucco2')[(seed+1) % 3], two)
    box('N', 'pave', x0+t, y0+t, -.03, x1-t, y0+oy-1, .01)
    for i in range(3): FAR.append((random.uniform(x0+2, x1-2), random.uniform(y0+1.5, y0+oy-1.5) if i else y1-2.5, random.uniform(.8, 1.15), i % 2))
FAR = []; sd = 1
for i in range(4):
    for sgn in (-1, 1):
        a_ = 14.4+i*21; x0_, x1_ = (a_, a_+20.4) if sgn > 0 else (-a_-20.4, -a_); yard(x0_, -18, x1_, 17.6, sd); sd += 1; yard(x0_, 22.5, x1_, 52, sd); sd += 1
yard(-14, 22.5, 14, 52, sd)
for i in range(5): yard(-52+i*21, 57, -31.6+i*21, 86, sd+1+i)
box('N', 'asphalt', -130, 18.3, -.3, 130, 22.2, .0); random.seed(5)
for i in range(16): FAR.append((-120+i*16+random.uniform(-3, 3), -21, random.uniform(.8, 1), 0)) if abs(-120+i*16) > 22 else None
for i in range(34): x, y = random.uniform(-75, 75), random.uniform(-85, -36); (FAR.append((x, y, random.uniform(.9, 1.3), random.random() < .3)) if not (-20 < x < 32 and y > -62) and not -5 < x < 2 else None)
for x, y, s_, k in FAR:
    b, l = KIND['far'][int(k)]; r_ = random.random()*6.28
    for me in (b, l): o = D.objects.new('far', me); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation((x, y, -.03)) @ Matrix.Rotation(r_, 4, 'Z') @ Matrix.Scale(s_, 4); G['V'].append(o)
print('FAR OK', len(FAR), len(G['N']))
for g_, x, y, z_, pw, sz in LIGHTS: l = D.lights.new('room', 'AREA'); l.energy = pw; l.color = (1, .80, .58); l.size = sz; o = D.objects.new('room', l); o.location = (x, y, z_-.03); sc.collection.objects.link(o)

# ================= СВЕТ
w = D.worlds.new('w'); sc.world = w; w.use_nodes = True; n = w.node_tree; bg = next(x for x in n.nodes if x.type == 'BACKGROUND'); e = n.nodes.new('ShaderNodeTexEnvironment'); e.image = D.images.load(A+'/hgen/sky.exr'); n.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.6
l = D.lights.new('sun', 'SUN'); l.energy = 4.6; l.color = (1, .82, .60); l.angle = math.radians(1.2); so = D.objects.new('sunlight', l); sc.collection.objects.link(so)
so.rotation_euler = SUN.to_track_quat('Z', 'Y').to_euler()

# ================= СКЛЕЙКА И РАЗВЁРТКА ДЛЯ КАРТ СВЕТА
def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.object; o.name = o.data.name = name; return o
def islands(o):                                                     # каждый кусок разворачиваем в реальном масштабе
    o.data.uv_layers.new(name='LM'); o.data.uv_layers.active = o.data.uv_layers['LM']; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
def pack(objs, margin):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', margin_method='FRACTION', margin=margin, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
LAWN['lawn'] = 1; at = LAWN.data.attributes.new('lawn', 'INT', 'FACE'); [setattr(x, 'value', 1) for x in at.data]
# машина: на сайте грузится отдельным файлом с лаком, здесь нужна для тени под ней
old = set(D.objects); bpy.ops.import_scene.gltf(filepath=A+'/car/car.glb'); bpy.context.view_layer.update(); ms = [o for o in set(D.objects)-old if o.type == 'MESH']; q = [o.matrix_world @ V3(c) for o in ms for c in (v.co for v in o.data.vertices)]; lo, hi = [V3(f(v[i] for v in q) for i in range(3)) for f in (min, max)]; print('CAR OK', [round(v, 2) for v in (*lo, *hi)])
k_ = Matrix.Translation((9.6, -13.7, .036)) @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Translation((-(lo.x+hi.x)/2, -(lo.y+hi.y)/2, -lo.z)); CAR = []
for i, o in enumerate(sorted(ms, key=lambda o: o.name)): me = o.data; me.transform(k_ @ o.matrix_world); o.parent = None; o.matrix_world = Matrix(); o.name = f'car{i}'; CAR.append(o)
for o in set(D.objects)-old-set(ms): D.objects.remove(o)
w_, l_ = (hi.x-lo.x)/2-.06, (hi.y-lo.y)/2-.05
cols = [[9.6-w_, -13.7-l_, .03, 9.6+w_, -13.7+l_, 1.2], [-7.6, -6, -1, -.2, -2.2, .9]]+[[x-.22, y-.22, 0, x+.22, y+.22, 2] for _, x, y, _ in P['trees']]
for k in ('G', 'E', 'I1', 'I2', 'P0', 'P1', 'P2', 'glass'):
    for o in G[k]:
        if not o or o is LAWN or o.get('nocol'): continue
        n_ = len(o.data.vertices); co_ = [0.]*(n_*3); o.data.vertices.foreach_get('co', co_); q = [min(co_[0::3]), min(co_[1::3]), min(co_[2::3]), max(co_[0::3]), max(co_[1::3]), max(co_[2::3])]
        if q[5] < .01 or q[2] > 6.5: continue
        cols.append(q)
# листья внутри дома, стен, забора и плитки убираем
rooms = [[-8.02, 3.98, 0, 9.02, 14.02, 7.6], [2.98, -3.02, 0, 9.02, 4.02, 4.2]]; walls = [c for c in cols[2+len(P['trees']):] if c[5] > .3 and min(c[3]-c[0], c[4]-c[1]) < .6]+rooms
def bad(q): x, y, z = q; return z < .03 or any(b[0] < x < b[3] and b[1] < y < b[4] and b[2] < z < b[5] for b in walls)
for o in G['V']:
    if o.data.materials[0].name != 'leaves' or o.name.startswith(('far', 'pots')): continue
    def pts(p): v = [o.matrix_world @ o.data.vertices[i].co for i in p.vertices]; c = sum(v, V3())/4; return v+[c]+[(v[i]+v[(i+1) % 4])/2 for i in range(4)]+[(c+q)/2 for q in v]
    kill = {p.index for p in o.data.polygons if any(bad(q) for q in pts(p))}; n_ = len(o.data.polygons)
    if kill:
        keep = [p for p in o.data.polygons if p.index not in kill]; me = o.data; fo = Foliage(); u_ = me.uv_layers[0].data; nn = [tuple(q.vector) for q in me.corner_normals]
        for p in keep: i = len(fo.v); fo.v += [me.vertices[k].co.copy() for k in p.vertices]; fo.f.append((i, i+1, i+2, i+3)); fo.uv += [tuple(u_[l].uv) for l in p.loop_indices]; fo.n += [nn[l] for l in p.loop_indices]; fo.c += [me.color_attributes['Color'].data[k].color[0] for k in p.vertices]
        o.data = fo.mesh('leaves')
    left = sum(any(bad(q) for q in pts(p)) for p in o.data.polygons); assert not left, 'листья в стене'; print('LEAF OK', o.name, n_, '-', len(kill))
json.dump([[round(v*100) for v in q] for q in cols], open(OUT+'/solid.json', 'w'), separators=(',', ':')); print('SOLID OK', len(cols))
O = {k: join([o for o in v if o], k) for k, v in G.items() if v and k != 'V'}
# грани, прижатые к другим деталям, никто не увидит: убираем, чтобы карта света досталась видимым
from mathutils.bvhtree import BVHTree
tv, tf = [], []
for k in ('G', 'E'): b_ = len(tv); tv += [v.co.copy() for v in O[k].data.vertices]; tf += [[i+b_ for i in p.vertices] for p in O[k].data.polygons]
bvh = BVHTree.FromPolygons(tv, tf)
def hidden(f):
    q = [v.co for v in f.verts]; c = f.calc_center_median(); n_ = f.normal; return all((bvh.ray_cast(c.lerp(p_, t)+n_*.0015, n_, .1)[0] is not None) for p_ in q+[q[i].lerp(q[i-1], .5) for i in range(len(q))] for t in (0, .35, .7, .97))
for k in ('G', 'E'):
    bm = bmesh.new(); bm.from_mesh(O[k].data); bm.faces.ensure_lookup_table(); lay = bm.faces.layers.int.get('lawn'); bad = [f for f in bm.faces if f.calc_area() > .3 and not (lay and f[lay]) and (f.normal.z < -.9 and f.calc_center_median().z < .05 or hidden(f))]; print('HIDDEN OK', k, len(bad), round(sum(f.calc_area() for f in bad)), 'из', round(sum(f.calc_area() for f in bm.faces)))
    bmesh.ops.delete(bm, geom=bad, context='FACES'); bm.to_mesh(O[k].data); bm.free()
for k in ('G', 'E', 'I1', 'I2', 'N'): islands(O[k]); print('ATLAS', k, len(O[k].data.polygons), len(O[k].data.materials))
pack([O['G']], .0008); pack([O['E']], .0008); pack([O['I1']], .0008); pack([O['I2']], .0008); pack([O['N']], .001)
# трава: пучки берут свет из точки газона под ними
me = O['G'].data; lm = me.uv_layers['LM']; quads = []
for p in me.polygons:
    if me.attributes['lawn'].data[p.index].value:
        c = [(me.vertices[me.loops[i].vertex_index].co, lm.data[i].uv.copy()) for i in p.loop_indices]; o0 = c[0]; c1 = next(q for q in c if abs(q[0].y-o0[0].y) < 1e-3 and abs(q[0].x-o0[0].x) > .01); c2 = next(q for q in c if abs(q[0].x-o0[0].x) < 1e-3 and abs(q[0].y-o0[0].y) > .01)
        quads.append((min(q[0].x for q in c), min(q[0].y for q in c), max(q[0].x for q in c), max(q[0].y for q in c), o0, c1, c2))
paved = [(gx-.95, -18, gx+.95, .3), (gr['x0']-.1, -18, gr['x1']+.1, gr['y1']+.1), (-9.1, -.9, gx, 1), (-9.4, .8, -8, 15.7), (-8.1, 14, 10.5, 15.7), (9, -3.7, 10.5, 14.1), (gx, -4.5, 10.5, -3), (px0-.1, py0-.1, px1+.1, py1+.1), (px1-.1, -12, -8, -10.4), (-3.2, -12, gx, -10.4), (-9.1, -10.6, -8.1, -.7), (a-.0, 0, 0, 0), (po['x0']-.65, po['y0']-.65, po['x1']+.65, po['y1']+.65), (5.3, 16.1, 7.1, 17.7), (-7.6, 16.1, -.6, 17.3), (-14, -18, -13.7, 18), (13.7, -18, 14, 18), (-14, 17.7, 14, 18), (-14, -18, 14, -17.7)]
vs, fs, uv, lu = [], [], [], []; tot = sum((q[2]-q[0])*(q[3]-q[1]) for q in quads)
for q in quads:
    for _ in range(int(26000*(q[2]-q[0])*(q[3]-q[1])/tot)):
        x, y = random.uniform(q[0], q[2]), random.uniform(q[1], q[3])
        if any(r[0] < x < r[2] and r[1] < y < r[3] for r in paved) or math.hypot(x-be['x'], y-be['y']) < be['r']+.05: continue
        s_, t_ = (x-q[4][0].x)/(q[5][0].x-q[4][0].x), (y-q[4][0].y)/(q[6][0].y-q[4][0].y); L = q[4][1]+(q[5][1]-q[4][1])*s_+(q[6][1]-q[4][1])*t_
        t = random.random()*3.14; dx, dy = math.cos(t)*.17, math.sin(t)*.17; h = random.uniform(.06, .15); i = len(vs); vs += [(x-dx, y-dy, -.01), (x+dx, y+dy, -.01), (x+dx, y+dy, h), (x-dx, y-dy, h)]; fs.append((i, i+1, i+2, i+3)); uv += [(0, 0), (1, 0), (1, 1), (0, 1)]; lu += [L]*4
me = D.meshes.new('tufts'); me.from_pydata(vs, [], fs); u = me.uv_layers.new(name='UVMap'); v = me.uv_layers.new(name='LM')
for l_ in me.loops: u.data[l_.index].uv = uv[l_.vertex_index]; v.data[l_.index].uv = lu[l_.vertex_index]
me.shade_smooth(); me.normals_split_custom_set_from_vertices([(0, 0, 1)]*len(vs)); me.materials.append(M['blades']); T_ = D.objects.new('tufts', me); sc.collection.objects.link(T_); print('TUFTS', len(fs))
T_.visible_shadow = False

# ================= ПРОВЕРКА ГЛАЗАМИ
c = D.cameras.new('c'); c.lens = 30; co = D.objects.new('cam', c); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .3
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
sc.cycles.device = 'GPU'; sc.cycles.transparent_max_bounces = 24; sc.render.resolution_x, sc.render.resolution_y = 1000, 600; sc.render.image_settings.file_format = 'JPEG'
bpy.ops.wm.save_as_mainfile(filepath=OUT+'/house.blend')
print('BUILD OK')
