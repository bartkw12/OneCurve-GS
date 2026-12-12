# v2.0: experiments frozen, with 20 pre-trained models

The tag `v2.0` (commit `ca1bd09`, branch `final_archive`) is the frozen state of the OneCurve-GS experiments as of 7 Dec 2026: 675 training runs (94.7 GPU-hours), with every summary, results document and research-log entry. The README, the docs and `download_pretrained.py` came later, on `main`.

## Pre-trained models

This release holds the seed-0 checkpoints of the four main models on the five low-light scenes of LOM: 20 files, 1.31 GB in all (8–221 MiB each).

| Model | What it is | Asset | Run folder in the repository |
|---|---|---|---|
| official | the official Luminance-GS code | `<scene>_baseline_seed0.pt` | `Luminance-GS/results/rung0/<scene>_baseline_seed0/` |
| detach | official, with `--detach_pseudo_target` | `<scene>_detach_seed0.pt` | `Luminance-GS/results/rung0/<scene>_detach_seed0/` |
| rung2 | OneCurve-GS, F initialised at the HE-CDF (the pre-registered default) | `<scene>_rung2_seed0.pt` | `Luminance-GS/results/rung2/<scene>_rung2_seed0/` |
| rung2id | OneCurve-GS, F initialised at the identity | `<scene>_rung2id_seed0.pt` | `Luminance-GS/results/rung2/<scene>_rung2id_seed0/` |

The scenes are buu, chair, sofa, bike and shrub. `SHA256SUMS.txt` lists every file's sha256.

### Get them

From a clone of `main`:

```bash
cd Luminance-GS/examples
python download_pretrained.py --list                          # what is available, and what is in place
python download_pretrained.py --scenes bike --models rung2id  # one checkpoint, 47 MiB
python download_pretrained.py --models official               # the five reference runs that rescore_runs.py needs
python download_pretrained.py --all                           # all 20
```

The script uses only the standard library. It checks each file's size and sha256 against its own table, which is tracked in the repository, and puts the file at `<run folder>/ckpts/ckpt_9999.pt`, next to the run's `cfg.json` and scores.

By hand: check the files with `sha256sum -c SHA256SUMS.txt` (or `Get-FileHash` in PowerShell), then rename each one to `<run folder>/ckpts/ckpt_9999.pt`.

### Check them

```bash
python render_3d.py --score ../results/rung2/bike_rung2id_seed0 --out ../results/pretrained_check
```

This re-renders the run's test views and compares the scores with its recorded `rescore/val_summary.json`. It prints PASS when the PSNR and the brightness-matched PSNR are both within 0.001 dB. All 20 files, placed this way in a fresh clone, re-scored to exactly their recorded values (difference 0).

### Look at them

```bash
python simple_trainer_ours.py --data_dir ../data/LOM_full/bike --exp_name low \
    --ckpt ../results/rung2/bike_rung2id_seed0/ckpts/ckpt_9999.pt \
    --result_dir ../results/smoke_viewer/bike_rung2id --no-disable-viewer
# then open http://localhost:8080
```

Rendering, the viewer and re-scoring need the LOM data: see the README's Quick start.

### Seed-0 scores

These are the LOM test views of each checkpoint, with seed 0 only. The README's tables average seeds 0–2.

<details><summary>All 20 checkpoints</summary>

| Scene (test views) | Model | Gaussians | MiB | PSNR | bm PSNR | SSIM | LPIPS |
|---|---|---:|---:|---:|---:|---:|---:|
| buu (3) | official | 84,427 | 20.9 | 21.02 | 26.02 | 0.909 | 0.188 |
| buu (3) | detach | 79,376 | 19.7 | 21.75 | 26.50 | 0.907 | 0.196 |
| buu (3) | rung2 | 85,288 | 21.2 | 20.22 | 26.07 | 0.899 | 0.175 |
| buu (3) | rung2id | 83,748 | 20.8 | 20.55 | 26.87 | 0.911 | 0.153 |
| chair (5) | official | 46,452 | 11.5 | 17.36 | 20.76 | 0.836 | 0.346 |
| chair (5) | detach | 61,430 | 15.2 | 18.85 | 23.12 | 0.852 | 0.313 |
| chair (5) | rung2 | 52,049 | 12.9 | 20.19 | 23.76 | 0.860 | 0.296 |
| chair (5) | rung2id | 48,133 | 11.9 | 20.26 | 23.75 | 0.870 | 0.285 |
| sofa (4) | official | 33,871 | 8.4 | 22.68 | 24.73 | 0.891 | 0.286 |
| sofa (4) | detach | 39,598 | 9.8 | 23.81 | 27.64 | 0.906 | 0.258 |
| sofa (4) | rung2 | 41,993 | 10.4 | 23.60 | 27.33 | 0.906 | 0.242 |
| sofa (4) | rung2id | 38,393 | 9.5 | 23.71 | 27.82 | 0.910 | 0.239 |
| bike (4) | official | 176,678 | 43.8 | 18.68 | 19.52 | 0.755 | 0.402 |
| bike (4) | detach | 235,209 | 58.3 | 15.96 | 21.27 | 0.767 | 0.293 |
| bike (4) | rung2 | 230,035 | 57.0 | 16.36 | 21.16 | 0.760 | 0.301 |
| bike (4) | rung2id | 188,160 | 46.7 | 16.23 | 21.42 | 0.789 | 0.300 |
| shrub (5) | official | 856,769 | 212.4 | 11.41 | 17.79 | 0.603 | 0.264 |
| shrub (5) | detach | 881,809 | 218.7 | 11.22 | 17.69 | 0.595 | 0.258 |
| shrub (5) | rung2 | 890,700 | 220.9 | 11.92 | 18.23 | 0.591 | 0.339 |
| shrub (5) | rung2id | 888,772 | 220.4 | 11.94 | 18.23 | 0.587 | 0.340 |

bm PSNR is the PSNR after the render is scaled to the ground truth's mean brightness. Source: each run's `rescore/val_summary.json`, and `num_GS` in `stats/val_step9999.json`.

</details>

### What a checkpoint holds

Each file is a `torch.save` dictionary with two entries:
- `step`: 9999;
- `splats`: `means3d`, `scales`, `quats`, `opacities`, `sh0` and `shN`, plus upstream's per-Gaussian `adjust_k` and `adjust_b`, which give the dark render.

There is no curve and no path. The curve only makes the training targets, and the enhanced image is the Gaussians' own render.

The files are pickles, so open only ones whose sha256 matches (the script checks). PyTorch 1.13 and later can also load them with `torch.load(path, map_location="cpu", weights_only=True)`.

### Data, credit and licence

- **Data:** the models were trained on LOM's low-light views (Cui et al., *Aleth-NeRF*, AAAI 2024). LOM is not included: download it as the README describes, and cite its paper.
- **Credit:** OneCurve-GS is built on Luminance-GS (Cui, Chu and Harada, CVPR 2025) and gsplat 1.0.0.
- **Licence:** the code and the checkpoints are released under Apache-2.0 (see `LICENSE` and `NOTICE`). If you use them, please cite this repository (`CITATION.cff`), Luminance-GS and LOM.
