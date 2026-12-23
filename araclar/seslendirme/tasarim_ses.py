"""Stage 1: design candidate reference voices from text descriptions (no real person is cloned)."""
from ortak import *
import soundfile as sf, torch, sys

VOICES = {
 "yusuf": ("A Turkish man in his forties, deep low chest voice, rough, tired and warm, natural conversational acting",
           "Yolda kar fena bastırdı. Az daha dayanalım, eve varınca sobayı yakarız, sıcacık bir çay içeriz."),
 "elif":  ("A small eight year old Turkish girl, very high pitched thin child voice, innocent, natural speech",
           "Baba, Karabaş bahçede karla oynuyor! Ben de çıkabilir miyim? Atkımı takacağım, söz veriyorum."),
 "zehra": ("A seventy five year old Turkish village grandmother, old creaky low female voice, very slow, storyteller",
           "Eskiden kışlar uzun olurdu yavrum. Kurtlar köyün içine inerdi, biz de ocağın başında masal anlatırdık."),
 "zehra_yasli": ("A ninety year old Turkish woman, very old frail trembling breathy voice, weak, slow, loving",
           "Gözlerim artık iyi görmüyor oğlum. Sesim de kısıldı. Ama söyleyeceklerim var, beni iyi dinle."),
 "nermin": ("A thirty year old educated Turkish woman, clear polite Istanbul accent, gentle researcher interviewing",
           "Merhaba teyzeciğim. Üniversiteden geliyorum, eski anlatıları derliyoruz. Rahatsız etmiyorum umarım."),
 "hasan": ("A ten year old Turkish boy, child voice, high pitched, weak and cold, soft",
           "Dışarısı çok soğuk. Köpeğimiz yine kaçmış. Ben onu bulup hemen geri gelirim, kimseye söyleme."),
 "meryem": ("A thirty five year old Turkish woman shouting loudly from far away, urgent, strong voice",
           "Neredesin! Duyuyor musun beni! Buraya gel, yol bu tarafta! Çabuk ol, hava kararıyor!"),
 "yusuf_b": ("A forty year old Turkish man with a very deep bass-baritone voice, husky, weary, gentle, speaks quietly and naturally, close microphone",
           "Yolda kar fena bastırdı. Az daha dayanalım, eve varınca sobayı yakarız, sıcacık bir çay içeriz."),
 "derin": ("A very old man with an extremely deep, slow, dark, ominous bass voice",
           "Bu dağda gece uzun sürer. Kapılar kapanır, ocaklar söner, herkes kendi adını unutur."),
}
if __name__ == "__main__":
    d = S / "ref_aday"; d.mkdir(exist_ok=True)
    m = load_tts(); sr = m.tts_model.sample_rate
    names = sys.argv[1:] or list(VOICES)
    for n in names:
        desc, txt = VOICES[n]
        for seed in range(5):
            p = d / f"{n}_{seed}.wav"
            if p.exists(): continue
            torch.manual_seed(100 + seed)
            w = m.generate(text=f"({desc}){txt}", cfg_value=2.0, inference_timesteps=10)
            sf.write(p, w, sr); print(p.name, round(len(w)/sr, 1), flush=True)
    print("DONE")
