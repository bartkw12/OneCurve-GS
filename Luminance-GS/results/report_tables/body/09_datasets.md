**TABLE IX.** Scenes and Data Sets

| Scene | Training views | Test views | Mean input level | Azimuth span (°) | u_k range, ±1 set | u_k range, ±2 set | Max error (stops) | Role |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---|
| buu | 22 | 3 | 0.091 | 43.8 | −0.95 to +0.95 | −1.91 to +1.91 | 0.036 | decides |
| chair | 43 | 5 | 0.051 | 50.0 | −0.98 to +0.98 | −1.95 to +1.95 | 0.102 | decides |
| sofa | 29 | 4 | 0.070 | 42.3 | −0.97 to +0.97 | −1.93 to +1.93 | 0.015 | decides |
| bike | 36 | 4 | 0.029 | 37.2 | −0.97 to +0.97 | −1.94 to +1.94 | 0.060 | decides |
| shrub | 30 | 5 | 0.032 | 59.1 | −0.97 to +0.97 | −1.93 to +1.93 | 0.086 | never decides |
| total | 160 | 21 |  |  |  |  |  |  |

Note: LOM's five scenes. Views: the training and test splits the loader reads. Mean input level: the training photos' mean on a 0–1 scale, before any gain. Azimuth span: the training cameras' range around the scene. u_k: the gain in stops applied to training view k in the ±1 and ±2 sets (a stratified draw, seed 701, the ±2 set doubling the ±1 draw; JPEG quality 100, 4:4:4); the test views and ground truth are unchanged. Max error: the largest realized |log2 ratio − u_k| over both sets. The overexposure set uses the same views. Photos are 500 × 375 pixels; the loader trains and scores at 374 × 499 (height × width).  
