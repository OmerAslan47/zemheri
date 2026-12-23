"""python spectro.py out.png fmax name [name ...]"""
import sys, glob
import numpy as np, soundfile as sf, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from common import *
out, fmax, names = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
cols = 3 if len(names) > 6 else 2; rows = (len(names) + cols - 1) // cols
fig, ax = plt.subplots(rows, cols, figsize=(6.2 * cols, 2.5 * rows), squeeze=False)
for a in ax.flat: a.axis('off')
for k, nm in enumerate(names):
    p = glob.glob(f'{OUT}/*/{nm}.ogg')[0]; x, _ = sf.read(p, always_2d=True); x = x.mean(1)
    a = ax[k // cols][k % cols]; a.axis('on')
    nf = 4096 if len(x) > 10 * SR else 1024
    a.specgram(x + 1e-10, NFFT=nf, Fs=SR, noverlap=nf // 2, vmin=-120, vmax=-25, cmap='magma'); a.set_ylim(0, fmax)
    a.set_title(f'{nm} {len(x)/SR:.2f}s', fontsize=9)
plt.tight_layout(); plt.savefig(out, dpi=75)
