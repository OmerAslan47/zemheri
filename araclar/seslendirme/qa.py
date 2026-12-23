"""Measurements: Whisper transcription, text similarity, pitch, speaker embedding."""
from ortak import *
import re, difflib
import numpy as np, librosa

_W = _E = None

def whisper():
    global _W
    if _W is None:
        from faster_whisper import WhisperModel
        _W = WhisperModel(snapshot_download("mobiuslabsgmbh/faster-whisper-large-v3-turbo"),
                          device="cpu", compute_type="int8", cpu_threads=8)
    return _W

def load16(path):
    return librosa.load(str(path), sr=16000, mono=True)[0]

def transcribe(y16, times=False):
    y = np.concatenate([np.zeros(4800, np.float32), y16 / (np.abs(y16).max() + 1e-9) * 0.7,
                        np.zeros(4800, np.float32)])
    seg, _ = whisper().transcribe(y, language="tr", beam_size=5, condition_on_previous_text=False,
                                  temperature=0.0, vad_filter=False, word_timestamps=times)
    seg = list(seg)
    text = " ".join(s.text for s in seg).strip()
    if not times:
        return text
    w = [x for s in seg for x in (s.words or [])]
    return text, (w[0].start - 0.3 if w else 0.0), (w[-1].end - 0.3 if w else 0.0)

_NUM = {"14": "on dört", "1978": "bin dokuz yüz yetmiş sekiz", "61": "altmış bir", "33": "otuz üç",
        "3": "üç", "4": "dört", "5": "beş", "20": "yirmi", "2": "iki", "10": "on"}

def norm(t):
    t = t.replace("İ", "i").replace("I", "ı").lower()
    t = re.sub(r"\d+", lambda m: _NUM.get(m.group(), m.group()), t)
    for a, b in (("â", "a"), ("î", "i"), ("û", "u")):
        t = t.replace(a, b)
    t = re.sub(r"['’`]", "", t)
    return re.sub(r"\s+", " ", re.sub(r"[^a-zçğıöşü0-9 ]", " ", t)).strip()

def similarity(ref, hyp):
    a, b = norm(ref).replace(" ", ""), norm(hyp).replace(" ", "")
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()

def pitch(y16):
    f0, v, p = librosa.pyin(y16, fmin=60, fmax=600, sr=16000, frame_length=1024)
    f = f0[v & (p > 0.3)]
    if len(f) < 5:
        return 0.0, 0.0
    return float(np.median(f)), float(np.std(12 * np.log2(f / np.median(f))))

def embed(y16):
    global _E
    if _E is None:
        from speechbrain.inference.speaker import EncoderClassifier
        from speechbrain.utils.fetching import LocalStrategy
        _E = EncoderClassifier.from_hparams(source=snapshot_download("speechbrain/spkrec-ecapa-voxceleb"),
                                            savedir=str(S / "ecapa"), local_strategy=LocalStrategy.COPY)
    e = _E.encode_batch(torch.from_numpy(y16).float()[None]).squeeze().cpu().numpy()
    return e / np.linalg.norm(e)
