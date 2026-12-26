# Сжимает для сайта: картинки в WebP, геометрия в Meshopt. Машина (public/car.glb) сжата заранее.
set -e; O="$W/o"; P=public; mkdir -p $P; G="npx gltf-transform"
[ -n "$ONLYMAPS" ] || { $G resize "$O/house.glb" "$O/1.glb" --width 1024 --height 1024 >/dev/null; $G webp "$O/1.glb" "$O/2.glb" --quality 82 >/dev/null; $G meshopt "$O/2.glb" $P/house.glb --level medium | tail -1; }
# внутри дома карты света без потерь: сжатие оставляет на гладких стенах пятна
python - "$O" $P "$W/a/hgen/skyview.jpg" <<'PY'
import sys, os; from PIL import Image
for n in ('lmG', 'lmE', 'lmI1', 'lmI2', 'lmN'):
    f = f'{sys.argv[1]}/{n}.png'
    if os.path.exists(f): Image.open(f).convert('RGB').save(f'{sys.argv[2]}/{n}.webp', **(dict(lossless=True, quality=40) if 'I' in n else dict(quality=94, method=4)))
Image.open(sys.argv[3]).convert('RGB').save(sys.argv[2]+'/sky.webp', quality=90)
PY
cp "$O/solid.json" src/solid.json; ls -la $P
