"""Stage 2+3: generate candidates for every line, score them, keep the best, master to OGG.
Resumable. Usage: python uret.py [id ...]   (given ids are re-mastered from cached candidates)
Candidates: <scratch>/cand/<id>_<n>.wav, scores: <scratch>/cand/<id>.json"""
from ortak import *
from qa import *
import dsp, json, sys, csv, time, zlib
import numpy as np, soundfile as sf, librosa

LINES = json.load(open(ROOT / "proje/veri/diyalog.json", encoding="utf8"))
CAND = S / "cand"; FIN = S / "final"
REF = {"yusuf": "yusuf_2", "yaratik_yusuf": "yusuf_2", "elif": "elif_0", "sahte": "elif_0",
       "zehra": "zehra_0", "nermin": "nermin_4", "hasan": "hasan_1", "meryem": "meryem_1", "yaratik": "derin_4"}
LAYERS = ["elif_0", "zehra_0"]          # extra voices of the creature

FLAT = "flat emotionless monotone voice, unnaturally calm, slow, no intonation"
STYLE = {
 "merakli, usumus": "curious little child, cold, small voice", "sicak, yorgun": "warm, tired, gentle",
 "biraz huzursuz": "a little uneasy, worried", "yatistirici": "soothing, reassuring, gentle",
 "uslu": "obedient, soft, small voice", "sasirmis": "surprised, puzzled", "saskin": "confused, bewildered",
 "tedirgin, yavas": "nervous, hesitant, slow", "gergin, kararli": "tense, firm serious warning",
 "panik, bagirarak": "shouting loudly in panic, desperate yelling", "nefes nefese": "out of breath, panting, exhausted from running",
 "endiseli": "worried, anxious", "seslenerek": "calling out loudly, searching for someone",
 "alcak ses": "low quiet voice, thoughtful", "huzursuz": "uneasy, suspicious", "rahatlamis": "relieved, breathing out, happy",
 "sefkatli": "tender, loving, soft", "sefkatli, kararli": "tender but determined", "dusunceli": "thoughtful, talking to himself",
 "caninin sikkin": "annoyed, frustrated, muttering", "panik": "panicked, urgent, shouting", "aglamakli": "about to cry, tearful trembling voice",
 "dehset, fisilti": "whispering, horrified", "titreyerek": "shivering from cold, trembling weak voice",
 "alcak ses, hatirlayarak": "quiet, remembering the past, nostalgic", "farkina varmis": "sudden realisation",
 "huzunlu": "sad, sorrowful, slow", "huzunlu, alcak": "sad, quiet, slow", "kararli": "determined, firm",
 "resmi, kibar": "formal, polite, clear", "agir, sakin": "very slow, calm, grave storytelling", "merakli": "curious, interested",
 "uyararak": "warning sternly, slow and serious", "agir, korkutucu": "slow, ominous, frightening storytelling",
 "fisiltiya yakin": "very quiet, almost whispering, ominous", "zayif, cocuk": "weak, faint, freezing child, pleading",
 "duz, soguk": "cold flat emotionless voice, slow", "sarsilmis, fisilti": "whispering, shaken", "sarsilmis": "shaken, stunned, voice breaking",
 "kendini ikna ederek": "trying to convince himself, shaken, quiet", "kibar": "polite, gentle",
 "uzun sessizlikten sonra": "slow, hesitant, heavy, after a long silence", "pisman": "full of regret, heavy, slow",
 "uzaktan bagirarak": "shouting very loudly to someone far away", "uzaktan, aglamakli": "crying and shouting loudly for help",
 "nefes nefese, kararli": "out of breath, determined", "uzaktan, duz": "calling loudly but emotionless and flat",
 "umutlu, alcak": "hopeful, quiet, gentle", "rahatlamis, aglamakli": "crying with relief, voice breaking",
 "zayif, titreyerek": "very weak, shivering, faint", "gergin": "tense, suspicious", "irkilmis": "startled",
 "cok zayif": "extremely weak, faint, exhausted, slow", "yasli, yorgun, sevgi dolu": "very old, frail, tired, loving, slow",
 "anlatarak": "very old frail woman telling a painful memory, slow", "sesi titreyerek": "voice trembling with emotion",
 "kirik": "broken, grieving, voice cracking", "aglamakli, sevgi dolu": "crying softly, loving, voice breaking",
 "agir, kesin": "very slow, grave, emphatic", "gergin, yavas": "tense, slow, careful", "gergin, fisilti": "whispering, tense",
 "cok zayif, titreyerek": "extremely weak, freezing, shivering, faint", "aglamakli, zayif": "crying weakly",
 "sarsilmis, alcak": "shaken, quiet, haunted", "zayif": "weak, faint, cold", "zayif, aglamakli": "weak, tearful",
 "nefes nefese, supheli": "out of breath, suspicious", "bitkin, aglamakli": "exhausted, crying weakly",
 "aglayarak": "crying, sobbing, voice breaking with relief", "korkmus": "frightened, shaky",
 "kararli, sert": "firm, loud, defiant", "yorgun, huzurlu": "tired, peaceful, soft", "bitkin": "exhausted, sleepy, faint",
 "huzurlu, sicak": "peaceful, warm, happy child", "neredeyse duyulmaz": "barely audible whisper",
 "bitkin, bos": "exhausted, empty, hollow",
 "fisilti": "whispering very quietly", "fisilti, korkmus": "whispering very quietly, scared",
 "fisilti, usumus": "whispering very quietly, cold and shivering", "fisilti, nefes nefese": "whispering, out of breath",
 "fisilti, sert": "harsh sharp whisper",
}

