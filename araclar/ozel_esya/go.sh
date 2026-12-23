#!/bin/sh
# usage: go.sh sheetname props...   (build, preview, contact sheet)
cd "$(dirname "$0")"
B="C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
S="$(cygpath -m ~)/zemheri_gecici/ozel_esya"
n=$1; shift
[ -z "$NOBUILD" ] && "$B" -b --factory-startup --python run.py -- "$@" 2>&1 | grep -E "^DONE|EXPORT|FAIL|Error|Trace|line " | head -30
"$B" -b --factory-startup --python preview.py -- --views ${VIEWS:--25/18,35/32} "$@" 2>&1 | grep -E "Error|Trace" | head
"$S/venv/Scripts/python" sheet.py $n.png "$@"
