## 0. Bottom line

**Do not spend more time trying to unlock hardware EEVEE on the Kaggle container.** The Kaggle container is launched compute-only; `NVIDIA_DRIVER_CAPABILITIES` defaults to `utility,compute`, and the `graphics` capability is what injects the OpenGL/EGL/Vulkan ICDs and NVIDIA GLVND vendor libraries into the container. That is a container-runtime mount decision, not a user-space package problem. Recent Kaggle probes show that even installing a matching `libnvidia-gl-*` package does **not** produce a working NVIDIA Vulkan device: it places `nvidia_icd.json`, but `vulkaninfo` then enumerates zero devices because the distro ICD does not match the injected driver. EEVEE is also officially documented as not supporting headless systems without a display manager.

**The production path is: Cycles GPU on 2×T4 + low samples + GPU OIDN + persistent data + 24 fps render + RIFE 2× + CPU compositor + per-beat disk streaming.** That is the only path with a realistic chance of hitting the 10–15 minute target without changing the Kaggle container launch configuration.

---

## 1. Executive verdict table

All times below are for **1080×1920, stylized scene <100K triangles, 1K textures**, and are **engineering estimates that must be calibrated with the probe in §3.1**. The current measured baseline is 2,000–2,700 frames in 45–60 min, i.e. **0.67–0.89 fps aggregate**.

| Path | Hardware EEVEE | Realistic speed | Time for 2,400 frames @30 fps | Verdict |
|---|---|---:|---:|---|
| **EEVEE hardware, Kaggle fixed container** | ❌ Not available | 0 fps GPU | N/A | **Do not use.** No graphics capability, no NVIDIA Vulkan/EGL ICD, EEVEE headless unsupported |
| **EEVEE software via Xvfb + llvmpipe/lavapipe** | ⚠️ Possible | ~0.05–0.3 fps | 2–13 hours | **Do not use.** Slower than Cycles GPU and unstable |
| **Cycles 2×T4, current-style settings** | — | 0.7–0.9 fps | 45–60 min | Baseline |
| **Cycles 2×T4 optimized, 30 fps, single process, no RIFE** | — | 2–3.5 fps | 11–20 min | Good, but target is tight |
| **Cycles 2×T4, 24 fps render → RIFE 2× → 48 fps, two pinned workers** | — | 1.6–2.4 render fps + RIFE | **7–13 min total** | **Recommended** |
| **Cycles 2×T4, 30 fps render → RIFE 2× → 60 fps, two pinned workers** | — | 2–3.5 render fps + RIFE | 12–20 min | Better motion, no frame-count saving |
| **Cycles with physical DOF + multi-step motion blur** | — | 0.8–1.5 fps | 27–50 min | Avoid; replace with post DOF and RIFE |

**Key correction:** on Kaggle, the **GPU compositor is not a reliable option**. The Blender compositor’s GPU device needs a graphics context; a compute-only headless container without an OpenGL/Vulkan ICD cannot start it reliably. Set `scene.render.compositor_device = "CPU"` and benchmark the Defocus/Glare cost.

---

## 2. Part 1 — Why EEVEE is structurally blocked on Kaggle

### 2.1 The driver-capability gate

NVIDIA Container Toolkit:

- default capability set is `utility,compute`;
- `graphics` provides **OpenGL, EGL, Vulkan ICD, and OptiX** driver mounts;
- `display` provides X11 support and also enables graphics mounts;
- EGL headless rendering is supported by NVIDIA, but only when the graphics capability is present.

Kaggle does not let you set `NVIDIA_DRIVER_CAPABILITIES=graphics` at container boot. Installing `libnvidia-gl-*` inside the session cannot recreate the host driver mount set. A 2026 Kaggle probe explicitly records:

> “The image ships only intel/lvp/radeon/virtio manifests, and the sole Vulkan device is llvmpipe… Installing `libnvidia-gl-580` DOES place `nvidia_icd.json`, but `vulkaninfo` then enumerates ZERO devices… the distro ICD does not match Kaggle’s injected container driver and breaks the loader outright. So this is STRUCTURAL.”

### 2.2 EEVEE’s headless limitation

Blender 5.3 changed the EEVEE engine ID back to `BLENDER_EEVEE`, and Vulkan is the default backend on Linux. But EEVEE still requires a graphics context. The manual states there is “currently no support for using Eevee on headless systems (i.e. without a Display Manager)”. Xvfb provides a virtual X display, but without an NVIDIA EGL/GLX ICD, Blender falls back to Mesa llvmpipe. That is software rasterization on 4 vCPUs — slower than Cycles GPU and not production-viable.