def info(i):
    d = LINES[i]; ton, who = d["ton"], d["karakter"]
    whisper = ton == "neredeyse duyulmaz" or ("fisilti" in ton and "yakin" not in ton)
    shout = any(k in ton for k in ("bagirarak", "panik", "ciglik", "seslenerek", "uzaktan, aglamakli", "uzaktan, duz"))
    flat = who in ("sahte", "yaratik_yusuf", "yaratik")
    if who == "sahte":
        if "fisilti" in ton: st = "whispering, calm, emotionless, slow"
        elif "ciglik" in ton: st, flat = "screaming for help, child", False
        else:
            st = FLAT
            if "gulumseyen" in ton: st += ", faint smile"
    elif who == "yaratik_yusuf": st = FLAT
    elif who == "yaratik": st = "extremely deep, slow, dark, ominous, " + ("angry" if "ofkeli" in ton else "calm")
    else:
        st = STYLE[ton]
        if who == "zehra":
            st = ("very old frail woman, " if i.startswith("k3") else "old village woman, ") + st
    target = -26 if whisper else -16 if shout else -23 if ("zayif" in ton or ton in ("alcak ses", "fisiltiya yakin", "bitkin")) else -20
    shiver = (0.9 if "titreyerek" in ton and who != "zehra" else 0.55 if "titreyerek" in ton or i.startswith("k3")
              else 0.45 if "usumus" in ton else 0.0)
    speed = 0.93 if (who == "sahte" and not shout) else 0.95 if (who == "yaratik_yusuf" or i.startswith("k3")) else 1.0
    return d, st, whisper, shout, flat, target, shiver, speed

REFEMB = {}
def refemb(name):
    if name not in REFEMB:
        REFEMB[name] = embed(load16(S / "ref_aday" / f"{name}.wav"))
    return REFEMB[name]

