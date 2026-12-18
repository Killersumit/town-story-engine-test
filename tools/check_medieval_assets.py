"""Verify CC0 medieval PBR textures, GLTF/GLB geometry/buffers/images, and license registry without launching Blender."""
import json
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PBR_DIR = os.path.join(ROOT, "assets", "textures", "pbr")
MEDIEVAL_DIR = os.path.join(ROOT, "assets_ext", "public", "medieval")
LICENSE_DOC = os.path.join(ROOT, "assets_ext", "LICENSES_MEDIEVAL.md")


def _is_valid_image_header(path):
    with open(path, "rb") as f:
        hdr = f.read(12)
    return hdr.startswith(b"\xff\xd8\xff") or hdr.startswith(b"\x89PNG\r\n\x1a\n")


def check_pbr_textures():
    """Verify each PBR texture directory has non-empty diffuse/rough/nor_gl JPGs and LICENSE.txt."""
    if not os.path.isdir(PBR_DIR):
        return [f"Missing PBR directory: {PBR_DIR}"], 0
    errors = []
    count = 0
    for kind in sorted(os.listdir(PBR_DIR)):
        d = os.path.join(PBR_DIR, kind)
        if not os.path.isdir(d):
            continue
        count += 1
        for fn in ("diffuse.jpg", "rough.jpg", "nor_gl.jpg"):
            fp = os.path.join(d, fn)
            if not os.path.isfile(fp) or os.path.getsize(fp) == 0:
                errors.append(f"PBR {kind}: missing or empty {fn}")
            elif not _is_valid_image_header(fp):
                errors.append(f"PBR {kind}: invalid image header for {fn}")
        lic = os.path.join(d, "LICENSE.txt")
        if not os.path.isfile(lic) or os.path.getsize(lic) == 0:
            errors.append(f"PBR {kind}: missing LICENSE.txt")
        else:
            txt = open(lic, encoding="utf-8").read()
            if '"license": "CC0"' not in txt or "polyhaven.com/a/" not in txt:
                errors.append(f"PBR {kind}: LICENSE.txt missing CC0 or Poly Haven URL")
    return errors, count


def check_gltf_file(path):
    """Parse a .gltf JSON and verify meshes, buffers (.bin), and external image URIs."""
    errors = []
    base = os.path.dirname(path)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    meshes = data.get("meshes", [])
    if not meshes:
        errors.append(f"{path}: 0 meshes")

    buffers = data.get("buffers", [])
    if not buffers:
        errors.append(f"{path}: 0 buffers")
    for buf in buffers:
        uri = buf.get("uri")
        if not uri:
            errors.append(f"{path}: buffer missing uri")
            continue
        if uri.startswith("data:"):
            continue
        bp = os.path.normpath(os.path.join(base, uri))
        if not os.path.isfile(bp) or os.path.getsize(bp) == 0:
            errors.append(f"{path}: missing/empty buffer {uri}")
        elif "byteLength" in buf and os.path.getsize(bp) < buf["byteLength"]:
            errors.append(f"{path}: truncated buffer {uri} ({os.path.getsize(bp)} < {buf['byteLength']})")

    images = data.get("images", [])
    for img in images:
        uri = img.get("uri")
        if not uri:
            if "bufferView" in img:
                continue
            errors.append(f"{path}: image missing uri/bufferView")
            continue
        if uri.startswith("data:"):
            continue
        ip = os.path.normpath(os.path.join(base, uri))
        if not os.path.isfile(ip) or os.path.getsize(ip) == 0:
            errors.append(f"{path}: missing/empty image {uri}")
        elif not _is_valid_image_header(ip):
            errors.append(f"{path}: invalid image header {uri}")

    return errors, len(meshes), len(buffers), len(images)