### 2.3 What would actually fix EEVEE

Only one of these:

1. **Custom container launch** with:
   ```bash
   docker run --gpus all \
     -e NVIDIA_DRIVER_CAPABILITIES=compute,utility,graphics,display \
     ...
   ```
   Then test EGL/GLX/Vulkan inside the container. This is the correct production fix, but Kaggle does not expose that launch knob.

2. **A different host/container platform** where you control `NVIDIA_DRIVER_CAPABILITIES` and can install `xvfb` + VirtualGL or EGL headless.

3. **Move to an RTX GPU with a supported graphics stack** and run EEVEE in a graphics-enabled container. T4 is Turing and can do Vulkan/OpenGL, but only when the driver user-space libs are mounted.

**Do not** waste time on `--gpu-backend vulkan`, `VK_EXT_headless_surface`, or `EGL_PLATFORM_DEVICE_EXT` inside Kaggle. The ICD is missing; the backend flag cannot create a device.

### 2.4 Minimal EEVEE probe

Run this once and keep the log. If it fails with `EGL_BAD_MATCH`, uses `llvmpipe`, or renders blank, stop.

```bash
blender --background --factory-startup \
  --python-expr "import bpy; \
  bpy.context.scene.render.engine='BLENDER_EEVEE'; \
  bpy.context.scene.render.filepath='/kaggle/working/eevee_probe.png'; \
  bpy.ops.render.render(write_still=True)" 2>&1 | tee eevee_probe.log

grep -Ei "EGL|llvmpipe|lavapipe|Vulkan|GPU|error" eevee_probe.log | head -80
```

Also probe the driver mount:

```bash
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
ldconfig -p | grep -E "libEGL_nvidia|libGLX_nvidia|libnvoptix|libnvidia-encode"
which vulkaninfo && vulkaninfo --summary | grep -E "deviceName|driverName|deviceType"
```

If `libEGL_nvidia` or `libGLX_nvidia` is missing, hardware EEVEE is impossible in this session. If `vulkaninfo` shows only `llvmpipe`, hardware Vulkan is impossible.

---

## 3. Part 2 — Fast Cycles 2×T4 blueprint

### 3.1 First: a 5-minute calibration probe

Do not trust any fps estimate until you measure this exact scene. Run a 20-frame range with and without the candidate settings, and log render time plus denoise time. Save the result to a JSON file.

```python
# probe_cycles.py — run with:
# blender -b master.blend -P probe_cycles.py -- --frames 20
import bpy, sys, time, json, os, argparse

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--frames", type=int, default=20)
p.add_argument("--out", default="/kaggle/working/cycles_probe.json")
args = p.parse_args(argv)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'GPU'
sc.cycles.samples = 12
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.07
sc.cycles.adaptive_min_samples = 4
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.denoising_use_gpu = True
sc.cycles.denoising_prefilter = 'FAST'
sc.cycles.denoising_quality = 'BALANCED'
sc.cycles.use_guiding = False
sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 2
sc.cycles.transparent_max_bounces = 4
sc.cycles.volume_bounces = 0
sc.cycles.use_fast_gi = True
sc.cycles.fast_gi_method = 'REPLACE'
sc.cycles.ao_bounces_render = 2
sc.cycles.sample_clamp_indirect = 8.0
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.cycles.texture_limit_render = 'OFF'
sc.render.use_persistent_data = True
sc.render.use_auto_tile = False
sc.render.use_motion_blur = False
sc.render.compositor_device = 'CPU'

prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'CUDA'
prefs.get_devices()
for d in prefs.devices:
    d.use = (d.type == 'CUDA')

# Render a contiguous range in one process so persistent data is meaningful.
sc.frame_start = 1
sc.frame_end = args.frames
sc.render.filepath = "/kaggle/working/probe_frames/f_####"
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 95

t0 = time.perf_counter()
bpy.ops.render.render(animation=True)
dt = time.perf_counter() - t0

result = {
    "blender": bpy.app.version_string,
    "engine": sc.render.engine,
    "samples": sc.cycles.samples,
    "denoiser": sc.cycles.denoiser,
    "denoise_gpu": bool(sc.cycles.denoising_use_gpu),
    "frames": args.frames,
    "seconds": dt,
    "fps": args.frames / dt if dt > 0 else None,
    "seconds_per_frame": dt / args.frames if args.frames else None,
}
print("PROBE_RESULT", json.dumps(result))
with open(args.out, "w") as f:
    json.dump(result, f, indent=2)
```

Interpretation:

