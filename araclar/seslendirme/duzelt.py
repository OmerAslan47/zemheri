"""Second pass for weak lines: ranks candidates by the FINISHED sound (after whisper/tremor/tempo/mastering), makes more if needed.
python duzelt.py [--uretme] id ...    (--uretme: only re-choose among existing candidates, no GPU)"""
import sys, json, zlib
from uret import *

ALT = ["natural clear speech, {s}", "{s}", "clear pronunciation, {s}", "natural clear speech"]
VOICE = {"yusuf": "deep male voice, ", "yaratik_yusuf": "deep male voice, "}
F0 = {"yusuf": (75, 200, 290), "yaratik_yusuf": (75, 190, 260)}      # lowest, highest normal, highest shout

def rank(c, i):
    d, _, whisper, shout, *_ = info(i)
    s = c["score"]
    if not whisper:
        s += 5 * min(c["voiced"], 0.75)                               # hoarse, half-voiced takes sound broken
        lo, hi, sh = F0.get(d["karakter"], (0, 999, 999))
        if c["f0"] and not lo <= c["f0"] <= (sh if shout else hi): s -= 4
    return s

def enough(c, r, i):
    _, _, whisper, shout, *_ = info(i)
    return r["similarity"] >= 0.985 and (whisper or c["voiced"] >= 0.55) and (whisper or shout or c["spk"] >= (0.3 if len(norm(LINES[i]["metin"])) < 14 else 0.4)) and rank(c, i) >= c["score"]

def pick(m, i, cs, seen):
    for c in sorted(cs, key=lambda c: -rank(c, i))[:5]:
        if c["n"] not in seen:
            seen[c["n"]] = (c, finish(m, i, [c]))
    ok = [t for t in seen.values() if enough(*t, i)]
    c, r = max(ok or seen.values(), key=lambda t: rank(t[0], i) + 14 * t[1]["similarity"])
    return c, r, bool(ok)

if __name__ == "__main__":
    dry = "--uretme" in sys.argv; ids = [a for a in sys.argv[1:] if a[0] != "-"]
    m = None if dry else load_tts()
    for i in ids:
        d, style, *_ = info(i); jf = CAND / f"{i}.json"
        cs = json.load(open(jf, encoding="utf8")); seen = {}; first = len(cs)
        c, r, ok = pick(m, i, cs, seen)
        while not ok and not dry and len(cs) < first + 10:
            for _ in range(2):
                n = len(cs); p = CAND / f"{i}_{n}.wav"
                st = VOICE.get(d["karakter"], "") + ALT[n % len(ALT)].format(s=style)
                sf.write(p, synth(m, d["metin"], st, REF[d["karakter"]], zlib.crc32(i.encode()) % 100000 + 7000 + n), m.tts_model.sample_rate)
                cs.append(dict(n=n, **measure(p, i)))
            json.dump(cs, open(jf, "w", encoding="utf8"), ensure_ascii=False)
            c, r, ok = pick(m, i, cs, seen)
        r = finish(m, i, [c]); r["attempts"] = len(cs)
        json.dump(r, open(FIN / f"{i}.json", "w", encoding="utf8"), ensure_ascii=False)
        print("IYI " if ok else "ZAYIF", i, "aday", len(cs), "secilen", c["n"], "sim", r["similarity"], "voiced", c["voiced"], "f0", c["f0"], "spk", c["spk"], "|", d["metin"], "=>", r["transcript"], flush=True)
    report(); print("BITTI", flush=True)