def check_glb_file(path):
    """Parse a .glb binary header + JSON chunk and verify meshes and any external image URIs."""
    errors = []
    base = os.path.dirname(path)
    with open(path, "rb") as f:
        raw = f.read()
    if len(raw) < 20:
        return [f"{path}: file too small ({len(raw)} bytes)"], 0, 0
    magic, version, length = struct.unpack_from("<III", raw, 0)
    if magic != 0x46546C67 or version != 2:
        return [f"{path}: invalid GLB header magic/version"], 0, 0
    if len(raw) != length:
        return [f"{path}: truncated GLB ({len(raw)} != {length})"], 0, 0
    clen, ctype = struct.unpack_from("<II", raw, 12)
    if ctype != 0x4E4F534A:
        return [f"{path}: first chunk is not JSON"], 0, 0
    data = json.loads(raw[20:20 + clen].decode("utf-8"))

    meshes = data.get("meshes", [])
    if not meshes:
        errors.append(f"{path}: 0 meshes")

    images = data.get("images", [])
    for img in images:
        uri = img.get("uri")
        if not uri:
            if "bufferView" in img and img["bufferView"] < len(data.get("bufferViews", [])):
                continue
            errors.append(f"{path}: image missing uri/valid bufferView")
            continue
        ip = os.path.normpath(os.path.join(base, uri))
        if not os.path.isfile(ip) or os.path.getsize(ip) == 0:
            errors.append(f"{path}: missing/empty external image {uri}")
        elif not _is_valid_image_header(ip):
            errors.append(f"{path}: invalid image header {uri}")

    return errors, len(meshes), len(images)


def _check_license_coverage(pbr_kinds, gltf_files, glb_files):
    """Ensure every newly added asset is documented in assets_ext/LICENSES_MEDIEVAL.md or PUBLIC_ASSETS.md."""
    errors = []
    if not os.path.isfile(LICENSE_DOC) or os.path.getsize(LICENSE_DOC) == 0:
        return [f"Missing license registry: {LICENSE_DOC}"]
    lic_txt = open(LICENSE_DOC, encoding="utf-8").read()
    pub_path = os.path.join(ROOT, "assets_ext", "PUBLIC_ASSETS.md")
    pub_txt = open(pub_path, encoding="utf-8").read() if os.path.isfile(pub_path) else ""
    if "CC0" not in lic_txt:
        errors.append(f"{LICENSE_DOC}: missing CC0 marker")
    for kind in pbr_kinds:
        if f"`{kind}`" not in lic_txt:
            errors.append(f"{LICENSE_DOC}: missing PBR kind '{kind}'")
    for fp in gltf_files + glb_files:
        rel_public = os.path.relpath(fp, os.path.join(ROOT, "assets_ext"))
        rel_root = os.path.relpath(fp, ROOT)
        if rel_public not in pub_txt and rel_root not in lic_txt:
            errors.append(f"{LICENSE_DOC}: missing entry for {rel_root}")
    return errors


def main():
    all_errors = []

    pbr_errs, pbr_cnt = check_pbr_textures()
    all_errors.extend(pbr_errs)
    pbr_kinds = sorted(
        k for k in os.listdir(PBR_DIR) if os.path.isdir(os.path.join(PBR_DIR, k))
    ) if os.path.isdir(PBR_DIR) else []
    print(f"PBR sets checked: {pbr_cnt}, errors: {len(pbr_errs)}")

    gltf_files = []
    glb_files = []
    for dp, _, fns in os.walk(MEDIEVAL_DIR):
        for fn in sorted(fns):
            fp = os.path.join(dp, fn)
            if fn.endswith(".gltf"):
                gltf_files.append(fp)
            elif fn.endswith(".glb"):
                glb_files.append(fp)

    gltf_errs = []
    for fp in sorted(gltf_files):
        errs, m, b, im = check_gltf_file(fp)
        gltf_errs.extend(errs)
        rel = os.path.relpath(fp, ROOT)
        status = "OK" if not errs else f"FAIL ({len(errs)})"
        print(f"  [GLTF] {rel:68s} meshes={m:2d} bufs={b} imgs={im:2d} -> {status}")
    all_errors.extend(gltf_errs)

    glb_errs = []
    for fp in sorted(glb_files):
        errs, m, im = check_glb_file(fp)
        glb_errs.extend(errs)
        rel = os.path.relpath(fp, ROOT)
        status = "OK" if not errs else f"FAIL ({len(errs)})"
        print(f"  [GLB]  {rel:68s} meshes={m:2d} imgs={im:2d} -> {status}")
    all_errors.extend(glb_errs)

    lic_errs = _check_license_coverage(pbr_kinds, gltf_files, glb_files)
    all_errors.extend(lic_errs)

    print(
        f"\nSummary: {pbr_cnt} PBR sets, {len(gltf_files)} GLTFs, {len(glb_files)} GLBs | total errors: {len(all_errors)}"
    )
    if all_errors:
        for e in all_errors:
            print("ERROR:", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