- If `seconds_per_frame <= 0.45` on one worker, a 1,920-frame 24 fps render is ≤ 14.4 min on that worker alone; two workers should clear it comfortably.
- If `seconds_per_frame > 0.8`, the bottleneck is probably CPU compositing, CPU OIDN fallback, or a scene that is much heavier than expected. Test with compositor off and denoise off separately.

### 3.2 Cycles settings that matter

The following are the settings with the highest speed-per-quality impact for this scene class.

```python
def enable_cuda(scene, prefer='CUDA'):
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = prefer          # 'CUDA' is safest on T4
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == prefer)
    scene.cycles.device = 'GPU'

def configure_fast_cycles(scene, samples=12):
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.07
    scene.cycles.adaptive_min_samples = 4

    # GPU OIDN. T4 is compute capability 7.5; OIDN GPU is supported on 7.0+.
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.denoising_use_gpu = True
    scene.cycles.denoising_prefilter = 'FAST'
    scene.cycles.denoising_quality = 'BALANCED'

    # Path guiding is CPU-side and expensive for simple stylized scenes.
    scene.cycles.use_guiding = False

    # Low bounce budget for a raster-style look.
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.volume_bounces = 0

    # Fast GI replaces deep diffuse bounces with background-tinted AO.
    scene.cycles.use_fast_gi = True
    scene.cycles.fast_gi_method = 'REPLACE'
    scene.cycles.ao_bounces_render = 2

    # Clamp indirect fireflies from metal/glass.
    scene.cycles.sample_clamp_direct = 0.0
    scene.cycles.sample_clamp_indirect = 8.0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False

    # Keep 1K textures sharp; do not let Cycles downsample them.
    scene.cycles.texture_limit_render = 'OFF'

    # Animation cache: one process per contiguous frame range.
    scene.render.use_persistent_data = True
    scene.render.use_auto_tile = False       # 1080x1920 fits one tile; no tile overhead
    scene.render.use_motion_blur = False    # replaced by RIFE / optional post blur

    # CRITICAL on Kaggle: no graphics context for the GPU compositor.
    scene.render.compositor_device = 'CPU'
    scene.render.film_transparent = False
```

**Why `use_persistent_data` matters:** Cycles preserves render data between frames, so BVH builds, modifier evaluation, and vertex-buffer uploads are done once for unchanged objects. That is a large win for a 1,920-frame animation. But it does **not** survive a new Blender process, and it does **not** preserve data for geometry that changes.

### 3.3 Persistent-data invalidation rules

| Change | Persistent data behavior |
|---|---|
| Object transform animation | Transform is updated; mesh/BVH preserved. Cheap. |
| Material value/node animation | Material sync updates; geometry BVH preserved. Moderate. |
| `hide_render` keyframes | Object visibility sync; geometry usually preserved, but object visibility state is updated. Cheaper than rebuilding. |
| Mesh topology / modifier stack change | BVH and geometry invalidated. Expensive. Avoid per frame. |
| Adding/removing objects per beat | New objects require sync/build. Avoid. Build all sets once. |
| Changing render resolution, engine, view layer, or world | Invalidates more data. Avoid mid-run. |
| Separate `blender -b` invocation | Persistent data is lost. Render contiguous ranges per process. |

**Production rule:** build one master `.blend` containing all 21 sets as separate collections, animate `hide_render` on the set objects, and render each worker’s contiguous range in one process. Do **not** regenerate a new scene per beat and launch a new Blender process per beat.

### 3.4 Multi-GPU and multi-worker scheduling

Two T4s in one Blender process can cooperate on one frame, but for small scenes the scaling is usually **1.3–1.7×**, not 2×, because each GPU holds a copy of the scene and there is per-frame coordination overhead. For animation, **two pinned processes** are usually faster and more stable:

```bash
# Build master.blend once, then:
mkdir -p /kaggle/working/out/w0 /kaggle/working/out/w1

CUDA_VISIBLE_DEVICES=0 blender -b /kaggle/working/master.blend \
  -t 2 -o /kaggle/working/out/w0/f_#### -s 1 -e 960 -a \
  > /kaggle/working/w0.log 2>&1 &

CUDA_VISIBLE_DEVICES=1 blender -b /kaggle/working/master.blend \
  -t 2 -o /kaggle/working/out/w1/f_#### -s 961 -e 1920 -a \
  > /kaggle/working/w1.log 2>&1 &

wait
```

Why this is better for 4 vCPUs:

- each worker gets 2 CPU threads and one GPU;
- there is no cross-GPU per-frame synchronization;
- GPU OIDN denoising on one GPU can overlap with Cycles sampling on the other;
- if one worker crashes, the other range is still usable.

