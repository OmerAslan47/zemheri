"""blender -b --factory-startup --python run.py -- [prop names]   (no names = all)"""
import sys, os, glob, time, traceback, importlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib

for f in sorted(glob.glob(HERE + "/props_*.py")):
    importlib.import_module(os.path.basename(f)[:-3])

names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for n in names or list(lib.PROPS):
    t = time.time()
    try:
        lib.reset()
        lib.BAKE.clear()
        lib.SPECIAL.clear()
        lib.PROPS[n]()
        print("DONE", n, round(time.time() - t), "s", flush=True)
    except Exception:
        print("FAILED", n)
        traceback.print_exc()
