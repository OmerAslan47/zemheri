"""foto klasorundeki goruntuleri tek sayfada birlestirir: python tablo.py cikti.jpg sutun genislik dosya..."""
import sys, subprocess, math
c, s, g, *d = sys.argv[1:]; s = int(s); g = int(g); h = int(g * 9 / 16); r = math.ceil(len(d) / s)
f = "".join(f"[{i}:v]scale={g}:{h}:force_original_aspect_ratio=decrease,pad={g}:{h}:(ow-iw)/2:(oh-ih)/2[v{i}];" for i in range(len(d)))
f += "".join(f"[v{i}]" for i in range(len(d))) + (f"xstack=inputs={len(d)}:layout=" + "|".join(f"{(i%s)*g}_{(i//s)*h}" for i in range(len(d))) + ":fill=black[o]" if len(d) > 1 else "null[o]")
subprocess.run(["ffmpeg", "-v", "error", "-y", *sum([["-i", x] for x in d], []), "-filter_complex", f, "-map", "[o]", "-frames:v", "1", "-q:v", "3", c], check=True)