Use `-t 2` per worker. Do **not** give both workers `-t 4`; they will oversubscribe the 4 vCPUs and slow each other down. If you split by beat rather than frame range, ensure each worker writes to a separate directory and does not collide on filenames.

### 3.5 OIDN on T4: is it actually using the GPU?

Blender documents GPU acceleration for OpenImageDenoise as available on **compute capability 7.0 and higher**, which includes T4 (7.5). `denoising_use_gpu = True` should therefore use CUDA OIDN. But you must verify that the option is actually active; if it is greyed out or unsupported, Blender can silently fall back to CPU.

Verification methods:

1. **Check the property after configuration:**
   ```python
   print(scene.cycles.denoiser, scene.cycles.denoising_use_gpu)
   ```
2. **Time denoise-only vs render-only.** Render 20 frames with denoise on, then 20 with `scene.cycles.use_denoising = False`. If denoise adds more than ~0.35 s/frame, it is probably CPU OIDN or a GPU memory transfer issue.
3. **Watch the Blender log** with `--debug-cycles`; OIDN GPU initialization usually prints a device or backend line. If it prints a CPU fallback, fix `CUDA_VISIBLE_DEVICES` or reduce persistent-data VRAM pressure.

If GPU OIDN fails, the fallback is not “no denoise”; it is “CPU OIDN on 4 vCPUs,” which is slower than the render itself for 1080×1920. In that case, lower samples to 8 and use `denoising_quality = 'FAST'`, or use the OptiX denoiser if `nvoptix.bin` is restored.

### 3.6 Why you should not use physical DOF or multi-step Cycles motion blur

- **Physical DOF** adds more ray samples around the aperture and increases noise at low sample counts. With 8–12 samples, it is a poor trade.
- **Multi-step Cycles motion blur** evaluates the scene at multiple shutter times per frame. That multiplies render cost.
- **Compositor Defocus** uses the Z pass and is a 2D post effect. It is much cheaper, but on Kaggle it runs on the **CPU compositor**, not the GPU.
- **Compositor Vector Blur** needs a valid Vector pass. In Cycles, the vector pass is tied to motion blur; if `scene.render.use_motion_blur = False`, the pass may be zero. Do not enable vector blur unless you have verified the pass on a two-frame test. RIFE already provides temporal smoothness.

**Recommendation:** disable Cycles physical DOF and motion blur. Use compositor Defocus + Glare on CPU, and measure their cost. If the CPU compositor adds more than ~0.35 s/frame, drop Defocus and keep only Glare, or move DOF to a separate 2D post pass.

### 3.7 Blender 5.x compositor graph: Glare + optional Defocus

Blender 5.0 moved the compositor to a node group assigned to `scene.compositing_node_group`; `scene.use_nodes` is deprecated, and the final output is a `NodeGroupOutput`, not `CompositorNodeComposite`. The Glare node also changed: on 5.x, `glare_type`, `quality`, and `size` are gone; they are input sockets, and menu sockets take display names such as `'Fog Glow'` and `'High'`.

```python
# build_compositor.py — Blender 5.x
import bpy

def _rl_output(node, *names):
    for n in names:
        if n in node.outputs:
            return node.outputs[n]
    raise KeyError(f"Render Layers output not found: {names}; available={[o.name for o in node.outputs]}")

def build_compositor(scene, dof=True, bloom=True, motion_blur=False):
    tree = bpy.data.node_groups.new("TownComposite", "CompositorNodeTree")
    tree.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')

    out = tree.nodes.new("NodeGroupOutput")
    rl = tree.nodes.new("CompositorNodeRLayers")
    rl.scene = scene
    rl.layer = scene.view_layers[0].name

    img = rl.outputs["Image"]

    # Optional: 2D vector blur. Verify Vector pass is non-zero before enabling.
    if motion_blur:
        vb = tree.nodes.new("CompositorNodeVecBlur")
        vb.factor = 0.5
        vb.speed_max = 64
        vb.speed_min = 0
        tree.links.new(img, vb.inputs["Image"])
        tree.links.new(_rl_output(rl, "Vector"), vb.inputs["Speed"])
        img = vb.outputs["Image"]

    # Optional: 2D depth-of-field.
    if dof:
        df = tree.nodes.new("CompositorNodeDefocus")
        df.use_zbuffer = True
        df.f_stop = 2.8
        df.blur_max = 32.0
        df.bokeh = 'CIRCLE'
        df.z_scale = 1.0
        tree.links.new(img, df.inputs["Image"])
        tree.links.new(_rl_output(rl, "Depth", "Z"), df.inputs["Z"])
        img = df.outputs["Image"]

    # Selective bloom: only pixels above Threshold bloom.
    if bloom:
        gl = tree.nodes.new("CompositorNodeGlare")
        gl.inputs["Type"].default_value = "Fog Glow"   # display name, not enum id
        gl.inputs["Quality"].default_value = "High"
        gl.inputs["Threshold"].default_value = 1.0
        gl.inputs["Size"].default_value = 0.85
        tree.links.new(img, gl.inputs["Image"])
        img = gl.outputs["Image"]

    tree.links.new(img, out.inputs["Image"])
    scene.compositing_node_group = tree
    scene.render.use_compositing = True
    scene.render.compositor_device = 'CPU'   # Kaggle: no graphics context for GPU compositor
    return tree
```

