#!/bin/sh
# Rebuild all audio. Needs ffmpeg and a python with: numpy scipy soundfile pyloudnorm (matplotlib for spectro.py)
# First time: python fetch.py && (cd "$ZEMHERI_SES" && python /path/to/fetch_vsco.py)
cd "$(dirname "$0")" && PY=${PY:-python}
$PY -X utf8 sfx.py && $PY -X utf8 voice.py && $PY -X utf8 amb.py && $PY -X utf8 music.py && $PY -X utf8 gate.py && $PY -X utf8 credits.py
