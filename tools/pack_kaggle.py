"""Create compact Kaggle packages so you never re-upload 350 MB+ every time.

1. Upload heavy read-only static assets ONCE:
       python tools/pack_kaggle.py --assets
   -> dist/town_story_assets.zip  (assets/, assets_ext/public/, avatars/, avatars_classic/ — NO cache/renders)

2. Upload ONLY tiny code + 1 story whenever you add a story or edit scripts (~1-15 MB):
       python tools/pack_kaggle.py --patch lighthouse_keeper
   -> dist/town_story_patch_lighthouse_keeper.zip
   (Or omit the clip name for code-only < 1 MB: `python tools/pack_kaggle.py --patch`)

3. Single-archive fallback (excludes cache, segment renders, dist, target):
       python tools/pack_kaggle.py --all --clip lighthouse_keeper
   -> dist/town_story_kaggle.zip
"""
import argparse
import os
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")

SKIP_DIRS = {"__pycache__", ".git", ".venv", "dist", "target", "node_modules", ".pytest_cache"}
SKIP_SUFFIXES = (".pyc", ".pyo", ".log", ".tmp")

ASSET_ROOTS = [
    "assets/avatars_classic",
    "assets/sfx",
    "assets/models",
    "assets/textures",
    "assets/anims",
    "assets/fonts",
    "assets/generated",
    "assets/cast_lineup.jpg",
    "assets_ext/public",
    "avatars",
    "avatars_classic",
]

CODE_ROOTS = [
    "make_video.py",
    "build_avatar.py",
    "new_character.py",
    "setup_check.py",
    "kaggle_patch.py",
    "kaggle_rescue.py",
    "settings.py",
    "settings.example.json",
    "keys.example.env",
    "requirements.txt",
    "README.md",
    "CHARACTERS.md",
    "bounce/run.py",
    "bounce/core",
    "bounce/moves",
    "bounce/camera",
    "bounce/render",
    "bounce/tools",
    "bounce/scenes",
    "blender",
    "rbx",
    "audio_tools",
    "tools",
    "avatars",
    "avatars_classic",
    "rust_engine/Cargo.toml",
    "rust_engine/Cargo.lock",
    "rust_engine/src",
]

CLIP_SKIP_DIRS = {"segs", "frames"}
CLIP_SKIP_FILES = {"out.mp4", "silent.mp4", "mix.wav", "final_audio.wav"}


def _iter_path(rel_path, skip_dirs=SKIP_DIRS, skip_files=()):
    full = os.path.join(ROOT, rel_path)
    if not os.path.exists(full):
        return
    if os.path.isfile(full):
        yield full, rel_path.replace("\\", "/")
        return
    for dirpath, dirnames, filenames in os.walk(full):
        dirnames[:] = sorted(d for d in dirnames if d not in skip_dirs)
        for fn in sorted(filenames):
            if fn in skip_files or fn.endswith(SKIP_SUFFIXES):
                continue
            fp = os.path.join(dirpath, fn)
            arc = os.path.relpath(fp, ROOT).replace("\\", "/")
            yield fp, arc


def _write_zip(out_path, items):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    seen = set()
    kept = []
    for fp, arc in items:
        if arc not in seen:
            seen.add(arc)
            kept.append((fp, arc))
    total_raw = sum(os.path.getsize(fp) for fp, _ in kept)
    t0 = time.time()
    tmp = out_path + ".tmp"
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fp, arc in kept:
            zf.write(fp, arc)
    os.replace(tmp, out_path)
    comp = os.path.getsize(out_path)
    print(
        f"Wrote {out_path} ({len(kept)} files, raw {total_raw / 1048576:.1f} MB -> zip {comp / 1048576:.1f} MB in {time.time() - t0:.1f}s)"
    )


def _collect_clip(clip_name):
    rel = os.path.join("bounce", "clips", clip_name)
    full = os.path.join(ROOT, rel)
    if not os.path.isdir(full):
        raise SystemExit(f"Clip not found: {full}")
    items = []
    for fp, arc in _iter_path(rel, skip_dirs=SKIP_DIRS | CLIP_SKIP_DIRS, skip_files=CLIP_SKIP_FILES):
        if os.path.basename(fp).startswith("sheet_") and fp.endswith(".jpg"):
            continue
        items.append((fp, arc))
    return items


def main():
    ap = argparse.ArgumentParser(description="Build slim Kaggle asset/patch archives.")
    ap.add_argument("--assets", action="store_true", help="Build dist/town_story_assets.zip (upload once)")
    ap.add_argument("--patch", nargs="?", const="", default=None, metavar="CLIP",
                    help="Build tiny dist/town_story_patch[_CLIP].zip (code + optional single clip)")
    ap.add_argument("--all", action="store_true", help="Build combined slim dist/town_story_kaggle.zip")
    ap.add_argument("--clip", action="append", default=[], help="Clip(s) to include in --all mode (default: none)")
    a = ap.parse_args()

    if not (a.assets or a.patch is not None or a.all):
        a.assets = True

    if a.assets:
        items = []
        for r in ASSET_ROOTS:
            items.extend(_iter_path(r))
        _write_zip(os.path.join(DIST, "town_story_assets.zip"), items)

    if a.patch is not None:
        items = []
        for r in CODE_ROOTS:
            items.extend(_iter_path(r))
        suffix = f"_{a.patch}" if a.patch else ""
        if a.patch:
            items.extend(_collect_clip(a.patch))
        _write_zip(os.path.join(DIST, f"town_story_patch{suffix}.zip"), items)

    if a.all:
        items = []
        for r in ASSET_ROOTS + CODE_ROOTS:
            items.extend(_iter_path(r))
        for c in a.clip:
            items.extend(_collect_clip(c))
        _write_zip(os.path.join(DIST, "town_story_kaggle.zip"), items)


if __name__ == "__main__":
    main()
