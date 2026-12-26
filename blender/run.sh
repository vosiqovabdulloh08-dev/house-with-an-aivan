# Всё целиком: узоры, листва, модель, свет, сжатие. Короткие пути нужны Windows (лимит 260 символов). Нужен python с Pillow.
set -eo pipefail; cd "$(dirname "$0")/.."
export W="$(cygpath -m "${W:-$TEMP/house-build}")"; mkdir -p "$W/o" "$W/a/m"; cp -r blender/assets/. "$W/a"; node plan.mjs
[ -f "$W/a/m/day.hdr" ] || node blender/fetch.mjs "$W/a/m"       # модели и небо с Poly Haven, если ещё не скачаны
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; F='OK|BAKED|Error:|line [0-9]'
b() { "$BL" -b "$1" --python-exit-code 1 -P "blender/$2" -- "${@:3}" 2>&1 | grep --line-buffered -E "$F"; }
b --factory-startup prep.py "$W/a"; for k in a b c; do b --factory-startup cards.py $k "$W/a"; done; python blender/atlas.py "$W/a"
b --factory-startup build.py "$W/a" "$W/o" "$PWD/plan.json"
PART=v Q=.6 b "$W/o/house.blend" bake.py "$W/o"; PART=me Q=.6 b "$W/o/house.blend" bake.py "$W/o"
bash blender/pack.sh; node src/walk.test.mjs | tail -1
