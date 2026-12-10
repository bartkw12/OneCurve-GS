# The machine and software behind every run

These facts were *measured* on 2026-12-08, the day after the experiments froze (tag `v2.0`), on the one PC that ran all 675 training runs. Earlier versions were not logged during the project, so a component updated mid-project (the GPU driver, for example) cannot be ruled out. gsplat's compiled extension dates from 2026-09-16, before the first run.

## Hardware and OS

| Item | Value |
|---|---|
| OS | Windows 10 Pro 10.0.19045 |
| GPU | 1 × NVIDIA GeForce RTX 3080 Ti, 12 GB |
| Driver | 621.24 (supports CUDA up to 13.5) |

## Software

| Item | Version | How it was installed |
|---|---|---|
| Python | 3.9.25 | conda env `luminancegs` (conda 26.1.1) |
| PyTorch | 1.13.1, CUDA 11.7 build, cuDNN 8.5.0 | conda: `pytorch=1.13.1`, `pytorch-cuda=11.7` (channels `pytorch`, `nvidia`) |
| torchvision / torchaudio | 0.14.1 / 0.13.1 | conda, with PyTorch |
| gsplat | 1.0.0 | built from source on 2026-09-16, from a clone of `nerfstudio-project/gsplat` at tag `v1.0.0`, kept outside this repo. Equivalent: `pip install git+https://github.com/nerfstudio-project/gsplat@v1.0.0` |
| The authors' dual rasteriser | as shipped | `Luminance-GS/gsplat/rendering_double.py`, imported by the trainer through `sys.path` (not installed) |
| numpy | 1.24.3 | must stay below 2.0 |
| nerfview / viser | 0.0.2 / 0.2.1 | pip; the trainer's interactive viewer |
| torchmetrics | 1.4.0 | pip; SSIM and LPIPS |
| pycolmap | 0.0.1 | `git+https://github.com/rmbrualla/pycolmap@cc7ea4b7301720ac29287dbe450952511b32125e` |
| Others | see `pip_freeze_windows.txt` | opencv-python 4.11.0.86, imageio 2.37.2, matplotlib 3.9.4, Pillow 11.1.0, scikit-learn 1.6.1, scipy 1.13.1, tensorboard 2.17.0, tyro 0.9.1 |
| ffmpeg | 8.1.1 | used only to make the README's media (animated WebP and MP4), never in an experiment |

## Compilers and CUDA toolkits

- Two CUDA toolkits are on this PC:
  - **CUDA 11.7.64**, inside the conda env (conda package `cuda-nvcc`, `<env>/bin/nvcc.exe`), matching PyTorch's CUDA 11.7.
  - **CUDA 11.3**, a system install that `CUDA_PATH` points to.
- **Which one compiled gsplat on 2026-09-16 was not recorded,** because the build left no `build.ninja` or log. Both are CUDA 11, and the compiled extension (`csrc.pyd`) has run every experiment since.
- **The MSVC installed now** is Visual Studio Build Tools 2026 (18.5). The version present at gsplat's build time was not recorded.
- **For a new install,** use one toolkit that matches PyTorch's CUDA (11.7 here), and a host compiler that toolkit supports.

## Known quirks

- **NVRTC:** CUDA ops that PyTorch compiles at run time fail in this build with a missing `nvrtc-builtins64_117.dll`; `torch.exp2` on a CUDA tensor is one. The project's code uses `torch.exp(math.log(2) * x)` instead, and every new CUDA op was smoke-tested on the GPU first. The official trainer never hits this.
- **Nondeterminism:** GPU nondeterminism makes runs with the same seed differ by up to about 1 dB PSNR (the reproduction, `Luminance-GS/results/reproduction/average_results.md`). That is why every comparison uses seeds 0–2 and reports effects in units of seed noise.

## Files here

- `luminancegs_windows.yml`: `conda env export --no-builds`, with the machine-specific `prefix:` line removed. It records this Windows environment; it is not a cross-platform recipe.
- `pip_freeze_windows.txt`: `pip list --format=freeze` of the same env, with the two source installs noted at the top.
- Install steps for a new machine are in the top-level `README.md`.
