"""goruntu.gd --parca=ses kayitlarinin yuksekligini (LUFS) olcer: python araclar/ses_olc.py KLASOR"""
import glob, os, re, subprocess, sys

def lufs(f):
    o = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-af", "ebur128=framelog=quiet:peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", o); t = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", o)
    return (float(i[-1]) if i else -99.0), (t[-1] if t else "?")

for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.wav"))):
    i, t = lufs(f)
    print(f"{os.path.basename(f)[:-4]:24s} {i:7.1f} LUFS  tepe {t} dBFS")
