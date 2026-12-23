#!/bin/sh
# Regenerates every prop and story image from scratch.
set -e
cd "$(dirname "$0")"
S="$(cygpath -m ~)/zemheri_gecici/ozel_esya"
B="C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
mkdir -p "$S/dl/fonts" "$S/tex" "$S/onizleme"
[ -x "$S/venv/Scripts/python" ] || { python -m venv "$S/venv"; "$S/venv/Scripts/python" -m pip install -q pillow numpy fonttools; }
G=https://raw.githubusercontent.com/google/fonts/main/ofl
for u in "caveat/Caveat%5Bwght%5D.ttf caveat" "patrickhand/PatrickHand-Regular.ttf patrick" "oswald/Oswald%5Bwght%5D.ttf oswald" "playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf playfair"; do
  set -- $u
  [ -f "$S/dl/fonts/$2.ttf" ] || curl -sSfL -A game-asset-fetch/1.0 -o "$S/dl/fonts/$2.ttf" "$G/$1"
done
"$S/venv/Scripts/python" gen_tex.py
"$B" -b --factory-startup --python foto_sahne.py
"$S/venv/Scripts/python" gen_story.py      # before the props: the picture frame embeds the photo
"$B" -b --factory-startup --python run.py
"$S/venv/Scripts/python" manifest.py
