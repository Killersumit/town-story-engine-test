"""Diagnose why make_video.py failed on Kaggle (works both as a pasted Jupyter cell and CLI script)."""
import os
import subprocess
import sys

ROOT = "/kaggle/working/town-story-engine"
if not os.path.isdir(ROOT):
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in globals() else os.getcwd()
os.chdir(ROOT)

clip = "lantern_keeper"
for arg in sys.argv[1:]:
    if not arg.startswith("-") and not arg.endswith(".json"):
        clip = arg
        break

checks = (
    "assets/avatars_classic/hero_keeper/avatar.json",
    "assets/avatars_classic/wick/avatar.json",
    "assets/avatars_classic/high_priestess/avatar.json",
    "assets/textures/pbr/cobblestone/diffuse.jpg",
    "assets_ext/public/medieval/boots_lowpoly/Boots.glb",
)
for p in checks:
    print(f"{p} -> {'OK' if os.path.exists(p) else 'MISSING'}")

r = subprocess.run(
    [sys.executable, "bounce/tools/story_render.py", f"bounce/clips/{clip}",
     "--res", "360x640", "--samples", "4", "--segs", "0"],
    capture_output=True, text=True,
)
print("=== RETURN CODE:", r.returncode, "===")
print((r.stdout + "\n" + r.stderr)[-2500:])
