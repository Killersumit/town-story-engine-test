# Deep Research Prompt for Gemini 4 Neon (High Thinking + Deep Research ON)

Copy and paste the prompt below directly into **Gemini 4 Neon** with **High Thinking** and **Deep Research** enabled:

---

```text
You are a Senior Technical Director, Blender 5.x GPU Rendering Architect, and Stylized Animation Engineer. Perform deep technical research and synthesize an actionable, verified engineering blueprint (with exact Blender Python `bpy` API calls, bash/apt/env fixes, math formulas, and shader/compositor node graphs) for the following production problem.

### Context: Our Stack & Target Quality
We run an automated Python -> Blender 5.3.0 headless story-video engine ("Town Story Engine") that generates 60–110 second stylized Roblox R6 narrative Shorts/Reels (`1080x1920` and `1080x1080`).

We studied high-performing 30 fps Roblox Blender reels visually frame-by-frame and identified what separates them from average automated renders:
1. **Lighting & Shading Look:** Rich EEVEE / AgX (or soft Filmic) lighting with warm directional key light + cool sky ambient fill, soft diffuse GI bounce, crisp shadow maps, selective glare/bloom on metallic/starlight highlights, textured PBR wood/cobblestone/brick/fabric roughness + bump maps (zero untextured flat plastic boxes), and shallow depth-of-field that softly blurs foreground framing elements (e.g., an arm or lantern in the lens foreground) AND background buildings/crowds while keeping the hero razor sharp.
2. **Smooth 30–60 fps Animation & Camera Feel:** Continuous secondary motion (never dead-frozen holds — subtle chest breathing, head counter-follow, hip weight shift, accessory/cape lag), fast snappy limbs with spring overshoot + foot planting (no ice-skating), and continuous camera motion (smooth exponential ease-out push/orbit, backward run-tracking dolly with subtle step bob, 3-layer depth framing).
3. **Public CC0 Environment & Prop Kits:** Rich architectural sets (Poly Haven PBR materials/models, Quaternius/Kenney kits) instead of raw primitives.

### Our Hardware Constraint (Kaggle Free Notebook)
- Hardware: **2 × NVIDIA Tesla T4 (15 GB VRAM each, Turing TU104)**, **4 vCPUs**, **~19.5 GB working disk limit**, headless Linux Docker container (non-privileged, no monitor, no `--gpus all NVIDIA_DRIVER_CAPABILITIES=graphics` override at container boot unless installable from inside the session).
- Current Symptoms on Kaggle with Blender 5.3.0 (`--factory-startup`):
  - Headless **EGL**, **Xvfb**, and **`--gpu-backend vulkan`** fell back to Mesa `llvmpipe` (or failed with `EGL_BAD_MATCH` / `Unable to initialize Vulkan 1.1`), forcing us to use **Cycles GPU**.
  - In Cycles, **`OPTIX` raytracing initializes (`Tesla T4`)**, **HOWEVER `/usr/share/nvidia/nvoptix.bin` is missing inside Kaggle's container**, so `scene.cycles.denoiser = "OPTIX"` fails (`Failed to create OptiX denoiser`), forcing fallback to `OPENIMAGEDENOISE` (`denoising_use_gpu=True` or CPU thread contention on the 4 vCPUs!).
  - Full 1080×1920 videos (~2,000–2,700 frames across ~21 separate scene segments) currently take **~45–60+ minutes** in Cycles instead of our target **< 10–15 minutes** per video.

---

### Research Questions to Investigate Deeply

#### Part 1 — Unlocking True Hardware EEVEE (OpenGL/EGL or Vulkan) in Kaggle / Cloud Docker Containers
1. **Why NVIDIA OpenGL/Vulkan fails inside Kaggle GPU containers:** Investigate NVIDIA Container Toolkit (`NVIDIA_DRIVER_CAPABILITIES=compute,utility` vs `graphics,display`), missing `libnvidia-gl-*` / `nvidia_icd.json` / GLVND vendor JSONs inside standard Kaggle/Colab CUDA images, and whether user-space installs (`apt` packages matching the host driver or Vulkan/EGL ICD symlinks, `xvfb` + VirtualGL, `libnvidia-egl-gbm`, `libglvnd`) CAN enable hardware NVIDIA OpenGL/Vulkan in Blender 4.2/4.5/5.x inside a Kaggle session — OR verify definitively if NVIDIA kernel/container mount restrictions make EEVEE hardware rendering impossible without `NVIDIA_DRIVER_CAPABILITIES=graphics`.
2. **Headless OpenGL / Vulkan Alternatives:** Evaluate Blender **EEVEE-Next (4.2–5.3)** vs **Vulkan headless swapchain (`VK_EXT_headless_surface`)** vs headless **EGL (`EGL_PLATFORM_DEVICE_EXT`)** vs CPU **Lavapipe** speed vs GPU Cycles, including any Blender CLI flags or environment variables proven to avoid `EGL_BAD_MATCH`.

#### Part 2 — Making Blender 5.x Cycles Render 3×–5× Faster on 2 × Tesla T4 Without Quality Loss
Assume graphics ICDs remain locked to compute-only (`CUDA`/`OptiX`) on Kaggle. Research every high-impact speedup for stylized Roblox-scale scenes (<100K triangles, 1K textures, 1080×1920):
1. **Restoring/Accelerating Denoising on 2 × T4 (`nvoptix.bin` missing):**
   - Does `OPENIMAGEDENOISE` with `denoising_use_gpu = True` actually run CUDA OIDN on Turing T4 in Blender 5.x, or does it silently drop to the 4 vCPUs? How can we verify/profile GPU vs CPU OIDN latency?
   - Compare **Cycles sample counts (`8`–`16` + `adaptive_threshold` + `use_guiding` off vs on + `scrambling_distance`)**, **`use_persistent_data = True`** multi-frame animation caching (what invalidates persistent data when animating visibility `hide_render` vs transforms/materials!), **Fast Compositor Glare + Z-Depth/Mist Defocus** (post-process bokeh instead of expensive raytraced physical DOF + motion blur vectors pass `use_pass_vector` instead of multi-step Cycles shutter blur!).
2. **Multi-GPU & Multi-Worker Scheduling on 2 × T4 + 4 vCPUs:**
   - Compare rendering all GPUs inside **one** Blender process (both T4s selected in `cprefs.devices` + NVLink/PCIe overhead vs tile size `use_auto_tile`) vs **two** pinned worker processes (`CUDA_VISIBLE_DEVICES=0` and `1`), plus RAM/VRAM batching so Blender builds the `.blend`/set **once per beat** across 150 frames instead of re-building Python sets or losing persistent BVH!
3. **24 fps + GPU Optical Flow Interpolation (`RIFE` / TensorRT / Practical v4.x on T4) -> Buttery 48–60 fps:**
   - Can rendering cleanly at **20 or 24 fps** (with crisp frame pacing or disabling Cycles motion blur to avoid ghosting) and post-interpolating cleanly on the T4 GPU with **Practical-RIFE (scene-cut aware)** give hyper-smooth 48–60 fps Reels at half the Blender GPU render time — AND how do RIFE artifacts behave on sharp stylized captions / blocky R6 edges (e.g., render world first -> RIFE -> overlay crisp vector captions afterward in `ffmpeg`/Rust)?
4. **Disk Budget (`19.5 GB` cap):** Best frame pipeline (`JPEG/WebP` quality 95 or `PNG` compression 1–15 / piping rendered segments directly to lossless/CRF-15 `h264_nvenc` or `ffvpx` segment `.mkv`/`.mp4` chunks instead of keeping 2,500 full PNGs twice!).

#### Part 3 — Making Our Blender Animation & Look Match Pro Instagram Reels
1. **Color Management & Look:** Compare **AgX (Medium High Contrast)** vs **Standard** vs custom **Filmic LUT** for stylized Roblox-style characters (rich saturated clothes without blown-out skin/whites), plus exact **EEVEE-Next / Cycles light setups** (Sun angle/softness, sky Nishita/gradient ambient bounce, rim light separation on dark clothing, volumetric/compositor haze vs Mist pass).
2. **Smooth 30/60 fps Procedural R6 Character & Camera Math:**
   - Exact spring-damper / Hermite / Bezier curves so characters have constant subtle micro-life (breathing `torso.pitch` + `arms.raise` micro-oscillation, asynchronous eye-blink/head micro-settle, overlapping wrist/head lag).
   - How to eliminate robotic stops, foot sliding during weight shifts, and stiff linear camera turns (exponential critically-damped tracking + 3-layer foreground/midground/background composition + rule-of-thirds eye-line shift).
3. **Custom High-Expressiveness Roblox R6 Face & Clothing Tricks:** Best techniques for crisp 2D face expressions (SVG->PNG vector rigs with smooth blink morphs, specular eye/glasses catchlights) and crisp UV clothing atlases in Cycles/EEVEE without blurry MIP filtering (`Closest`/`Cubic` texture interpolation settings).

### Required Output Format
Provide:
1. **Executive Verdict Table:** Hardware EEVEE feasibility on Kaggle Docker vs Fast Cycles 2×T4 + Post-DOF/RIFE vs Multi-GPU speedups (with realistic frames/sec and time for a 2,400-frame 1080×1920 video).
2. **Copy-Paste Python & CLI Configuration:** Exact tested-style `bpy` code for Blender 5.x (cycles settings, `AgX`, compositor Z-DOF + vector motion blur + glare, BVH/persistent-data animation rules, mipmap/texture sharpness) and Kaggle `nvenc`/streaming chunk encoding to stay under 5 GB disk.
3. **Animation & Look Upgrade Checklist:** Ordered top-10 improvements prioritized by **Visual Quality Gain / Engineering Effort**.
4. Cite exact Blender documentation / NVIDIA / Kaggle / benchmark sources where applicable, clearly distinguishing verified driver behaviors from estimates.
```
