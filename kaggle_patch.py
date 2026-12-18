import glob
import os
import subprocess

PROJ = "/kaggle/working/town-story-engine"
BLENDER = "/kaggle/working/blender/blender"


def main():
    done = sorted(glob.glob(os.path.join(PROJ, "bounce/clips/*/segs/*/frames")))
    print("Saved segments so far:", len(done))

    if os.path.isfile(BLENDER):
        env = os.environ.copy()
        env.pop("DISPLAY", None)
        r = subprocess.run(
            [
                BLENDER, "--gpu-backend", "vulkan", "-b", "--factory-startup",
                "--python-expr",
                "import bpy,gpu;gpu.init();print('VK:',gpu.platform.vendor_get(),gpu.platform.renderer_get())",
            ],
            env=env,
            capture_output=True,
            text=True,
        )
        print(r.stdout.strip() or r.stderr[-300:])

    p = os.path.join(PROJ, "bounce/render/blender_render.py")
    if os.path.isfile(p):
        old = (
            "    scene.cycles.samples = SAMPLES\n"
            "    scene.cycles.use_adaptive_sampling = True\n"
            "    scene.cycles.use_denoising = True"
        )
        new = (
            "    scene.cycles.samples = min(SAMPLES, 12)\n"
            "    scene.cycles.use_adaptive_sampling = True\n"
            "    scene.cycles.adaptive_threshold = 0.03\n"
            "    scene.cycles.use_denoising = True\n"
            "    scene.cycles.denoising_use_gpu = True\n"
            "    scene.cycles.max_bounces = 4\n"
            "    scene.cycles.diffuse_bounces = 2\n"
            "    scene.cycles.glossy_bounces = 2\n"
            "    scene.cycles.transmission_bounces = 2\n"
            "    scene.cycles.transparent_max_bounces = 4\n"
            "    scene.render.use_persistent_data = True"
        )
        txt = open(p, encoding="utf8").read()
        if old in txt:
            open(p, "w", encoding="utf8").write(txt.replace(old, new, 1))
            print("Patched blender_render.py for fast Cycles GPU!")
        elif "denoising_use_gpu" in txt:
            print("Already patched!")
        else:
            print("Pattern not found in blender_render.py")


if __name__ == "__main__":
    main()