Enable the passes first:

```python
vl = scene.view_layers[0]
vl.use_pass_z = True          # 5.x Render Layers output is named "Depth"
vl.use_pass_vector = True     # optional; only useful if vector pass is valid
vl.use_pass_mist = True       # optional atmospheric pass
```

The Defocus node API is still `f_stop`, `blur_max`, `bokeh`, `use_zbuffer`, `z_scale`. The Render Layers output was renamed from `Z` to `Depth` in 5.x, so use `_rl_output(rl, "Depth", "Z")` for cross-version robustness.

**Focus caveat:** the Defocus node uses the active camera’s focus distance when it has a Z input. Keep the camera’s physical DOF disabled to avoid raytraced DOF, but set `camera.data.dof.focus_distance` to the hero distance. If the Defocus result does not focus correctly in your 5.3 build, either enable physical DOF at a low aperture cost or replace Defocus with a Z-normalized mask plus Blur. Test one frame before committing.

### 3.8 RIFE: render 24 fps, interpolate to 48 fps, overlay captions last

The highest-leverage speedup is to **not render every delivered frame**. Render at 24 fps, use RIFE 2× to 48 fps, and overlay crisp captions after interpolation.

Why this works for this project:

- 60–110 s at 24 fps is 1,440–2,640 rendered frames, versus 1,800–3,300 at 30 fps.
- T4 can run RIFE FP16 in roughly **30–100 ms per intermediate 1080×1920 frame**; 1,440–2,640 intermediates is about **1–4 minutes** on one T4, and it can overlap with the other GPU if scheduled carefully.
- Since the engine already has 21 scene segments, run RIFE **per beat** and never across a beat boundary. That is your scene-cut awareness. If a beat contains an internal hard cut, split that beat before interpolation.
- Do not interpolate captions or UI overlays. RIFE can warp high-contrast text and blocky R6 edges. Render the clean world, interpolate, then overlay captions at 48 fps with `ffmpeg`/ASS/PNG alpha.

Example per-beat pipeline:

```bash
# 1) Render beat at 24 fps to JPEG q95 (or PNG if you have disk headroom).
# 2) Encode beat to a high-quality intermediate.
ffmpeg -y -framerate 24 -i /kaggle/working/frames/beat_01/%05d.jpg \
  -c:v libx264 -preset fast -crf 15 -pix_fmt yuv420p \
  /kaggle/working/beats/beat_01_24.mp4

# 3) RIFE 2x. Practical-RIFE CLI varies by fork; use --multi=2 or --exp=1.
python3 inference_video.py --multi=2 \
  --video=/kaggle/working/beats/beat_01_24.mp4 \
  --output=/kaggle/working/beats/beat_01_48.mp4 \
  --fp16

# 4) Overlay captions at 48 fps, then concat beats.
ffmpeg -y -i /kaggle/working/beats/beat_01_48.mp4 \
  -vf "ass=/kaggle/working/captions/beat_01.ass" \
  -c:v libx264 -preset fast -crf 15 -pix_fmt yuv420p \
  /kaggle/working/final/beat_01_48_captioned.mp4
```

If the target is 60 fps, render at 30 fps and RIFE 2×. You lose the frame-count reduction but still avoid rendering 60 fps natively.

**Artifact policy:** use 2× only. 4× interpolation on stylized R6 edges and fast limb motion tends to produce warping. If a beat has very fast action, render that beat at 30 fps and RIFE 2× to 60, or skip interpolation for that beat.

### 3.9 Disk budget and encoding under 5 GB

Do **not** keep 2,400 full PNGs. A 1080×1920 PNG can be 1–3 MB each, so 2,400 frames is 2.4–7.2 GB before duplicates. Use per-beat JPEG q95, encode, and delete.

