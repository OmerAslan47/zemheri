"""The name Karakoncolos is read with a hard k; try spellings that force the Turkish c. Adds takes to cand/, prints transcripts."""
import json, sys, zlib
from uret import *
from duzelt import VOICE
SP = ["Karakonjolos", "Karakon colos", "Kara koncolos", "Karakoncoloz"]
if __name__ == "__main__":
    m = load_tts()
    for i in sys.argv[1:]:
        d, style, *_ = info(i); jf = CAND / f"{i}.json"; cs = json.load(open(jf, encoding="utf8"))
        for k in range(8):
            n = len(cs); p = CAND / f"{i}_{n}.wav"; sp = SP[k % 4]
            t = d["metin"].replace("Karakoncolos", sp).replace("karakoncolos", sp.lower())
            assert t != d["metin"]
            st = VOICE.get(d["karakter"], "") + ["natural clear speech, {s}", "{s}"][k // 4].format(s=style)
            sf.write(p, synth(m, t, st, REF[d["karakter"]], zlib.crc32(i.encode()) % 100000 + 9000 + n), m.tts_model.sample_rate)
            c = dict(n=n, **measure(p, i)); cs.append(c)
            print(i, n, sp, "|", c["hyp"], c["sim"], "voiced", c["voiced"], "f0", c["f0"], "spk", c["spk"], flush=True)
            json.dump(cs, open(jf, "w", encoding="utf8"), ensure_ascii=False)
    print("BITTI", flush=True)
