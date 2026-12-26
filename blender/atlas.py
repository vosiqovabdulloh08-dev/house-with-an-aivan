# Складывает карточки в общие картинки: листья 2x2, виноград, трава. Под прозрачным кладём средний цвет, чтобы не было каймы.
import sys, random; from PIL import Image, ImageEnhance, ImageFilter
H = sys.argv[1]+'/hgen'; random.seed(3); op = lambda n, s=1024: Image.open(f'{H}/c_{n}.png').convert('RGBA').resize(s if isinstance(s, tuple) else (s, s), Image.LANCZOS)
def lit(im, k, sat=1): a = im.getchannel('A'); q = ImageEnhance.Color(ImageEnhance.Brightness(im.convert('RGB')).enhance(k)).enhance(sat).convert('RGBA'); q.putalpha(a); return q
def bleed(im):
    a = im.getchannel('A').point(lambda v: 255 if v > 110 else int(v*.9)); b = im.convert('RGB').resize((1, 1)); s = im.split()[3].resize((1, 1), Image.BOX).getpixel((0, 0))/255
    p = Image.new('RGBA', im.size); p.alpha_composite(im); m = im.copy()
    for r in (2, 6, 20, 80):                                      # растягиваем цвет листьев за край
        z = im.filter(ImageFilter.GaussianBlur(r)); u = z.split(); z = Image.merge('RGBA', (*z.convert('RGB').split(), u[3].point(lambda v: 255 if v > 2 else 0))); z.alpha_composite(m); m = z
    o = m.convert('RGB').convert('RGBA'); o.putalpha(a); return o
plane = lit(op('plane'), 1.75, .9); fruit = lit(op('fruit'), 1.5, .95); small = lit(op('small'), 1.3, 1)
rose = Image.new('RGBA', (1024, 1024)); rose.alpha_composite(lit(op('small', 860), .8), (82, 100)); f = lit(op('rose', 640), 1.25, 1.15)
for i in range(9): q = f.resize([random.randint(440, 640)]*2).rotate(random.uniform(-35, 35)); rose.alpha_composite(q, (random.randint(0, 1024-q.width), random.randint(0, 1024-q.height)))
at = Image.new('RGBA', (2048, 2048))
for im, xy in ((plane, (0, 0)), (fruit, (1024, 0)), (small, (0, 1024)), (rose, (1024, 1024))): at.paste(bleed(im), xy)
at.save(H+'/leaves.png'); bleed(lit(op('plane').transpose(Image.FLIP_LEFT_RIGHT), 1.75, 1.0)).save(H+'/vine.png'); g = Image.new('RGBA', (1024, 512)); b = lit(op('blades', (1024, 512)), 1.5, 1.05); [g.alpha_composite(k, (max(0, d), 0), (max(0, -d), 0)) for k, d in ((b, -330), (b.transpose(Image.FLIP_LEFT_RIGHT), 330), (b, 0))]; bleed(g).save(H+'/blades.png'); print('ATLAS2 OK')
