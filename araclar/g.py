"""Godot calistirici: python g.py test|foto|import <ad> [sure] [ek argumanlar]. Betik hatasinda hemen durur."""
import subprocess, sys, glob, re, time, threading, os
EXE = glob.glob(os.path.expanduser("~/AppData/Local/Microsoft/WinGet/Packages/GodotEngine*/Godot_v4.8-stable_win64_console.exe").replace("\\", "/"))[0]
P = os.path.expanduser("~/Desktop/Oyun/proje").replace("\\", "/")
kip, ad = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""
sure = float(sys.argv[3]) if len(sys.argv) > 3 else 60; ek = sys.argv[4:]
if kip == "import": k = [EXE, "--headless", "--path", P, "--import"]
elif kip == "test": k = [EXE, "--headless", "--fixed-fps", "60", "--path", P, "--", f"--test={ad}", *ek]
else: k = [EXE, "--path", P, "--resolution", os.environ.get("COZ", "1280x720"), "--windowed", "--", "--pencere", f"--test={ad}", *ek]
b = time.time(); pr = subprocess.Popen(k, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
SUS = re.compile(r"GDScript backtrace|^\s+\[\d+\] |^\s+at: _load|parse_variant|^\s*$|DONE|\[90m|^\x1b\[0m|^Godot Engine|^Vulkan|^OpenGL|^D3D12|Unreferenced static|string_name.cpp|leaked at exit|PagedAllocator|paged_allocator|Thread object|wait_to_finish|core/os/thread")
bitir = {"t": None}; n = 0
def nobet():
    while pr.poll() is None:
        time.sleep(.2)
        if time.time() - b > sure or (bitir["t"] and time.time() > bitir["t"]): pr.kill(); print(f"[g] durduruldu {time.time()-b:.0f}s"); return
threading.Thread(target=nobet, daemon=True).start(); gor = {}
for s in pr.stdout:
    s = s.rstrip()
    if SUS.search(s): continue
    if kip == "import" and not re.search(r"ERROR|Error|at:", s): continue
    gor[s] = gor.get(s, 0) + 1
    if gor[s] > 3: continue
    n += 1
    if n < int(os.environ.get("SATIR", 90)): print(s)
    if re.search(r"Parse Error|Compile Error|Failed to load script", s) and not bitir["t"]: bitir["t"] = time.time() + 1.5
pr.wait(); print(f"[g] cikis={pr.returncode} {time.time()-b:.0f}s")
