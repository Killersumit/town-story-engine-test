"""Rescue a full-disk Kaggle render session without re-rendering completed segments.

Frees disk space (duplicate frames/, Cargo build caches, other clips' segs/frames) while
preserving *.mp4 outputs and tse-rs, losslessly compresses saved segment PNGs, ensures
blender_render.py uses compressed PNGs, resumes/encodes the final MP4, and copies it to
/kaggle/working/<clip>_final.mp4.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import glob
import os
import shutil
import subprocess
import sys

from PIL import Image


def free_gb(path):
    return shutil.disk_usage(path).free / (1024 ** 3)


def clean_temp(proj, clip, out_dir="/kaggle/working", clean_old_videos=True):
    clips_dir = os.path.join(proj, "bounce", "clips")
    targets = [
        os.path.join(clips_dir, clip, "frames"),
        os.path.join(clips_dir, clip, "silent.mp4"),
        os.path.join(proj, "rust_engine", "target", "release", "deps"),
        os.path.join(proj, "rust_engine", "target", "release", "build"),
        os.path.join(proj, "rust_engine", "target", "release", "incremental"),
        os.path.expanduser("~/.cargo"),
        os.path.expanduser("~/.rustup"),
    ]
    if os.path.isdir(clips_dir):
        for other in sorted(os.listdir(clips_dir)):
            if other == clip:
                continue
            targets.append(os.path.join(clips_dir, other, "segs"))
            targets.append(os.path.join(clips_dir, other, "frames"))
            targets.append(os.path.join(clips_dir, other, "silent.mp4"))
            if clean_old_videos:
                targets.append(os.path.join(clips_dir, other, "out.mp4"))
    if clean_old_videos and os.path.isdir(out_dir):
        for mp4 in glob.glob(os.path.join(out_dir, "*.mp4")):
            if os.path.basename(mp4).startswith(clip + "_"):
                continue
            targets.append(mp4)

    for p in targets:
        if os.path.isdir(p):
            shutil.rmtree(p, ignore_errors=True)
        elif os.path.isfile(p):
            os.remove(p)


def _recompress_png(path):
    before = os.path.getsize(path)
    tmp = path + ".tmp.png"
    with Image.open(path) as im:
        im.save(tmp, "PNG", compress_level=1)
    os.replace(tmp, path)
    return before - os.path.getsize(path)


def compress_seg_pngs(proj, clip, workers=4):
    pattern = os.path.join(proj, "bounce", "clips", clip, "segs", "*", "frames", "*.png")
    pngs = sorted(glob.glob(pattern))
    if not pngs:
        print("No segment PNGs found matching:", pattern)
        return 0
    saved = 0
    with ThreadPoolExecutor(max(1, workers)) as ex:
        for diff in ex.map(_recompress_png, pngs):
            saved += diff
    print(f"Losslessly compressed {len(pngs)} PNGs (saved {saved / (1024 ** 3):.2f} GB)")
    return len(pngs)


def patch_blender_compression(proj):
    br = os.path.join(proj, "bounce", "render", "blender_render.py")
    if not os.path.isfile(br):
        return
    txt = open(br, encoding="utf8").read()
    if "image_settings.compression = 0" in txt:
        txt = txt.replace("image_settings.compression = 0", "image_settings.compression = 15")
        open(br, "w", encoding="utf8").write(txt)
        print("Updated blender_render.py PNG compression -> 15")


def rescue(proj="/kaggle/working/town-story-engine", clip="lighthouse_keeper", out_dir="/kaggle/working", jobs=2, dry_run=False, clean_old_videos=True):
    print(f"Free disk before cleanup: {free_gb(proj):.2f} GB")
    clean_temp(proj, clip, out_dir=out_dir, clean_old_videos=clean_old_videos)
    print(f"Free disk after cleanup : {free_gb(proj):.2f} GB")

    compress_seg_pngs(proj, clip)
    patch_blender_compression(proj)
    print(f"Free disk after PNG zip : {free_gb(proj):.2f} GB")

    if dry_run:
        return None

    env = dict(os.environ)
    env.setdefault("USE_CYCLES_GPU", "1")
    env.setdefault("CYCLES_FAST_GI", "1")
    env.setdefault("TSE_CLEAN_AFTER_OUT", "1")
    env.setdefault("BLENDER_THREADS", "2")
    for k in ("__EGL_VENDOR_LIBRARY_FILENAMES", "GBM_BACKEND", "__GLX_VENDOR_LIBRARY_NAME", "VK_ICD_FILENAMES"):
        env.pop(k, None)

    subprocess.run(
        [sys.executable, "make_video.py", "final", clip, "--resume", "--jobs", str(jobs)],
        cwd=proj,
        env=env,
        check=True,
    )

    src_mp4 = os.path.join(proj, "bounce", "clips", clip, "out.mp4")
    dst_mp4 = os.path.join(out_dir, f"{clip}_final.mp4")
    shutil.copy2(src_mp4, dst_mp4)
    shutil.rmtree(os.path.join(proj, "bounce", "clips", clip, "frames"), ignore_errors=True)
    print(f"SAVED FINAL VIDEO: {dst_mp4} ({os.path.getsize(dst_mp4) / (1024 ** 2):.1f} MB)")
    if shutil.which("ffprobe"):
        subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "stream=codec_type,width,height,codec_name",
                "-show_entries", "format=duration,size",
                "-of", "default=noprint_wrappers=1", dst_mp4,
            ],
            check=False,
        )
    return dst_mp4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proj", default="/kaggle/working/town-story-engine")
    ap.add_argument("--clip", default="lighthouse_keeper")
    ap.add_argument("--out-dir", default="/kaggle/working")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--keep-old-videos", action="store_true")
    a, _ = ap.parse_known_args()
    rescue(a.proj, a.clip, a.out_dir, a.jobs, a.dry_run, clean_old_videos=not a.keep_old_videos)


if __name__ == "__main__":
    main()
