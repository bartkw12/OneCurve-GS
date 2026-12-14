**TABLE XXXIV.** Every Training Configuration Field

| Field | Default | Our runs | Meaning (the code's comment) |
|:---|:---|:---|:---|
| `disable_viewer` | `True` | default | Disable viewer |
| `ckpt` | `None` | default | Path to the .pt file. If provide, it will skip training and render a video |
| `data_dir` | `a path` | per run | Path to the dataset |
| `exp_name` | `""` | all: low | Switch Conditions Here. overexposure: str = "over_exp"; varying exposure: str = "variance" |
| `method` | `""` | default | — |
| `data_factor` | `1` | default | Downsample factor for the dataset data_factor 8 for Mip360 dataset |
| `result_dir` | `a path` | per run | Directory to save results |
| `test_every` | `8` | default | Every N images there is a test image |
| `patch_size` | `None` | default | Random crop size for training  (experimental) |
| `global_scale` | `1.0` | default | A global scaler that applies to the scene size related parameters |
| `port` | `8080` | default | Port for the viewer server |
| `batch_size` | `1` | default | Batch size for training. Learning rates are scaled automatically |
| `steps_scaler` | `1.0` | default | A global factor to scale the number of training steps |
| `max_steps` | `10_000` | default | Number of training steps, max steps 10000 for LOM dataset training |
| `eval_steps` | `[5_000, 7_000, 10_000]` | default | Steps to evaluate the model |
| `save_steps` | `[5_000, 70_000, 10_000]` | default | Steps to save the model |
| `sh_degree` | `3` | default | Degree of spherical harmonics |
| `sh_degree_interval` | `1000` | default | Turn on another SH degree every this steps |
| `init_opa` | `0.1` | default | Initial opacity of GS |
| `ssim_lambda` | `0.2` | default | Weight for SSIM loss |
| `near_plane` | `0.01` | default | Near plane clipping distance |
| `far_plane` | `1e10` | default | Far plane clipping distance |
| `prune_opa` | `0.005` | default | GSs with opacity below this value will be pruned |
| `grow_grad2d` | `0.0002` | default | GSs with image plane gradient above this value will be split/duplicated |
| `grow_scale3d` | `0.01` | default | GSs with scale below this value will be duplicated. Above will be split |
| `prune_scale3d` | `0.1` | default | GSs with scale above this value will be pruned. |
| `refine_start_iter` | `500` | default | Start refining GSs after this iteration |
| `refine_stop_iter` | `8_000` | default | Stop refining GSs after this iteration |
| `reset_every` | `3000` | default | Reset opacities every this steps |
| `refine_every` | `100` | default | Refine GSs every this steps |
| `constrast_level` | `0.5` | default | Contrast Level |
| `packed` | `False` | default | Use packed mode for rasterization, this leads to less memory usage but slightly slower. |
| `sparse_grad` | `False` | default | Use sparse gradients for optimization. (experimental) |
| `absgrad` | `False` | default | Use absolute gradient for pruning. This typically requires larger --grow_grad2d, e.g., 0.0008 or 0.0006 |
| `antialiased` | `False` | default | Anti-aliasing in rasterization. Might slightly hurt quantitative metrics. |
| `random_bkgd` | `False` | default | Use random background for training to discourage transparency |
| `pose_opt` | `False` | default | Enable camera optimization. |
| `pose_opt_lr` | `1e-5` | default | Learning rate for camera optimization |
| `pose_opt_reg` | `1e-6` | default | Regularization for camera optimization as weight decay |
| `pose_noise` | `0.0` | default | Add noise to camera extrinsics. This is only to test the camera pose optimization. |
| `app_opt` | `False` | default | Enable appearance optimization. (experimental) |
| `app_embed_dim` | `16` | default | Appearance embedding dimension |
| `app_opt_lr` | `1e-3` | default | Learning rate for appearance optimization |
| `app_opt_reg` | `1e-6` | default | Regularization for appearance optimization as weight decay |
| `depth_loss` | `False` | default | Enable depth loss. (experimental) |
| `depth_lambda` | `1e-2` | default | Weight for depth loss |
| `tb_every` | `100` | default | Dump information to tensorboard every this steps |
| `tb_save_image` | `False` | default | Save training images to tensorboard |
| `seed` | `42` | per run | Random seed (the original code hard-codes 42) |
| `detach_pseudo_target` | `False` | `detach`: True | Detach the pseudo-enhanced target so the enhancement loss stops training the curve |
| `diagnostics` | `False` | all: True | Rung 0 diagnostics: loss components, per-view curve snapshots, pseudo-target analysis |
| `diag_steps` | `[1, 500, 1000, 2000, 3000, 4000, 5000, 7000, 10_000]` | default | Steps (1-indexed, like eval_steps) at which to snapshot every training view's curve |
| `freeze_color_basis`<sup>a</sup> | `False` | default | Rung 0.5: keep the per-view color basis at its RGB init; the curve is still trained by the enhancement loss |
| `detach_curve_in_target`<sup>a</sup> | `False` | default | Rung 0.5: the enhancement loss stops training the curve but still trains the color basis |
| `grad_check`<sup>a</sup> | `False` | default | At the first step, print which parameters receive gradient from the enhancement loss (smoke tests only) |
| `rescore_run`<sup>a</sup> | `None` | default | Rung 0.5 re-scoring: a finished run folder to score (its final ckpt and curve_state.pt) instead of training |
| `ref_depth_run`<sup>a</sup> | `None` | default | Run folder whose splats give the depth and alpha for the consistency warp (default: the run itself) |
| `dark_branch`<sup>a</sup> | `"shared"` | default | M2: dark branch. "shared" is the official code: one dark render serves every view. Otherwise view k's dark render is scaled by 2^{-s_k} before loss_regress_low, with s_k from "measured" (log2(m_bar/m_k), geometric mean, fixed), "model" (Rung 2's own s_k, stop-gradient) or "gains" (the set's true gains; diagnosis only) |
| `curve_model`<sup>a</sup> | `"official"` | `rung2`: rung2; `rung2id`: rung2 | M2 part C: curve model. "official" is the official code (255-entry curve, bias and shape networks, color basis). "rung2": one shared monotone curve F plus one exposure s_k per training view, L_k(x) = F(min(1, 2^{s_k} x)) on R, G and B (rung2.py; Implementation_guides/M2_rung2_plan.md, 2.2). The rung2_* flags act only with "rung2". |
| `rung2_knots`<sup>a</sup> | `32` | default | Rung 2: segments of F, knot spacing, F init (cdf: the views' shifted HE-CDFs aligned by s_k), s_k init |
| `rung2_knot_spacing`<sup>a</sup> | `"quadratic"` | default | — |
| `rung2_F_init`<sup>a</sup> | `"cdf"` | `rung2id`: identity | — |
| `rung2_s_init`<sup>a</sup> | `"measured"` | default | — |
| `rung2_attach`<sup>a</sup> | `"none"` | default | Rung 2: gradient from the enhancement loss into the curve. "none": detached (default); "s": into s_k only (the H3 ablation); "all": into F and s_k |
| `rung2_prior`<sup>a</sup> | `"F"` | default | Rung 2: shape-prior term of the curve loss (decided 2026-11-13): the official 0.5[mse(p, X) + 0.01 mse(p, T_k)] with one learned global gamma, p = x^gamma, on the shared F ("F"), on each view's composed curve ("composed", the official form) or none ("none", the plan's first draft; an M5 ablation) |
| `rung2_smooth_lambda`<sup>a</sup> | `0.1` | default | Rung 2: weight of the first-difference smoothness term (the official lambda_smooth) |
| `rung2_lr_F`<sup>a</sup> | `1e-2` | default | Rung 2: Adam learning rates of F (with the prior's gamma) and of the s_k; no weight decay; decayed to 1% |
| `rung2_lr_s`<sup>a</sup> | `1e-3` | default | — |
| `rung2_color`<sup>b</sup> | `"rgb"` | default | E5 (Implementation_guides/E5_luminance_plan.md): how Rung 2's curve maps a pixel. "rgb": on R, G and B separately (default). "luminance": on the channel-mean gray Y, each channel scaled by L_k(Y) / Y (keeps hue and saturation); F, s_k and the curve loss are unchanged. Needs --curve_model rung2. E7 (E7_E8_V1_plan.md section 4): "mix" = 0.5 rgb + 0.5 luminance (rung2.MIX, fixed); the diagnostics' projected input stays per channel |
| `rung3_zones`<sup>b</sup> | `1` | default | M6 (Implementation_guides/M6_rung3_plan.md; pre-registered 2026-11-26): Rung 3. 1 = Rung 2 (no Rung 3 code runs); 2 = two shared curves mixed per pixel by fixed brightness-zone weights (rung3.py; variant rung3). Needs --curve_model rung2 with the identity init; rung3_blur = the guide's block size in pixels |
| `rung3_blur`<sup>b</sup> | `16` | default | — |
| `rung3_target`<sup>b</sup> | `"zone"` | default | M6b (Implementation_guides/M6b_rung3b_plan.md; pre-registered 2026-12-02): Rung 3b, with --rung3_zones 2 only. rung3_target: "zone" = M6's zone-wise HE targets; "anchored" = each raised to the power that gives its zone the global target's mean brightness (variant rung3b). rung3_curves: "free" = one curve per zone (M6); "tied" = one curve shared by both zones (the control rung3bt). Strings, not bools, so rescore_runs can pass them as --flag value |
| `rung3_curves`<sup>b</sup> | `"free"` | default | — |

Note: All 73 fields of the trainer's `Config`, with the default and the values our runs set, read from the saved configuration of every LOM run of the four main models (60 runs). Default: every run uses the default; per run: the data and result folders and the seed. Meaning: the field's comment in the code, as written (upstream comments included, spelling made American); in a comment, rung2_*: every flag whose name starts with rung2_.  
<sup>a</sup> Not in the saved configuration of the `official` and `detach` runs, whose code predated the flag; the default is the official code's behavior.  
<sup>b</sup> Added after these runs (for the color variants and the zone curves); not in any of the four models' saved configurations, so all of them ran with the default behavior.  
