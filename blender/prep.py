# Рисует узоры и листву, подкрашивает фото-текстуры, готовит небо.
import bpy, sys, os, math, numpy as np
A = sys.argv[-1]; O = A + '/hgen'; os.makedirs(O, exist_ok=True); rng = np.random.default_rng(3)
def load(f):
    im = bpy.data.images.load(f); w, h = im.size; p = np.empty(w*h*4, np.float32); im.pixels.foreach_get(p); return p.reshape(h, w, 4)[:, :, :3]
def save(a, name, alpha=None, exr=False):
    h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=alpha is not None, float_buffer=exr)
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(np.dstack([a, np.ones((h, w)) if alpha is None else alpha]).astype(np.float32).ravel())
    if exr:
        s = bpy.context.scene.render.image_settings; s.file_format = 'OPEN_EXR'; s.color_mode = 'RGB'; s.color_depth = '16'; s.exr_codec = 'DWAA'; im.save_render(f'{O}/{name}.exr'); return
    im.filepath_raw = f'{O}/{name}.' + ('png' if alpha is not None else 'jpg'); im.file_format = 'PNG' if alpha is not None else 'JPEG'; im.save(quality=92)
G = lambda x: np.clip(x, 0, 1)**(1/2.2)
def tint(src, out, mul, sat=1, k=1, con=1):
    a = load(f'{A}/tex/{src}_diff.jpg')[::k, ::k]**2.2; m = a.mean((0, 1)); a = m*(np.maximum(a, 1e-4)/m)**con; l = a.mean(2, keepdims=True); a = (l+(a-l)*sat); a = a/a.mean((0, 1))*np.array(mul); save(G(a), out)
tint('yellow_brick', 'brick', (.50, .37, .25), .7); tint('herringbone_brick_02', 'pave', (.46, .37, .28), .8, 1, .8); tint('rectangular_paving', 'stone', (.56, .50, .42), .6)
tint('leafy_grass', 'grass', (.095, .15, .04), .95, 1, 1); tint('stone_tile_wall', 'plinth', (.30, .27, .24), .6); tint('clean_asphalt', 'asphalt', (.11, .11, .115), 1); tint('smoke_speckled_veneer', 'timber', (.23, .115, .055), .9)
tint('herringbone_parquet', 'parquet', (.36, .22, .12), .9)
tint('rough_linen', 'clothR', (.27, .028, .03), .3, 1, 1.6); tint('rough_linen', 'clothB', (.03, .075, .19), .3, 1, 1.6)
# гирих: восьмиконечные звёзды и кресты
N = 512; y, x = np.mgrid[0:N, 0:N]/N-.5
def seg(ax, ay, bx, by):
    d = 9
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            px, py = x-ax-ox, y-ay-oy; vx, vy = bx-ax, by-ay; t = np.clip((px*vx+py*vy)/(vx*vx+vy*vy), 0, 1); d = np.minimum(d, np.hypot(px-t*vx, py-t*vy))
    return d
R = .5; P = [(R*math.cos(i*math.pi/4), R*math.sin(i*math.pi/4)) for i in range(8)]; d = np.full((N, N), 9.)
for i in range(8): d = np.minimum(d, seg(*P[i], *P[(i+2) % 8]))
s = R/math.sqrt(2); star = ((np.abs(x) < s) & (np.abs(y) < s)) | (np.abs(x)+np.abs(y) < R); core = np.hypot(x, y) < .16
wood = np.array([.20, .10, .045]); shade = np.clip(1.15-d/.034*.5, .5, 1.2)[..., None]
save(G(np.where((d < .036)[..., None], wood*shade, wood*.8)), 'panjara', (d < .034).astype(float))
save(G(wood*np.where(d[..., None] < .03, 1.25, .62)), 'carved')
c = np.where(star[..., None], np.array([.02, .30, .36]), np.array([.015, .07, .27])); c = np.where(core[..., None], np.array([.70, .55, .22]), c); c = np.where((d < .014)[..., None], np.array([.75, .74, .68]), c)
save(G(c*(1+.12*(rng.random((N//32, N//32)).repeat(32, 0).repeat(32, 1)-.5)[..., None])), 'tile')
g = np.where(star[..., None], np.array([.33, .03, .025]), np.array([.10, .018, .03])); g = np.where(core[..., None], np.array([.035, .06, .16]), g); g = np.where((np.hypot(x, y) < .07)[..., None], np.array([.62, .45, .25]), g); g = np.where((d < .018)[..., None], np.array([.58, .43, .27]), g)
g = g*.8+g.mean(2, keepdims=True)*.2; weave = .75+.25*np.sin(np.arange(N)*math.pi/2)[:, None, None]*np.cos(np.arange(N)*math.pi/2+.7)[None, :, None]; save(G(g*weave*(.7+.6*rng.random((N, N, 1)))), 'gilam')
h = load(A+'/m/day.hdr'); print('SUN u', np.unravel_index(h.sum(2).argmax(), h.shape[:2]), h.max()); h = np.minimum(h, 6); H = h.shape[0]; h[:H//2] = np.array([.30, .27, .22])*.8; save(h[::4, ::4], 'sky', exr=True); save(np.sqrt(h[H//2:]/6), 'skyview')
print('PREP OK')