```bash
# Per-beat render → encode → delete frames
for beat in 01 02 03 ...; do
  ffmpeg -y -framerate 24 -i /kaggle/working/frames/beat_${beat}/%05d.jpg \
    -c:v libx264 -preset fast -crf 15 -pix_fmt yuv420p \
    /kaggle/working/beats/beat_${beat}_24.mp4
  rm -rf /kaggle/working/frames/beat_${beat}
done
```

If `h264_nvenc` is available, use it:

```bash
ffmpeg -encoders 2>/dev/null | grep -q h264_nvenc && echo "NVENC available"
# If available:
ffmpeg -y -framerate 24 -i %05d.jpg \
  -c:v h264_nvenc -preset p1 -tune hq -rc constqp -qp 15 \
  -pix_fmt yuv420p out.mp4
```

But on Kaggle, NVENC may be unavailable because the `video` capability is also not in the default mount set. Check:

```bash
ldconfig -p | grep libnvidia-encode
```

If `libnvidia-encode` is missing, `h264_nvenc` will fail. Use `libx264 -preset fast -crf 15`. For a 60–110 s video at 1080×1920, 4 vCPUs can encode this in roughly 1–3 minutes, which is acceptable relative to render time. Do not burn time trying to enable NVENC inside the session.

Blender’s own FFmpeg output supports numeric CRF in 5.1+ and has `constant_rate_factor`, `ffmpeg_preset`, `format`, and `codec` properties. If you want to avoid intermediate frames entirely and do not need RIFE, use:

```python
scene.render.image_settings.file_format = 'FFMPEG'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.ffmpeg_preset = 'GOOD'
scene.render.ffmpeg.constant_rate_factor = 15   # numeric CRF on 5.1+; fallback below
```

For maximum compatibility:

```python
try:
    scene.render.ffmpeg.constant_rate_factor = 15
except Exception:
    scene.render.ffmpeg.constant_rate_factor = 'CUSTOM'
    scene.render.ffmpeg.custom_constant_rate_factor = 15
```

For RIFE, you need frames or at least a decodable intermediate, so the per-beat JPEG → H.264 → RIFE path is the practical one.

---

## 4. Part 3 — Look and animation upgrades

### 4.1 Color management

Use **AgX** with **AgX - Medium High Contrast**. AgX preserves highlight detail on skin and white cloth, while Medium High Contrast restores enough punch for stylized clothing. Standard clips highlights and blows out warm key-light skin. Filmic is softer and less saturated; it is a valid “soft story” look, but AgX is the better default for mixed warm/cool lighting.

```python
scene.display_settings.display_device = 'sRGB'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = 0.0
scene.view_settings.gamma = 1.0
```

If clothes look muted after AgX, try `look = 'AgX - Punchy'` or add a subtle compositor Hue/Saturation node with `Saturation = 1.05–1.08`. Do not push saturation beyond 1.12; Roblox fabric colors clip quickly.

The AgX look names come from Blender’s OCIO config; `AgX - Medium High Contrast` is the correct display name, not an enum identifier.

### 4.2 World and key/rim lighting

Use a multiple-scattering sky for cool ambient fill, a warm Sun for the key, and a cool area light for rim separation. Blender 5.x renamed the sky type from `NISHITA` to `MULTIPLE_SCATTERING`; assigning `NISHITA` on 5.1+ fails.

```python
def setup_world_and_lights(scene):
    world = scene.world or bpy.data.worlds.new("TownWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_disc = False          # key light is a separate Sun lamp
    sky.sun_elevation = 0.32      # radians, low warm late-afternoon
    sky.sun_rotation = -0.61      # radians
    sky.aerosol_density = 1.0
    sky.altitude = 0.0

    bg.inputs['Strength'].default_value = 0.35
    nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

    # Warm key
    key = bpy.data.objects.get("Key_Sun") or bpy.data.objects.new("Key_Sun", bpy.data.lights.new("Key_Sun", 'SUN'))
    scene.collection.objects.link(key) if key.name not in scene.collection.objects else None
    key.data.energy = 4.0
    key.data.color = (1.0, 0.82, 0.62)
    key.data.angle = math.radians(2.5)
    key.rotation_euler = (math.radians(55), 0.0, math.radians(-35))

    # Cool rim
    rim = bpy.data.objects.get("Rim_Area") or bpy.data.objects.new("Rim_Area", bpy.data.lights.new("Rim_Area", 'AREA'))
    scene.collection.objects.link(rim) if rim.name not in scene.collection.objects else None
    rim.data.energy = 120.0
    rim.data.color = (0.55, 0.70, 1.0)
    rim.data.size = 3.0
    rim.location = (2.5, 3.0, 2.5)
    rim.rotation_euler = (math.radians(65), 0.0, math.radians(140))
```