def measure(path, i):
    d, st, whisper, shout, flat, *_ = info(i)
    y = load16(path); dur = len(y) / 16000
    hyp, a, b = transcribe(y, times=True)
    sim = similarity(d["metin"], hyp)
    f0, sd = pitch(y)
    rms = librosa.feature.rms(y=y, frame_length=1024, hop_length=256)[0]
    on = np.where(rms > rms.max() * 0.06)[0]
    speech = (on[-1] - on[0]) * 0.016 if len(on) else 0
    extra = max(0.0, a - on[0] * 0.016 - 0.45) + max(0.0, on[-1] * 0.016 - b - 0.6) if len(on) and b > 0 else 0.0
    v = librosa.pyin(y, fmin=60, fmax=600, sr=16000, frame_length=1024)[1]
    loud = rms[:len(v)] > rms.max() * 0.08
    voiced = float(v[:len(loud)][loud].mean()) if loud.any() else 0.0
    spk = float(embed(y) @ refemb(REF[d["karakter"]]))
    cps = len(norm(d["metin"])) / max(speech, 0.2)
    score = 12 * sim - 3 * min(extra, 1.5)
    if not whisper: score += 3 * min(spk, 0.75)
    if whisper: score += 1.0 * (voiced < 0.15)          # a natural whisper beats a processed one
    if cps < 5: score -= (5 - cps) * 0.6
    if cps > 19: score -= (cps - 19) * 0.3
    if d["karakter"] == "yaratik": score -= 0.02 * max(0, f0 - 160)
    if flat: score -= 0.35 * sd
    elif not whisper: score += 0.12 * min(sd, 5)
    if shout and f0: score += min(f0 / 200, 2.0) * 0.5
    return dict(sim=round(sim, 3), spk=round(spk, 3), f0=round(f0), sd=round(sd, 2), extra=round(extra, 2),
                voiced=round(voiced, 2), cps=round(cps, 1), dur=round(dur, 2), score=round(float(score), 3), hyp=hyp)

def good(c, lax):
    return c["sim"] >= 0.95 and c["extra"] < 0.3 and c["spk"] >= lax

def synth(m, text, style, ref, seed):
    torch.manual_seed(seed)
    return m.generate(f"({style}){text}", reference_wav_path=str(S / "ref_aday" / f"{ref}.wav"),
                      cfg_value=2.0, inference_timesteps=10)

def candidates(m, i, more=0):
    d, style, whisper, shout, *_ = info(i)
    jf = CAND / f"{i}.json"
    cs = json.load(open(jf, encoding="utf8")) if jf.exists() else []
    short = len(norm(d["metin"])) < 14
    lo, hi = (5, 10) if short else (3, 7)
    lax = -1.0 if whisper else 0.25 if (short or shout) else 0.45     # embeddings are unreliable there
    if d["karakter"] == "sahte":
        lo = max(lo, 4)
    if more:
        lo, hi = min(len(cs) + more, 14), 14
    while len(cs) < lo or (len(cs) < hi and not any(good(c, lax) for c in cs)):
        n = len(cs); p = CAND / f"{i}_{n}.wav"
        st = style
        if n >= 5 and not any(c["sim"] >= 0.9 for c in cs):
            st = "whispering" if whisper else "natural clear speech"                      # style prompt hurts this line
        w = synth(m, d["metin"], st, REF[d["karakter"]], zlib.crc32(i.encode()) % 100000 + n)
        sf.write(p, w, m.tts_model.sample_rate)
        cs.append(dict(n=n, **measure(p, i)))
        json.dump(cs, open(jf, "w", encoding="utf8"), ensure_ascii=False)
    return cs

def shift(y, sr, semitones):
    """Pitch and formants down together (a bigger throat), duration kept."""
    r = 2 ** (semitones / 12)
    z = librosa.resample(y, orig_sr=sr, target_sr=int(round(sr / r)), res_type="soxr_hq")
    return dsp.tempo(z, sr, round(1 / r, 4)) if r < 1 else z

def creature(m, i, main, sr):
    """Deep voice + child + old woman, slightly out of sync, main voice stays on top."""
    main = dsp.trim(shift(main, sr, -2.5), sr, pad=0.0)
    text = LINES[i]["metin"]; mix = np.zeros(len(main) + int(0.45 * sr), np.float32)
    quiet = 4 if len(norm(text)) < 14 else 0           # one short word is easily buried
    mix[:len(main)] += main
    rm = np.sqrt(np.mean(main ** 2))
    for k, (ref, offs, db, semi) in enumerate([("elif_0", 0.05, -13, -1.0), ("zehra_0", 0.09, -11, -2.0)]):
        best = None
        for n in range(4):
            p = CAND / f"{i}_{ref}_{n}.wav"
            if not p.exists():
                sf.write(p, synth(m, text, "slow, eerie, emotionless", ref, 500 + n + k * 10), sr)
            y16 = load16(p); sim = similarity(text, transcribe(y16))
            if best is None or sim > best[0]:
                best = (sim, p)
            if sim >= 0.9:
                break
        y = dsp.trim(shift(sf.read(best[1], dtype="float32")[0], sr, semi), sr, pad=0.0)
        f = float(np.clip(len(y) / len(main), 0.7, 1.45))
        y = dsp.tempo(y, sr, round(f, 3))
        y *= rm / (np.sqrt(np.mean(y ** 2)) + 1e-9) * 10 ** ((db - quiet) / 20)
        a = int(offs * sr); y = y[:len(mix) - a]; mix[a:a + len(y)] += y
    return mix

