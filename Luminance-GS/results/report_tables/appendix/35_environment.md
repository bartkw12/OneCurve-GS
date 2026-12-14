**TABLE XXXV.** Hardware and Software

| Component | Version | Also checked against |
|:---|:---|:---|
| *Hardware and OS* | | |
| operating system | Windows 10 Pro 10.0.19045 | — |
| GPU | 1 × NVIDIA GeForce RTX 3080 Ti, 12 GB | — |
| GPU driver | 621.24 (supports CUDA up to 13.5) | — |
| *Software (one conda environment)* | | |
| Python | 3.9.25 | this run |
| PyTorch | 1.13.1 | pip freeze; this run |
| CUDA (PyTorch's build) | 11.7 | this run |
| gsplat (built from source) | 1.0.0 | pip freeze |
| NumPy | 1.24.3 | pip freeze; this run |
| Matplotlib (the figures) | 3.9.4 | pip freeze; this run |
| torchmetrics (SSIM, LPIPS) | 1.4.0 | pip freeze |

Note: The one PC that trained every run, as measured on 2026-12-08 (`environment/system.md`). "Also checked against": the version also equals the pip freeze of the same environment and, where loaded, the interpreter that built these tables.  