For shadow crispness, Sun `angle` 2–3° is a good compromise. For softer story scenes, 4–6°. For Rim, keep energy modest so it separates dark clothing without turning into a second key.

### 4.3 Material sharpness and PBR

Use Poly Haven 1K/2K textures for wood, cobblestone, brick, and fabric. For each material:

- base color texture: `sRGB`;
- roughness texture: `Non-Color`;
- normal map: `Non-Color` → `ShaderNodeNormalMap`;
- bump for fabric: `ShaderNodeBump`, strength 0.1–0.25;
- texture node interpolation: `'Cubic'` for cloth/skin, `'Closest'` for pixel-art face/accessory atlases.

```python
def make_pbr_material(name, base_path, rough_path=None, normal_path=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(base_path)
    tex.image.colorspace_settings.name = 'sRGB'
    tex.interpolation = 'Cubic'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])

    if rough_path:
        rt = nt.nodes.new("ShaderNodeTexImage")
        rt.image = bpy.data.images.load(rough_path)
        rt.image.colorspace_settings.name = 'Non-Color'
        rt.interpolation = 'Cubic'
        nt.links.new(rt.outputs['Color'], bsdf.inputs['Roughness'])

    if normal_path:
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = bpy.data.images.load(normal_path)
        ntex.image.colorspace_settings.name = 'Non-Color'
        ntex.interpolation = 'Cubic'
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(ntex.outputs['Color'], nmap.inputs['Color'])
        nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])

    return mat
```

For crisp UV clothing without blurry filtering:

- set `tex.interpolation = 'Closest'` for pixel-art atlases;
- set `scene.cycles.texture_limit_render = 'OFF'`;
- give UV islands 4–8 px padding at 1K;
- avoid extreme minification on small accessories; if necessary, split the atlas into separate materials.

### 4.4 Continuous animation math

Use a critically damped spring for secondary motion. For a target \(x_t\), stiffness \(\omega\), damping ratio \(\zeta\):

\[
\ddot{x} + 2\zeta\omega\dot{x} + \omega^2(x-x_t)=0
\]

Semi-implicit update:

```python
def spring_step(x, v, target, dt, omega, zeta):
    a = -2.0 * zeta * omega * v - (omega * omega) * (x - target)
    v += a * dt
    x += v * dt
    return x, v
```

For camera tracking, use a first-order exponential follow instead of a spring:

\[
x_{n+1} = x_n + (x_t - x_n)\left(1-e^{-k\Delta t}\right)
\]

This is what gives the “snappy but never robotic” camera push/orbit.

Breathing and head lag:

```python
def add_idle_motion(rig, t, phase=0.0):
    # 0.25 Hz breathing, small torso pitch
    breath = math.sin(2.0 * math.pi * 0.25 * t + phase)
    rig.torso.rotation_euler.x += math.radians(0.7) * breath
    # Asynchronous head counter-follow, 1-frame lag approximated by phase offset
    head_target = -0.35 * math.radians(0.7) * math.sin(2.0 * math.pi * 0.25 * (t - 0.08) + phase)
    # Apply via spring, not direct assignment, for overlap
```

Blink:

```python
def blink_amount(t, period=3.7, duration=0.16, phase=0.0):
    u = ((t + phase) % period) / duration
    if 0.0 <= u <= 1.0:
        return math.sin(math.pi * u) ** 2
    return 0.0
```

Apply to eyelid shape keys or face texture swap. Use different periods for left/right eyes only if the character is stylized; otherwise a single blink with a small random jitter per beat is enough.

### 4.5 Camera feel

Use a three-layer composition:

- **Foreground:** arm, lantern, doorframe, or foliage near the lens, slightly out of focus.
- **Midground:** hero at the rule-of-thirds eye-line.
- **Background:** buildings/crowd, softly blurred.

Camera motion:

```python
def camera_pose(t, t0, t1, base_loc, end_loc, base_rot, end_rot):
    u = max(0.0, min(1.0, (t - t0) / (t1 - t0)))
    # Exponential ease-out: fast start, long settle
    e = 1.0 - math.exp(-5.0 * u)
    loc = base_loc.lerp(end_loc, e)
    rot = base_rot.lerp(end_rot, e)
    # Step bob, only while the character is running
    bob = 0.012 * abs(math.sin(2.0 * math.pi * 2.4 * t))
    loc.z += bob
    return loc, rot
```

For a backward run-tracking dolly, move the camera backward at the character’s average root speed plus a small ease-out, and add the step bob. Do not use linear interpolation; it produces the “robotic stop” look.

### 4.6 Face and clothing expressiveness

