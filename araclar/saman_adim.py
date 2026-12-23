"""Samanlikta ayak sesi: toprak adiminin ustune rastgele kuru cit cit taneleri (kendi uretimimiz)."""
import math, random, subprocess, wave, struct, tempfile, os

K = os.path.join(os.path.dirname(__file__), "..", "proje", "ses", "efekt")
HIZ = 44100

for i in range(1, 6):
    random.seed(40 + i)
    n = int(HIZ * 0.42)
    ses = [0.0] * n
    for _ in range(230):                      # her tane: 2-9 ms'lik sonen gurultu
        t = int(min(random.expovariate(1 / 0.10), 0.36) * HIZ)
        u = int(HIZ * random.uniform(0.002, 0.009))
        g = random.uniform(0.08, 0.5) * math.exp(-t / (HIZ * 0.17))
        onceki = 0.0
        for j in range(min(u, n - t)):
            x = random.uniform(-1, 1)
            ses[t + j] += (x - onceki * 0.7) * g * (1 - j / u) ** 2   # tiz agirlikli
            onceki = x
    tepe = max(abs(x) for x in ses)
    ham = os.path.join(tempfile.gettempdir(), f"saman_{i}.wav")
    with wave.open(ham, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(HIZ)
        w.writeframes(b"".join(struct.pack("<h", int(x / tepe * 20000)) for x in ses))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ham, "-i", os.path.join(K, f"adim_toprak_{i}.ogg"),
        "-filter_complex", "[0]highpass=f=900,lowpass=f=8500[s];[1]volume=0.55,lowpass=f=900[t];[s][t]amix=inputs=2:normalize=0,alimiter=limit=0.7",
        "-ac", "1", "-c:a", "libvorbis", "-q:a", "5", os.path.join(K, f"adim_saman_{i}.ogg")], check=True)
    os.remove(ham)
print("5 dosya yazildi")
