"""model_sayfa.py name : contact sheets of every model in veri/modeller.json from raw/r/*.png"""
import sys; from ortak import *
d = json.load(open(f"{PROJE}/veri/modeller.json", encoding="utf-8"))
names = list(d)
for k in range(0, len(names), 45):
    sheet([(f"{n} {d[n]['ucgen']}", f"{RAW}/r/{n}.png" if os.path.exists(f"{RAW}/r/{n}.png") else None) for n in names[k:k+45]], f"{ONIZLEME}/{sys.argv[1]}_{k//45+1}.png", 230, 9)