def render(m, i, c):
    d, style, whisper, shout, flat, target, shiver, speed = info(i)
    y, sr = sf.read(CAND / f"{i}_{c['n']}.wav", dtype="float32")
    y = dsp.trim(y, sr, pad=0.02)
    if d["karakter"] == "yaratik":
        return creature(m, i, y, sr), sr
    if whisper and c["voiced"] >= 0.15:
        y = dsp.whisperize(y, sr)
    if speed != 1.0:
        y = dsp.tempo(y, sr, speed)
    if shiver and not whisper:
        y = dsp.tremor(y, sr, shiver, zlib.crc32(i.encode()))
    return y, sr

def finish(m, i, cs):
    d, style, whisper, shout, flat, target, shiver, speed = info(i)
    tried = []                          # after processing, the words must still be understood
    for c in sorted(cs, key=lambda c: -c["score"])[:4]:
        y, sr = render(m, i, c)
        sim = similarity(d["metin"], transcribe(librosa.resample(y, orig_sr=sr, target_sr=16000)))
        tried.append((sim, c["score"], c["n"], c, y))
        if sim >= 0.95:
            break
    best, y = max(tried, key=lambda t: t[:3])[3:]
    y, sr = dsp.master(y, sr, target)
    out = OUT / f"{i}.ogg"
    dsp.save_ogg(out, y, sr)
    z, zsr = sf.read(out, dtype="float32")
    y16 = librosa.resample(z, orig_sr=zsr, target_sr=16000)
    hyp = transcribe(y16); f0, _ = pitch(y16)
    r = dict(id=i, seconds=round(len(z) / zsr, 3), similarity=round(similarity(d["metin"], hyp), 3), median_pitch=round(f0),
             attempts=len(cs), speaker_sim=best["spk"], lufs=round(float(dsp.lufs(z, zsr)), 1),
             peak=round(float(np.abs(z).max()), 3), karakter=d["karakter"], chosen=best["n"], transcript=hyp)
    json.dump(r, open(FIN / f"{i}.json", "w", encoding="utf8"), ensure_ascii=False)
    return r

def report():
    rows = [json.load(open(FIN / f"{i}.json", encoding="utf8")) for i in LINES if (FIN / f"{i}.json").exists()]
    if not rows:
        return
    with open(ROOT / "tasarim/seslendirme_rapor.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    json.dump({r["id"]: r["seconds"] for r in rows},
              open(ROOT / "proje/veri/diyalog_sure.json", "w", encoding="utf8"), indent=1)

if __name__ == "__main__":
    for p in (CAND, FIN, OUT):
        p.mkdir(parents=True, exist_ok=True)
    ids = sys.argv[1:] or [i for i in LINES if not (FIN / f"{i}.json").exists()]
    m = load_tts()
    t0 = time.time()
    for k, i in enumerate(ids):
        try:
            r = finish(m, i, candidates(m, i))
            while r["similarity"] < 0.95 and r["attempts"] < 12:      # words lost in the final file
                r = finish(m, i, candidates(m, i, more=3))
            print(f"OK {k+1}/{len(ids)} {i} sim={r['similarity']} try={r['attempts']} {r['seconds']}s "
                  f"t={time.time()-t0:.0f} | {r['transcript']}", flush=True)
        except Exception as e:
            import traceback; traceback.print_exc()
            print("FAIL", i, repr(e), flush=True)
        if k % 5 == 0:
            report()
    report()
    print("DONE", flush=True)
