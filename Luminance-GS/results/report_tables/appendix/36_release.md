**TABLE XXXVI.** Released Checkpoints

| Model | File | MiB | sha256, first 16 | bm PSNR (dB) ↑ |
|:---|:---|:---:|:---|:---:|
| *buu* | | | | |
| `official` | `buu_baseline_seed0.pt` | 20.9 | `71962de02a3fce83` | 26.02 |
| `detach` | `buu_detach_seed0.pt` | 19.7 | `12e5d5b3fb4a7ae8` | 26.50 |
| `rung2` | `buu_rung2_seed0.pt` | 21.2 | `2e1e9111bf0cf2c2` | 26.07 |
| `rung2id` | `buu_rung2id_seed0.pt` | 20.8 | `57ebe5cd44085831` | 26.87 |
| *chair* | | | | |
| `official` | `chair_baseline_seed0.pt` | 11.5 | `105d2394f4e19cb8` | 20.76 |
| `detach` | `chair_detach_seed0.pt` | 15.2 | `3960edc0304ef4e5` | 23.12 |
| `rung2` | `chair_rung2_seed0.pt` | 12.9 | `a028037e4302e8aa` | 23.76 |
| `rung2id` | `chair_rung2id_seed0.pt` | 11.9 | `4781777f3743be2e` | 23.75 |
| *sofa* | | | | |
| `official` | `sofa_baseline_seed0.pt` | 8.4 | `24f65f221c0c7266` | 24.73 |
| `detach` | `sofa_detach_seed0.pt` | 9.8 | `3da29bf5e50b7234` | 27.64 |
| `rung2` | `sofa_rung2_seed0.pt` | 10.4 | `afa3b5061b7907a3` | 27.33 |
| `rung2id` | `sofa_rung2id_seed0.pt` | 9.5 | `4bc01a2e3a46ef80` | 27.82 |
| *bike* | | | | |
| `official` | `bike_baseline_seed0.pt` | 43.8 | `fe2794615bb56f39` | 19.52 |
| `detach` | `bike_detach_seed0.pt` | 58.3 | `bcb40d4b7eb315e2` | 21.27 |
| `rung2` | `bike_rung2_seed0.pt` | 57.0 | `9fa289ca8e07fb07` | 21.16 |
| `rung2id` | `bike_rung2id_seed0.pt` | 46.7 | `ae7f0ea5f9430617` | 21.42 |
| *shrub* | | | | |
| `official` | `shrub_baseline_seed0.pt` | 212.4 | `b3001b2d5afca984` | 17.79 |
| `detach` | `shrub_detach_seed0.pt` | 218.7 | `d5d33bec3fb97971` | 17.69 |
| `rung2` | `shrub_rung2_seed0.pt` | 220.9 | `7a048eb782420296` | 18.23 |
| `rung2id` | `shrub_rung2id_seed0.pt` | 220.4 | `14f0a65a07d9e0f8` | 18.23 |

Note: The 20 checkpoints of seed 0 in the Release `v2.0` (commit ca1bd09), one per scene and main model, saved at step 9,999: file name, size in MiB, the first 16 hex digits of the file's sha256, and the run's bm PSNR on LOM's test views. bm PSNR: brightness-matched PSNR. ↑/↓: higher/lower is better. `download_pretrained.py` puts each file in its run folder and checks the full hash.  
