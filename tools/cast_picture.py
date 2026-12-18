"""A picture of your characters, so you can pick who is in a video.

    python tools/cast_picture.py              every character  -> cast_lineup.png (in the main folder)
    python tools/cast_picture.py sam mia      just these       -> cast_lineup.png
"""
import glob
import os
import shutil
import subprocess
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BATCH = 20
COLS = 10
RES = 2600

names = [n.lower() for n in sys.argv[1:]]
if not names:
    names = sorted(
        os.path.basename(os.path.dirname(p))
        for p in glob.glob(os.path.join(ROOT, "assets", "avatars_classic", "*", "avatar.json"))
    )

dst = os.path.join(ROOT, "cast_lineup.png")
thumb_py = os.path.join(ROOT, "bounce", "tools", "thumb.py")

if len(names) <= BATCH:
    cmd = [sys.executable, thumb_py, "lineup", "--res", str(RES), "--cols", str(COLS), "--only", ",".join(names)]
    subprocess.run(cmd, check=True)
    shutil.copy(os.path.join(ROOT, "bounce", "out", "thumbs", "lineup.png"), dst)
else:
    # Render in sequential 20-character Blender chunks so low-RAM machines (~3 GiB) never OOM
    strips = []
    for idx in range(0, len(names), BATCH):
        chunk = names[idx:idx + BATCH]
        out_dir = os.path.join(ROOT, "bounce", "out", "thumbs", f"_batch_{idx // BATCH}")
        cmd = [
            sys.executable, thumb_py, "lineup",
            "--res", str(RES), "--cols", str(COLS), "--samples", "12",
            "--only", ",".join(chunk), "--out", out_dir,
        ]
        subprocess.run(cmd, check=True)
        strips.append(Image.open(os.path.join(out_dir, "lineup.png")).convert("RGB"))
    w = max(im.width for im in strips)
    total_h = sum(im.height for im in strips)
    canvas = Image.new("RGB", (w, total_h), strips[0].getpixel((0, 0)))
    y = 0
    for im in strips:
        canvas.paste(im, (0, y))
        y += im.height
    canvas.save(dst)
    for idx in range(0, len(names), BATCH):
        shutil.rmtree(os.path.join(ROOT, "bounce", "out", "thumbs", f"_batch_{idx // BATCH}"), ignore_errors=True)

try:
    Image.open(dst).convert("RGB").save(os.path.join(ROOT, "assets", "cast_lineup.jpg"), quality=88)
except Exception as e:
    print("warn cast_lineup.jpg:", e)
print("picture saved ->", dst, f"({len(names)} characters)")
