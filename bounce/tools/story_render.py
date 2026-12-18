"""Render a segmented story clip end to end.

    python bounce/tools/story_render.py <clip_dir> [--res 540x960] [--samples 12] [--quality preview|final]
                                        [--segs 0,3,5] [--only-post]

<clip_dir>/story.py defines SEGMENTS and build(index); timings.json holds word times; audio/vo.wav the voice.
Steps: each segment -> run.py (frames in <clip>/segs/<i>/frames) -> joined into <clip>/frames (absolute numbering)
-> word captions (1-2 words, just below the middle) -> sfx.json from the segments' "sfx" effects + impacts
-> audio mix (audio_tools/mix.py) -> <clip>/out.mp4.
"""
import argparse
import glob
import importlib.util
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
ROOT = os.path.dirname(B)
sys.path.insert(0, HERE)
import post  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("clip")
ap.add_argument("--res", default="540x960")
ap.add_argument("--samples", type=int, default=12)
ap.add_argument("--quality", default=None)
ap.add_argument("--segs", default=None)
ap.add_argument("--only-post", action="store_true")
ap.add_argument("--ambience", action="store_true", help="add per-set ambience beds (off by default: user 2026-11-18)")
ap.add_argument("--jobs", type=int, default=3, help="segments rendered at the same time")
ap.add_argument("--grade", default="vivid", help="colour grade preset from grade.py, or none")
ap.add_argument("--music-db", default="21", help="music bed level under the voice, dB")
ap.add_argument("--resume", action="store_true", help="skip segments whose segs/<i>/frames already has all frames")
ap.add_argument("--blur", default=None, help="motion blur shutter forwarded to run.py")
ap.add_argument("--dof", default=None, help="depth-of-field f-stop forwarded to run.py (<0 = off)")
ap.add_argument("--fast", action="store_true", help="fast 360x640 4-sample preview with blur=0 and dof=-1")
args = ap.parse_args()
if args.fast:
    args.res = "360x640"
    args.samples = 4
    args.blur = "0"
    args.dof = "-1"
clip = os.path.abspath(args.clip)


def _frame_files(d):
    return sorted(f for ext in ("*.png", "*.jpg", "*.jpeg") for f in glob.glob(os.path.join(d, ext)))


def _find_tse_rs():
    if os.environ.get("NO_RUST") == "1":
        return None
    env_bin = os.environ.get("TSE_RS")
    if env_bin and os.path.isfile(env_bin):
        return env_bin
    exe_name = "tse-rs.exe" if sys.platform == "win32" else "tse-rs"
    cand = os.path.join(ROOT, "rust_engine", "target", "release", exe_name)
    return cand if os.path.isfile(cand) else None

spec = importlib.util.spec_from_file_location("story", os.path.join(clip, "story.py"))
story = importlib.util.module_from_spec(spec)
spec.loader.exec_module(story)
FPS = story.FPS
segs = list(range(len(story.SEGMENTS))) if not args.segs else [int(s) for s in args.segs.split(",")]

# ------------------------------------------------------------------ 1. render segments
if not args.only_post:
    from concurrent.futures import ThreadPoolExecutor
    import queue

    ngpus = int(os.environ.get("KAGGLE_GPUS", "0") or "0")
    njobs = max(1, args.jobs)
    gpu_q = queue.Queue()
    for w in range(njobs):
        gpu_q.put(str(w % ngpus) if ngpus > 1 else None)

    def render_seg(i):
        g = gpu_q.get()
        try:
            out = os.path.join(clip, "segs", str(i))
            if args.resume:
                _, t0, t1, *_ = story.SEGMENTS[i]
                f0, f1 = story.frames_of(t0, t1)
                expected = f1 - f0
                bake_path = os.path.join(out, "bake.json")
                existing = _frame_files(os.path.join(out, "frames"))
                if os.path.exists(bake_path) and len(existing) == expected:
                    print("segment %d %s skipped (resume: %d/%d frames)" % (i, story.SEGMENTS[i][0], len(existing), expected),
                          flush=True)
                    return True
            cmd = [sys.executable, os.path.join(B, "run.py"), os.path.join(clip, "story.py"), "--fps", str(FPS),
                   "--res", args.res, "--samples", str(args.samples), "--sheet-only", "--out", out]
            if args.quality:
                cmd += ["--quality", args.quality]
            if args.blur is not None:
                cmd += ["--blur", str(args.blur)]
            if args.dof is not None:
                cmd += ["--dof", str(args.dof)]
            env = dict(os.environ, SEG=str(i))
            if g is not None:
                env["CUDA_VISIBLE_DEVICES"] = g
                env["EGL_DEVICE_ID"] = g
            r = subprocess.run(cmd, env=env, capture_output=True, text=True)
            ok = "done ->" in r.stdout
            tag = f" [gpu {g}]" if g is not None else ""
            print("segment %d %s%s %s" % (i, story.SEGMENTS[i][0], tag, "ok" if ok else "FAILED"), flush=True)
            if not ok:
                print(r.stdout[-2000:], r.stderr[-2000:], flush=True)
            return ok
        finally:
            gpu_q.put(g)

    with ThreadPoolExecutor(njobs) as ex:
        results = list(ex.map(render_seg, segs))
    if not all(results):
        sys.exit(1)

