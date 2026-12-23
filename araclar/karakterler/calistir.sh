#!/bin/sh
# usage: calistir.sh script.py [args]
export BLENDER_USER_RESOURCES="$(cygpath -m ~)/zemheri_gecici/karakterler/blender_user"
"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --python-exit-code 1 --python "$@"