- Author faces as SVG → PNG at 512×512 or 1024×1024 with alpha.
- Use a Principled BSDF with the face texture in Base Color and Alpha; set `image.alpha_mode = 'STRAIGHT'`.
- For crisp eyes and glasses catchlights, use `interpolation = 'Closest'` on the face atlas and add a small emissive white highlight mesh or a specular-only material.
- For blink, either swap texture frames or use shape keys on eyelid geometry. Texture swaps are cheaper and read better at 1080×1920.
- Do not rely on Cycles motion blur for face readability. At 48 fps, crisp faces read better than blurred ones.

---

## 5. Top-10 upgrade checklist, ordered by visual gain / engineering effort

| Rank | Upgrade | Effort | Visual gain | Why |
|---:|---|---|---|---|
| 1 | AgX Medium High Contrast + warm key/cool sky | Low | High | Fixes blown skin and flat lighting immediately |
| 2 | Replace flat materials with Poly Haven PBR wood/brick/fabric | Medium | High | Removes the “untextured plastic box” look |
| 3 | Add cool rim light + background separation | Low | High | Separates dark clothing and silhouettes |
| 4 | Add compositor Defocus (CPU) with Z pass | Low–Medium | High | Gives foreground/background depth without raytraced DOF |
| 5 | Add breathing, head counter-follow, accessory spring | Low | High | Eliminates dead holds |
| 6 | Add continuous camera push/orbit + step bob | Low | High | Eliminates robotic camera stops |
| 7 | Fix foot planting with IK targets or planted offsets | Medium | High | Eliminates ice-skating |
| 8 | 24 fps render → RIFE 2× → 48 fps, captions after | Medium | High | Largest render-time reduction |
| 9 | Two pinned workers + master `.blend` + persistent data | Medium | High | Near-2× aggregate GPU throughput |
| 10 | Crisp Closest/Cubic textures + vector captions overlay | Low–Medium | Medium–High | Keeps R6 edges and text razor-sharp after RIFE |

**Do first:** 1, 3, 5, 6. These are low-effort and change the perceived quality the most. **Do next:** 8 and 9, because they determine whether the render finishes in the target window. **Only then:** 2 and 4, which add more visual richness but also more scene/compositor cost.

---

## 6. Source notes and verification status

**Verified from documentation / vendor sources**

- NVIDIA Container Toolkit: `graphics` is required for OpenGL/EGL/Vulkan ICDs; default is compute-only.
- Kaggle Vulkan route is structurally blocked; installing `libnvidia-gl-*` does not create a working NVIDIA Vulkan device.
- EEVEE is not supported on headless systems without a display manager.
- OpenImageDenoise GPU acceleration is available on compute capability 7.0+, which includes T4.
- Blender 5.x compositor uses `scene.compositing_node_group`, `NodeGroupOutput`, and Glare input sockets; `scene.use_nodes` and `glare_type` are gone.
- Render Layers output renamed from `Z` to `Depth` in 5.x.
- Persistent data preserves BVH/modifier/vertex-buffer data between frames for unchanged objects.
- Blender 5.3 uses Vulkan by default on Linux and reintroduces `BLENDER_EEVEE` as the EEVEE engine ID.
- Sky Texture `NISHITA` was replaced by `MULTIPLE_SCATTERING` in 5.1+.
- Blender FFmpeg output supports numeric CRF in 5.1+ and exposes `constant_rate_factor`, `ffmpeg_preset`, `format`, and `codec`.
- RIFE FP16 performance on T4 is in the tens of milliseconds per 1080p frame, and RIFE supports FP16 inference.

**Engineering estimates, not vendor guarantees**

- Frames/sec for Cycles on 2×T4 for this scene class. The only trustworthy number is your own probe in §3.1.
- CPU compositor Defocus/Glare cost. This must be measured; if it exceeds ~0.35 s/frame, disable Defocus and keep Glare only.
- RIFE wall time for 1,440–2,640 frames. Expect 1–4 minutes on one T4, but benchmark your model and resolution.
- NVENC availability on Kaggle. Check `libnvidia-encode`; do not assume it is present.
- Multi-GPU scaling of 1.3–1.7× for a single small scene. Two pinned workers are recommended over one dual-GPU process for animation throughput.

**Final recommendation:** commit to Cycles, not EEVEE, for Kaggle. Run the probe, set `compositor_device = 'CPU'`, build one master `.blend`, render contiguous ranges in two pinned workers with persistent data, render at 24 fps, RIFE 2× per beat, overlay captions after interpolation, and stream per-beat JPEG → H.264 with immediate frame deletion. That is the only configuration that is both technically honest about the Kaggle driver mount and capable of hitting the 10–15 minute target.