# ------------------------------------------------------------------ 2. join frames + metadata + captions
fdir = os.path.join(clip, "frames")
os.makedirs(fdir, exist_ok=True)
for f in _frame_files(fdir):
    os.remove(f)

segs_meta, pairs = [], []
for i, (name, t0, t1, set_name, fn) in enumerate(story.SEGMENTS):
    segs_meta.append({"i": i, "t0": t0, "t1": t1, "set": set_name})
    f0, f1 = story.frames_of(t0, t1)
    src = _frame_files(os.path.join(clip, "segs", str(i), "frames"))
    if len(src) != f1 - f0:
        print("segment %d has %d frames, expected %d" % (i, len(src), f1 - f0))
    for k, s in enumerate(src[: f1 - f0]):
        ext = os.path.splitext(s)[1].lower() or ".png"
        pairs.append([s, os.path.join(fdir, "%04d%s" % (f0 + k + 1, ext))])
with open(os.path.join(clip, "segs_meta.json"), "w", encoding="utf8") as fp:
    json.dump(segs_meta, fp)

tm = json.load(open(os.path.join(clip, "timings.json"), encoding="utf8"))
words, times = tm["words"], tm["times"]
cp = os.path.join(clip, "captions.json")       # a dub (tools/dub.py): staging keeps the source words, captions
if os.path.exists(cp):                         # show the spoken language
    c = json.load(open(cp, encoding="utf8"))
    words, times = c["words"], c["times"]
caps = []
for k, w in enumerate(words):
    t0 = times[k][0]
    t1 = times[k + 1][0] if k + 1 < len(words) else tm["duration"]
    text = w.strip('".,!?;:¿¡').lower()
    if text:
        caps.append([t0, t1, text, "word"])

tse_rs = _find_tse_rs()
if tse_rs:
    pairs_path = os.path.join(clip, "_pairs.json")
    caps_path = os.path.join(clip, "_caps.json")
    with open(pairs_path, "w", encoding="utf8") as fp:
        json.dump(pairs, fp)
    with open(caps_path, "w", encoding="utf8") as fp:
        json.dump(dict(fps=FPS, captions=caps, effects=[]), fp)
    try:
        subprocess.run([tse_rs, "foley", clip, "--core-dir", os.path.join(B, "core")], check=True)
        if not args.ambience:
            with open(os.path.join(clip, "amb.json"), "w", encoding="utf8") as fp:
                fp.write("[]")
        post_cmd = [
            tse_rs, "post-clip", clip,
            "--grade", args.grade,
            "--fps", str(FPS),
            "--fonts", os.path.join(ROOT, "assets", "fonts"),
            "--pairs-json", pairs_path,
            "--caps-json", caps_path,
        ]
        if args.grade == "none":
            post_cmd.append("--skip-grade")
        subprocess.run(post_cmd, check=True)
        subprocess.run([
            tse_rs, "mix", clip,
            "--seconds", "%.3f" % tm["duration"],
            "--sfx-dir", os.path.join(ROOT, "assets", "sfx"),
            "--music-db", str(args.music_db),
        ], check=True)
    finally:
        for tmp in (pairs_path, caps_path):
            if os.path.exists(tmp):
                os.remove(tmp)
else:
    import foley  # noqa: E402
    sfx, amb = [], []
    prev_set = None
    for i, (name, t0, t1, set_name, fn) in enumerate(story.SEGMENTS):
        f0, _f1 = story.frames_of(t0, t1)
        bake = json.load(open(os.path.join(clip, "segs", str(i), "bake.json")))
        base = f0 / FPS
        fx, bed = foley.segment(bake, base, set_name, prev_set)
        sfx += fx
        if bed and args.ambience:          # ambience beds read as hiss/noise to the user: off unless asked for
            amb.append(bed)
        prev_set = set_name
        for e in bake.get("effects", []):
            if e["kind"] == "sfx":
                sfx.append([round(base + e["t"], 3), e["name"], e.get("gain", 1.0), e.get("dur")])
    if args.grade != "none":
        import grade
        grade.grade_files(pairs, args.grade)
    else:
        for s, d in pairs:
            shutil.copyfile(s, d)
    sfx.sort(key=lambda e: e[0])
    json.dump(sfx, open(os.path.join(clip, "sfx.json"), "w"))
    json.dump(amb, open(os.path.join(clip, "amb.json"), "w"))

    # ------------------------------------------------------------------ 3. word captions (one word at a time, lowercase)
    data = dict(fps=FPS, captions=caps, effects=[])
    post.captions(fdir, data)

    # ------------------------------------------------------------------ 4. audio + encode
    subprocess.run([sys.executable, os.path.join(ROOT, "audio_tools", "mix.py"), "%.3f" % tm["duration"]], cwd=clip,
                   check=True, env=dict(os.environ, MUSIC_DB=args.music_db))
    post.sheet(fdir, clip, FPS, per=FPS * 3, cols=8, w=120)

silent = os.path.join(clip, "silent.mp4")
post.encode(fdir, silent, FPS)
out = os.path.join(clip, "out.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", os.path.join(clip, "audio", "final_audio.wav"),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
if os.environ.get("TSE_CLEAN_AFTER_OUT") == "1":
    shutil.rmtree(fdir, ignore_errors=True)
    if os.path.isfile(silent):
        os.remove(silent)
print("done ->", out)
