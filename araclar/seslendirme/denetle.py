"""Signal checks on the finished lines (no ML): python denetle.py  -> prints only suspicious lines, writes scratch/denetim.json"""
import json, os, re
from pathlib import Path
import numpy as np, soundfile as sf, librosa
R = Path(os.path.expanduser(r"~/Desktop/Oyun").replace("\\", "/"))
S = Path(os.path.expanduser(r"~/zemheri_gecici/seslendirme").replace("\\", "/"))
D = json.load(open(R / "proje/veri/diyalog.json", encoding="utf8"))
import sys
N, M = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
D = dict(list(D.items())[N::M])
out = {}
for i, d in D.items():
    p = R / f"proje/ses/diyalog/{i}.ogg"; fj = S / f"final/{i}.json"
    if not (p.exists() and fj.exists()): continue
    x, sr = sf.read(p, dtype="float32")
    y = librosa.resample(x, orig_sr=sr, target_sr=16000)
    f = json.load(open(fj, encoding="utf8"))
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=256)[0]
    on = rms > rms.max() * 0.06; idx = np.where(on)[0]
    f0, v, _ = librosa.pyin(y, fmin=60, fmax=600, sr=16000, frame_length=1024, hop_length=256)
    n = min(len(v), len(rms)); loud = rms[:n] > rms.max() * 0.1
    voiced = float(v[:n][loud].mean()); f0m = float(np.nanmedian(f0[:n][loud & v[:n]])) if (loud & v[:n]).any() else 0
    gap = run = 0
    for b in on[idx[0]:idx[-1] + 1]:
        run = 0 if b else run + 1; gap = max(gap, run)
    speech = (idx[-1] - idx[0]) * 0.016
    letters = len(re.sub(r"\W", "", d["metin"]))
    dif = np.abs(np.diff(x)); click = float(dif.max() / (np.percentile(dif, 99.5) + 1e-9))
    c = json.load(open(S / f"cand/{i}.json", encoding="utf8"))
    whisper = d["ton"] == "neredeyse duyulmaz" or ("fisilti" in d["ton"] and "yakin" not in d["ton"])
    r = dict(kar=d["karakter"], ton=d["ton"], metin=d["metin"], hyp=f["transcript"], sim=f["similarity"], spk=f["speaker_sim"],
             sn=f["seconds"], voiced=round(voiced, 2), f0=round(f0m), bosluk=round(gap * 0.016, 2), hiz=round(letters / max(speech, .1), 1),
             bas=round(idx[0] * .016, 2), son=round(len(y) / 16000 - idx[-1] * .016, 2), tik=round(click, 1), aday=[(k["n"], k["sim"], k["voiced"], k["spk"]) for k in c])
    u = []
    if not whisper and voiced < 0.45: u.append("SESSIZ")
    if whisper and voiced > 0.25: u.append("FISILTI_DEGIL")
    if r["sim"] < 0.97: u.append("SOZ")
    if gap * .016 > 1.0: u.append("BOSLUK")
    if r["hiz"] > 17: u.append("HIZLI")
    if r["hiz"] < 5: u.append("YAVAS")
    if r["bas"] > .2 or r["son"] > .35: u.append("KENAR")
    if click > 12: u.append("TIK")
    if not whisper and r["spk"] < 0.4: u.append("KISI")
    r["uyari"] = u; out[i] = r
json.dump(out, open(S / f"denetim_{N}.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print(len(out), "satir;", sum(bool(r["uyari"]) for r in out.values()), "supheli")
for i, r in out.items():
    if r["uyari"]: print(i, r["kar"], "|", r["ton"], "|", r["metin"], "=>", r["hyp"], "|", *r["uyari"], "| voiced", r["voiced"], "f0", r["f0"], "spk", r["spk"], "hiz", r["hiz"], "bosluk", r["bosluk"], "tik", r["tik"], "| aday", r["aday"])
