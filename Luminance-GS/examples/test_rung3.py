"""Unit tests for rung3.py (Implementation_guides/M6_rung3_plan.md section 3, tests 1 and 2). CPU, plain asserts.

    python test_rung3.py          (from Luminance-GS/examples, luminancegs env): the unit tests (test 1)
    python test_rung3.py --cuda   the CUDA op check (test 2): the convex mix and the moved buffers on the GPU

Test 1's items, in plan order: M = 1 is Rung 2 bit for bit (1); two equal curves with constant weights 1/2 are Rung 2
(2); the weights (3); monotone per pixel (4); the histogram against torch.histc on synthetic levels and on three real
training photos (5); exposure invariance of the guide (6); gradients (7). Added with the code: build determinism, the
state and the refusals (8); the loss's share weighting and its batch mean (9).

M6b (Implementation_guides/M6b_rung3b_plan.md section 3, tests 1 and 2): the defaults are M6 bit for bit (10); M6's zone
targets decompose the global target (11); the anchoring is exact, on synthetic photos and on buu's training photos,
which reproduce step 0's betas (12); equal zones give beta = 1 and Rung 2 (13); tied curves with M6's targets have Rung
2's gradients (14) and with anchored targets fit sum_m pi_m T*_m (15); empty zones, a missing root, refusals,
determinism, the state and the loss parts (16). --cuda adds the anchored and tied configurations.
"""

import math
import sys
import traceback

import numpy as np
import torch

from losses import HistogramPriorLoss
from rung2 import ExposureCurve, curve_loss, hist_target, init_heights, make_knots
from rung3 import (MIN_ZONE_GAP, ZoneExposureCurve, anchor_beta, anchor_targets, anchor_view, build_zones, centres,
                   guide, hist_bins, lit_weight, zone_constants, zone_histograms, zone_mean, zone_targets)

K = 32
H, W = 100, 130  # not multiples of 16 or 4, as the real photos (374 x 499) are not


def _gen(seed):
    return torch.Generator().manual_seed(seed)


def _photos(n=5, seed=0, h=H, w=W):
    """Dark 8-bit test photos: a shadowed left half and a lit right half, textured colour, a saturated red patch, and a
    different exposure per view."""
    g = _gen(seed)
    yy, xx = torch.meshgrid(torch.linspace(0, 1, h), torch.linspace(0, 1, w), indexing="ij")
    light = 0.03 + 0.12 * torch.sigmoid((xx - 0.5) * 12)
    gains = 2.0 ** (0.6 * torch.rand(n, generator=g) - 0.3)
    out = []
    for k in range(n):
        refl = 0.4 + 0.6 * torch.rand(h, w, 3, generator=g)
        refl[20:40, 30:60] = torch.tensor([0.9, 0.2, 0.1])
        x = torch.clamp(light[..., None] * refl * gains[k], 0, 1)
        out.append((torch.round(x * 255) / 255)[None].float())
    return out


def _s_init(images):
    """As Runner.measure_exposures: log2(m_bar / m_k), geometric mean, float32."""
    m = np.array([float(img.mean()) for img in images])
    return torch.tensor(np.log2(m).mean() - np.log2(m), dtype=torch.float32)


def _pair(images, zones, seed=0, s_scale=0.3, blur=16):
    """A Rung 3 model and a Rung 2 model (prior F) with the same random F (every zone), s and gamma."""
    s0 = _s_init(images)
    zd = build_zones(images, s0, blur, zones)
    knots = make_knots(K, "quadratic")
    z = ZoneExposureCurve(knots, init_heights("identity", knots), s0, zd, blur=blur)
    r = ExposureCurve(knots, init_heights("identity", knots), s0, prior="F")
    g = _gen(seed)
    with torch.no_grad():
        th, ds = torch.randn(K, generator=g), s_scale * torch.randn(len(images), generator=g)
        z.theta.copy_(th.repeat(z.M, 1))
        r.theta.copy_(th)
        z.s.add_(ds)
        r.s.add_(ds)
        z.rho.fill_(math.log(0.2))
        r.rho.fill_(math.log(0.2))
    z.project_gauge()
    r.project_gauge()
    return z, r, zd


def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False


# ------------------------------------------------------------------ test 1, the plan's items
def test_1_m1_is_rung2():
    """With one zone (weight 1 everywhere): zone targets, composed curves, pseudo-targets and the curve loss equal
    Rung 2's bit for bit (torch.equal)."""
    images = _photos()
    z, r, zd = _pair(images, zones=1)
    hp = HistogramPriorLoss()
    assert z.M == 1 and bool((zd["shares"] == 1.0).all()), "one zone: shares are not exactly 1"
    for k, img in enumerate(images):
        target = hist_target(hp.compute_histogram_equalization(img))
        assert torch.equal(z.zone_targets[k:k + 1, 0], target), f"view {k}: zone target differs from Rung 2's"
        assert torch.equal(z.composed_curves(k)[:, 0].detach(), r.composed_curve(k).detach()), \
            f"view {k}: composed curve differs"
        assert torch.equal(z.map_pixels(img, k), r.map_pixels(img, k)), f"view {k}: pseudo-target differs"
        for step, exp in ((0, "low"), (3000, "low"), (3000, "over_exp")):
            tz, pz = z.loss(z.composed_curves(k), z.zone_targets[k:k + 1], z.zone_shares[k:k + 1], step, exp, 0.1)
            tr, pr = r.loss(r.composed_curve(k), target, step, exp, 0.1)
            assert torch.equal(tz, tr), f"view {k}, step {step}, {exp}: loss {float(tz)!r} vs {float(tr)!r}"
            for key in ("cdf", "pseudo", "smooth"):
                assert torch.equal(pz[key], pr[key]), f"view {k}, step {step}: part {key} differs"
            assert pz["w_cdf"] == pr["w_cdf"], f"view {k}, step {step}: w_cdf differs"


def test_2_equal_curves_half_weights():
    """F_sh = F_lit = F and w = 1/2 everywhere give Rung 2's pseudo-target and loss (to 1e-6)."""
    images = _photos(seed=1)
    z, r, _ = _pair(images, zones=2, seed=1)
    half = 0.5 * torch.ones(len(images), 2, H, W)
    zc = zone_constants(images, half)
    z.weights = half
    hp = HistogramPriorLoss()
    err_px = err_loss = 0.0
    for k, img in enumerate(images):
        err_px = max(err_px, float((z.map_pixels(img, k) - r.map_pixels(img, k)).abs().max()))
        target = hist_target(hp.compute_histogram_equalization(img))
        tz, _ = z.loss(z.composed_curves(k), zc["targets"][k:k + 1], zc["shares"][k:k + 1], 3000, "low", 0.1)
        tr, _ = r.loss(r.composed_curve(k), target, 3000, "low", 0.1)
        err_loss = max(err_loss, abs(float(tz) - float(tr)))
    assert err_px <= 1e-6, f"pseudo-targets differ by {err_px:.2e}"
    assert err_loss <= 1e-6, f"losses differ by {err_loss:.2e}"
    print(f"    w = 1/2, equal curves: pseudo-target max |diff| {err_px:.1e}, loss max |diff| {err_loss:.1e}")


def test_3_weights():
    """Non-negative, summing to 1, exactly 0 below c_1 and 1 above c_2; the lit zone is the lit half; shares sum to 1."""
    images = _photos(seed=2)
    s0 = _s_init(images)
    zd = build_zones(images, s0, 16)
    w = zd["weights"]
    assert w.shape == (len(images), 2, H, W), f"weights shape {tuple(w.shape)}"
    assert float(w.min()) >= 0.0, "a negative weight"
    err = float((w.sum(1) - 1).abs().max())
    assert err <= 1e-6, f"weights sum to 1 only within {err:.2e}"
    gs = [guide(img, float(s), 16) for img, s in zip(images, s0)]
    c1, c2 = centres(gs)
    assert torch.equal(zd["centres"], torch.tensor([c1, c2], dtype=torch.float64)), "stored centres differ"
    assert c2 - c1 >= MIN_ZONE_GAP, f"c_2 - c_1 = {c2 - c1:.3f}"
    for k, g in enumerate(gs):
        wl = w[k, 1]
        assert bool((wl[g <= c1] == 0).all()) and bool((wl[g >= c2] == 1).all()), f"view {k}: not 0 / 1 outside"
        assert float(wl[:, W // 2:].mean()) > float(wl[:, :W // 2].mean()) + 0.3, f"view {k}: lit zone is not the lit half"
    assert float((zd["shares"].sum(1) - 1).abs().max()) <= 1e-6, "zone shares do not sum to 1"
    print(f"    centres {255 * 2 ** c1:.2f} / {255 * 2 ** c2:.2f} (x255), c_2 - c_1 = {c2 - c1:.3f} stops; "
          f"mean shares {zd['shares'].mean(0).tolist()}")


def test_4_monotone():
    """For random curves and fixed per-pixel weights, the output never decreases as a channel rises (float64, dense
    sweep); black maps to 0; 1 maps to 1 when s_k >= 0 and below 1 when s_k < 0."""
    images = _photos(n=4, seed=3)
    z, _, _ = _pair(images, zones=2, seed=3, s_scale=0.6)
    z = z.double()
    g = _gen(4)
    with torch.no_grad():
        z.theta.copy_(1.5 * torch.randn(2, K, generator=g, dtype=torch.float64))
    rows, L = 6, 20_001
    w_lit = torch.rand(rows, 1, generator=g, dtype=torch.float64).expand(rows, L)  # one weight per row (= pixel)
    z.weights = torch.stack([1 - w_lit, w_lit])[None].expand(z.N, 2, rows, L).contiguous()
    sweep = torch.linspace(0, 1, L, dtype=torch.float64)
    worst = 0.0
    for c in range(3):
        px = torch.rand(1, rows, 1, 3, generator=g, dtype=torch.float64).expand(1, rows, L, 3).clone()
        px[..., c] = sweep
        for k in range(z.N):
            out = z.map_pixels(px, k)[..., c]
            worst = min(worst, float(torch.diff(out, dim=-1).min()))
    assert worst >= -1e-12, f"the output decreases somewhere (smallest step {worst:.2e})"
    s = z.s.detach()
    assert bool((s > 0).any()) and bool((s < 0).any()), "test needs views with s_k > 0 and s_k < 0"
    for k in range(z.N):
        black = z.map_pixels(torch.zeros(1, rows, L, 3, dtype=torch.float64), k)
        white = z.map_pixels(torch.ones(1, rows, L, 3, dtype=torch.float64), k)
        assert float(black.abs().max()) == 0.0, f"view {k}: black is not black"
        if float(s[k]) >= 0:
            assert float((white - 1).abs().max()) <= 1e-12, f"view {k} (s >= 0): 1 does not map to 1"
        else:
            assert float(white.max()) < 1.0, f"view {k} (s < 0): 1 maps to 1"


def test_5_histogram():
    """All-ones weights reproduce torch.histc's counts exactly and compute_histogram_equalization's target, on bin-edge
    levels and on three real training photos."""
    hp = HistogramPriorLoss()

    def check(img, tag):
        grey = torch.mean(torch.nn.functional.interpolate(img.permute(0, 3, 1, 2), scale_factor=0.25), dim=1).flatten()
        want = torch.histc(grey, bins=255, min=0.0, max=1.0)
        hists, shares = zone_histograms(img, torch.ones(1, *img.shape[1:3]))
        assert torch.equal(hists[0], want), f"{tag}: counts differ in {int((hists[0] != want).sum())} bins"
        assert float(shares[0]) == 1.0, f"{tag}: share {float(shares[0])}"
        assert torch.equal(zone_targets(hists)[0], hist_target(hp.compute_histogram_equalization(img))[0]), \
            f"{tag}: target differs"

    # 4 x 4 blocks of one value each, so the 1/4-size nearest sampling sees every value: every grey level l/255, grey
    # means of random level triples (values like (l1 + l2 + l3) / 765 sit on or near bin edges), 0 and 1
    g = _gen(5)
    lv = torch.arange(256, dtype=torch.float32) / 255
    vals = torch.cat([lv[:, None].expand(256, 3), torch.randint(0, 256, (3840, 3), generator=g).float() / 255])
    img = vals.view(64, 64, 3).repeat_interleave(4, 0).repeat_interleave(4, 1)[None]
    check(img, "bin-edge levels")
    pos, keep = hist_bins(torch.tensor([0.0, 1 / 255, 254 / 255, 1.0, 1.5, -0.1]))
    assert pos[:4].tolist() == [0, 1, 254, 254] and keep.tolist() == [True] * 4 + [False] * 2, \
        f"bins of edge values {pos.tolist()}, kept {keep.tolist()}"
    from rung2_preview import load_set
    d = load_set("buu", "lom")
    for i in (0, len(d["images"]) // 2, len(d["images"]) - 1):
        check(d["images"][i], f"buu view {d['names'][i]}")
    print(f"    histc counts and targets equal on 4096 edge levels and 3 real photos ({tuple(d['images'][0].shape[1:3])})")


def test_6_exposure_invariance():
    """Scaling a photo by 2^u and its s_init by -u leaves the guide and the weights unchanged (to 1e-6; no clipping).
    The guide is float32, so it agrees to about one ulp (4.8e-7 at |g| in [4, 8)); the weights scale that by
    1 / (c_2 - c_1), so the centres come from the structured test photos (about 2 stops apart; the LOM scenes have
    0.62 to 1.34), not from a noise image whose blurred guide is nearly constant."""
    images = _photos(seed=6)
    c1, c2 = centres([guide(img, float(s), 16) for img, s in zip(images, _s_init(images))])
    s, u = 0.4, 0.7  # brightest level about 0.18, so 2^0.4 x 0.18 < 1 and 2^0.7 x 0.18 < 1: nothing clips
    err_g = err_w = 0.0
    for img in images:
        g1, g2 = guide(img, s, 16), guide(img * 2 ** u, s - u, 16)
        err_g = max(err_g, float((g1 - g2).abs().max()))
        err_w = max(err_w, float((lit_weight(g1, c1, c2) - lit_weight(g2, c1, c2)).abs().max()))
    assert err_g <= 1e-6 and err_w <= 1e-6, f"guide differs by {err_g:.2e}, weights by {err_w:.2e}"
    print(f"    guide max |diff| {err_g:.1e}, weights max |diff| {err_w:.1e} (c_2 - c_1 = {c2 - c1:.2f} stops)")


def test_7_gradients():
    """map_pixels never carries gradient; the loss trains both curves, s_k (only that view's) and rho; the zone
    constants are buffers without gradient."""
    images = _photos(seed=7)
    z, _, _ = _pair(images, zones=2, seed=7)
    z = z.double()
    k = 1
    assert not z.map_pixels(images[k].double(), k).requires_grad, "the pseudo-target carries gradient"
    for name in ("weights", "zone_targets", "zone_shares", "centres"):
        assert not getattr(z, name).requires_grad, f"{name} requires gradient"
    assert bool((z.zone_shares[k] > 0.05).all()), "test view needs both zones"
    loss, _ = z.loss(z.composed_curves(k), z.zone_targets[k:k + 1], z.zone_shares[k:k + 1], 3000, "low", 0.1)
    loss.backward()
    assert bool((z.theta.grad.abs().amax(dim=1) > 0).all()), "a curve gets no gradient"
    others = [i for i in range(z.N) if i != k]
    assert float(z.s.grad[k]) != 0.0 and float(z.s.grad[others].abs().max()) == 0.0, "wrong s gradient"
    assert float(z.rho.grad.abs()) > 0, "rho gets no gradient"


# ------------------------------------------------------------------ added with the code
def test_8_build_state_refusals():
    images = _photos(seed=8)
    s0 = _s_init(images)
    a, b = build_zones(images, s0, 16), build_zones(images, s0, 16)
    for key in a:
        assert torch.equal(a[key], b[key]), f"build_zones is not deterministic in {key}"
    z, _, _ = _pair(images, zones=2, seed=8)
    n = len(images)
    assert z.n_params() == 2 * K + n + 1 == sum(p.numel() for p in z.parameters()), f"n_params {z.n_params()}"
    assert sum(p.numel() for p in z.f_params()) == 2 * K + 1, "f_params is not theta and rho"
    assert z.strictly_increasing(), "curves are not strictly increasing"
    summ = z.summary()
    assert summ["zones"] == 2 and len(summ["heights_zones"]) == 2 and len(summ["zone_shares"]) == n
    assert "heights" not in summ and "F_grid" not in summ, "single-curve keys in the Rung 3 summary"
    for attr in ("F", "heights", "composed_curve"):
        assert not hasattr(z, attr), f"Rung 3 model has Rung 2's {attr}: a Rung 2 reader would not stop"
    sd = z.state_dict()
    assert {"centres", "zone_targets", "zone_shares", "theta", "s", "rho"} <= set(sd) and "weights" not in sd, \
        f"state keys {sorted(sd)}"
    knots = make_knots(K, "quadratic")
    z2 = ZoneExposureCurve(knots, init_heights("identity", knots), s0, a)
    z2.load_state_dict(sd)
    assert torch.equal(z2.zone_heights(), z.zone_heights()) and torch.equal(z2.s, z.s), "state round trip"
    assert _raises(lambda: ExposureCurve(knots, init_heights("identity", knots), s0, prior="F").load_state_dict(sd),
                   RuntimeError), "a Rung 2 model accepted a Rung 3 state"
    flat = [torch.full((1, H, W, 3), 0.05) for _ in range(3)]
    assert _raises(lambda: build_zones(flat, torch.zeros(3), 16)), "constant photos accepted (c_2 - c_1 = 0)"
    assert _raises(lambda: build_zones(images[:2] + [images[2][:, :-1]], s0[:3], 16)), "mixed sizes accepted"
    assert _raises(lambda: build_zones(images, s0[:-1], 16)), "photo and exposure counts differ, accepted"
    assert _raises(lambda: build_zones(images, s0, 200)), "a blur larger than the photo accepted"
    assert _raises(lambda: build_zones(images, s0, 16, zones=3)), "three zones accepted"
    assert _raises(lambda: z.map_pixels(images[0], 0, "s")), "attach s accepted"
    assert _raises(lambda: z.map_pixels(images[0], 0, "none", "luminance")), "luminance accepted"
    assert _raises(lambda: z.map_pixels(images[0][:, :50], 0)), "pixels of another size accepted"
    assert _raises(lambda: ZoneExposureCurve(knots, init_heights("identity", knots), s0, a, prior="none")), \
        "prior none accepted"


def test_9_loss_weighting_and_batch():
    """Per view the loss is sum_m pi_m curve_loss(zone m); over several views it is the mean of the single-view losses."""
    images = _photos(seed=9)
    z, _, _ = _pair(images, zones=2, seed=9)
    with torch.no_grad():
        z.theta[1].add_(0.5 * torch.randn(K, generator=_gen(10)))  # two different curves
    k = 2
    curves = z.composed_curves(k)
    shares = torch.tensor([[0.25, 0.75]])
    total, parts = z.loss(curves, z.zone_targets[k:k + 1], shares, 3000, "low", 0.1)
    p, Fg = z.prior_curve(), z.F_zones(z.grid)
    want = sum(w * curve_loss(curves[:, m], z.zone_targets[k:k + 1, m], 3000, "low", 0.1, prior=p,
                              prior_x=Fg[m][None])[0] for m, w in enumerate((0.25, 0.75)))
    assert abs(float(total) - float(want)) <= 1e-7, f"share weighting: {float(total)} vs {float(want)}"
    assert set(parts) == {"cdf", "pseudo", "smooth", "w_cdf"}, f"parts keys {sorted(parts)}"
    views = torch.arange(z.N)
    batch, _ = z.loss(z.composed_curves(views), z.zone_targets, z.zone_shares, 3000, "low", 0.1)
    single = np.mean([float(z.loss(z.composed_curves(i), z.zone_targets[i:i + 1], z.zone_shares[i:i + 1], 3000,
                                   "low", 0.1)[0]) for i in range(z.N)])
    assert abs(float(batch) - single) <= 1e-6, f"batch loss {float(batch)} vs mean of single views {single}"


# ------------------------------------------------------------------ M6b (Rung 3b): anchored targets and tied curves
M6_STATE_KEYS = {"knots", "grid", "s_init", "centres", "zone_targets", "zone_shares", "theta", "s", "rho"}
STEP_EXPS = ((0, "low"), (3000, "low"), (3000, "over_exp"))


def _pair_m6b(images, target="zone", curves="free", seed=0, s_scale=0.3, blur=16):
    """A Rung 3 model with the given target and curves and a Rung 2 model (prior F) with the same random F (in every
    theta row), s and gamma; and the zone constants."""
    s0 = _s_init(images)
    zd = build_zones(images, s0, blur, 2, target)
    knots = make_knots(K, "quadratic")
    z = ZoneExposureCurve(knots, init_heights("identity", knots), s0, zd, blur=blur, curves=curves, target=target)
    r = ExposureCurve(knots, init_heights("identity", knots), s0, prior="F")
    g = _gen(seed)
    with torch.no_grad():
        th, ds = torch.randn(K, generator=g), s_scale * torch.randn(len(images), generator=g)
        z.theta.copy_(th.repeat(z.theta.shape[0], 1))
        r.theta.copy_(th)
        z.s.add_(ds)
        r.s.add_(ds)
        z.rho.fill_(math.log(0.2))
        r.rho.fill_(math.log(0.2))
    z.project_gauge()
    r.project_gauge()
    return z, r, zd


def _grads(model, loss):
    """The gradients of (theta, s, rho), with theta flattened (a tied theta [1, K] compares with Rung 2's [K])."""
    for p in (model.theta, model.s, model.rho):
        p.grad = None
    loss.backward()
    return [model.theta.grad.detach().reshape(-1).clone(), model.s.grad.detach().clone(), model.rho.grad.detach().clone()]


def _real_buu():
    from rung2_preview import load_set
    return load_set("buu", "lom")


def test_10_defaults_unchanged():
    """target "zone" and curves "free" are M6: build_zones' dict and the model's parameters, state keys and curves."""
    images = _photos(seed=10)
    s0 = _s_init(images)
    a, b = build_zones(images, s0, 16), build_zones(images, s0, 16, 2, "zone")
    assert list(a) == list(b) == ["weights", "targets", "shares", "centres"], f"keys {list(a)} / {list(b)}"
    for key in a:
        assert torch.equal(a[key], b[key]), f"target='zone' changes {key}"
    z, _, _ = _pair(images, zones=2, seed=10)
    z2, _, _ = _pair_m6b(images, "zone", "free", seed=10)
    assert z.theta.shape == (2, K) and set(z.state_dict()) == M6_STATE_KEYS, f"state keys {sorted(z.state_dict())}"
    assert torch.equal(z.zone_heights(), z2.zone_heights()) and torch.equal(z.zone_targets, z2.zone_targets)
    summ = z.summary()
    assert summ["target"] == "zone" and summ["curves"] == "free" and "zone_betas" not in summ, f"summary {summ.keys()}"


def test_11_decomposition():
    """M6's zone targets decompose the global target: sum_m pi_k,m T_k,m = T_k within 1e-6 (synthetic and buu)."""
    hp = HistogramPriorLoss()
    worst = {}
    for tag, images, s0 in (("synthetic", _photos(seed=11), None), ("buu", None, None)):
        if tag == "buu":
            d = _real_buu()
            images, s0 = d["images"], d["s0"]
        s0 = _s_init(images) if s0 is None else s0
        zd = build_zones(images, s0, 16)
        err = 0.0
        for k, img in enumerate(images):
            t = hist_target(hp.compute_histogram_equalization(img))[0]
            mix = (zd["shares"][k][:, None].double() * zd["targets"][k].double()).sum(0)
            err = max(err, float((mix - t.double()).abs().max()))
        worst[tag] = err
    assert all(v <= 1e-6 for v in worst.values()), f"sum_m pi_m T_m differs from T: {worst}"
    print("    max |sum_m pi_m T_m - T|: " + ", ".join(f"{k} {v:.1e}" for k, v in worst.items()))


def test_12_anchoring():
    """Every view and zone: |mu(T*) - mu(T)| < 1e-9 in float64 (1e-6 for the stored float32 buffer); T*(0) = 0; T*
    non-decreasing in [0, 1]; T* = 1 where M6's target is 1; the build's betas are anchor_view's. On buu's training
    photos the betas reproduce step 0's medians and ranges (log, 2026-12-01; plan 1.3)."""
    cases = [("synthetic", _photos(seed=12), None)]
    d = _real_buu()
    cases.append(("buu", d["images"], d["s0"]))
    for tag, images, s0 in cases:
        s0 = _s_init(images) if s0 is None else s0
        zm6 = build_zones(images, s0, 16)
        za = build_zones(images, s0, 16, 2, "anchored")
        assert torch.equal(za["weights"], zm6["weights"]) and torch.equal(za["shares"], zm6["shares"])
        assert za["betas"].shape == (len(images), 2) and za["betas"].dtype == torch.float64
        e64 = e32 = 0.0
        for k, img in enumerate(images):
            ts, betas, goals = anchor_view(img, zm6["weights"][k], zm6["targets"][k])
            hz = zone_histograms(img, zm6["weights"][k])[0].double().numpy()
            assert np.array_equal(betas, za["betas"][k].numpy()), f"{tag} view {k}: build and anchor_view betas differ"
            t6 = zm6["targets"][k].double().numpy()
            for m in range(2):
                assert np.isfinite(goals[m]) and betas[m] > 0, f"{tag} view {k} zone {m}: beta {betas[m]}"
                e64 = max(e64, abs(zone_mean(hz[m], ts[m]) - goals[m]))
                e32 = max(e32, abs(zone_mean(hz[m], za["targets"][k, m].double().numpy()) - goals[m]))
                assert ts[m, 0] == 0.0 and bool((np.diff(ts[m]) >= 0).all()), f"{tag} view {k} zone {m}: T* shape"
                assert ts[m].min() >= 0.0 and ts[m].max() <= 1.0, f"{tag} view {k} zone {m}: T* outside [0, 1]"
                assert bool((ts[m][t6[m] == 1.0] == 1.0).all()), f"{tag} view {k} zone {m}: T* < 1 where T = 1"
        assert e64 < 1e-9 and e32 < 1e-6, f"{tag}: zone-mean error {e64:.1e} (float64), {e32:.1e} (float32)"
        b = za["betas"].numpy()
        print(f"    {tag}: |mu(T*) - mu(T)| max {e64:.1e} (float64), {e32:.1e} (float32); beta_sh median "
              f"{np.median(b[:, 0]):.2f} ({b[:, 0].min():.2f}-{b[:, 0].max():.2f}), beta_lit median {np.median(b[:, 1]):.2f} "
              f"({b[:, 1].min():.2f}-{b[:, 1].max():.2f})")
        if tag == "buu":  # step 0 (2026-12-01): 1.99 (1.72-2.81) and 0.37 (0.33-0.41)
            want = [(1.99, 1.72, 2.81), (0.37, 0.33, 0.41)]
            got = [(np.median(b[:, m]), b[:, m].min(), b[:, m].max()) for m in range(2)]
            assert all(abs(g - w) <= 0.005 for gm, wm in zip(got, want) for g, w in zip(gm, wm)), \
                f"buu betas {got} differ from step 0's {want}"


def test_13_equal_zones():
    """Weights 1/2 everywhere give beta = 1 (to 1e-6), and two equal curves on the anchored targets are Rung 2's
    pseudo-target and loss (to 1e-6)."""
    images = _photos(seed=13)
    half = 0.5 * torch.ones(len(images), 2, H, W)
    zc = zone_constants(images, half)
    t_star, betas = anchor_targets(images, half, zc["targets"])
    assert float((betas - 1).abs().max()) <= 1e-6, f"betas differ from 1 by {float((betas - 1).abs().max()):.1e}"
    z, r, _ = _pair(images, zones=2, seed=13)
    z.weights = half
    hp = HistogramPriorLoss()
    err_px = err_loss = 0.0
    for k, img in enumerate(images):
        err_px = max(err_px, float((z.map_pixels(img, k) - r.map_pixels(img, k)).abs().max()))
        target = hist_target(hp.compute_histogram_equalization(img))
        tz, _ = z.loss(z.composed_curves(k), t_star[k:k + 1], zc["shares"][k:k + 1], 3000, "low", 0.1)
        tr, _ = r.loss(r.composed_curve(k), target, 3000, "low", 0.1)
        err_loss = max(err_loss, abs(float(tz) - float(tr)))
    assert err_px <= 1e-6 and err_loss <= 1e-6, f"pseudo-targets differ by {err_px:.1e}, losses by {err_loss:.1e}"
    print(f"    w = 1/2: beta max |beta - 1| {float((betas - 1).abs().max()):.1e}; loss max |diff| {err_loss:.1e}")


def _tied_against_rung2(target, seed):
    """Tied curves on the given targets against a Rung 2 model on T_bar = sum_m pi_m T_m (Rung 2's own target when the
    targets are M6's): the pseudo-target, the gradients of theta, s and rho, and the loss difference before and after a
    parameter change (a constant). Returns the worst relative gradient gap and the worst constant drift."""
    images = _photos(seed=seed)
    z, r, zd = _pair_m6b(images, target, "tied", seed=seed)
    assert z.theta.shape == (1, K) and z.n_params() == K + len(images) + 1 == sum(p.numel() for p in z.parameters())
    hp = HistogramPriorLoss()
    g_gap = drift = px = 0.0
    for k, img in enumerate(images):
        px = max(px, float((z.map_pixels(img, k) - r.map_pixels(img, k)).abs().max()))
        if target == "zone":
            t_bar = hist_target(hp.compute_histogram_equalization(img))
        else:
            t_bar = (z.zone_shares[k][:, None] * z.zone_targets[k]).sum(0, keepdim=True)
        for step, exp in STEP_EXPS:
            diffs = []
            for change in (False, True):
                if change:
                    with torch.no_grad():
                        dth = 0.3 * torch.randn(K, generator=_gen(seed + 100 + k))
                        z.theta.add_(dth)
                        r.theta.add_(dth)
                lz, pz = z.loss(z.composed_curves(k), z.zone_targets[k:k + 1], z.zone_shares[k:k + 1], step, exp, 0.1)
                lr, _ = r.loss(r.composed_curve(k), t_bar, step, exp, 0.1)
                assert set(pz) == {"cdf", "pseudo", "smooth", "w_cdf"}, f"parts keys {sorted(pz)}"
                diffs.append(float(lz) - float(lr))
                for a, b in zip(_grads(z, lz), _grads(r, lr)):
                    g_gap = max(g_gap, float((a - b).abs().max()) / max(1.0, float(b.abs().max())))
            drift = max(drift, abs(diffs[1] - diffs[0]))
    return px, g_gap, drift


def test_14_tied_is_rung2():
    """Tied curves with M6's zone targets: Rung 2's pseudo-target (1e-6), gradients (1e-6 relative) and loss up to a
    view-dependent constant (1e-6); K + N + 1 parameters."""
    px, g_gap, drift = _tied_against_rung2("zone", seed=14)
    assert px <= 1e-6 and g_gap <= 1e-6 and drift <= 1e-6, f"pseudo {px:.1e}, gradients {g_gap:.1e}, constant {drift:.1e}"
    print(f"    tied, zone targets vs rung2: pseudo-target {px:.1e}, gradients {g_gap:.1e} (relative), constant {drift:.1e}")


def test_15_tied_anchored():
    """Tied curves with anchored targets fit one curve to sum_m pi_m T*_m: Rung 2 on that target has the same
    pseudo-target, gradients and loss up to a constant (1e-6)."""
    px, g_gap, drift = _tied_against_rung2("anchored", seed=15)
    assert px <= 1e-6 and g_gap <= 1e-6 and drift <= 1e-6, f"pseudo {px:.1e}, gradients {g_gap:.1e}, constant {drift:.1e}"
    print(f"    tied, anchored targets vs rung2 on sum_m pi_m T*_m: pseudo-target {px:.1e}, gradients {g_gap:.1e}, "
          f"constant {drift:.1e}")


def test_16_edges_refusals_state():
    """An empty zone keeps beta = 1 and M6's target; a constructed case with no root raises; the new options are refused
    where they do not apply; anchored builds are deterministic; the anchored state has M6's keys and round-trips; the
    summary carries target, curves and betas; anchored free curves get M6's gradients; tied curves stay monotone."""
    images = _photos(seed=16)
    s0 = _s_init(images)
    # empty zone in view 0: everything in the shadow zone
    w = build_zones(images, s0, 16)["weights"].clone()
    w[0, 0], w[0, 1] = 1.0, 0.0
    zc = zone_constants(images, w)
    t_star, betas = anchor_targets(images, w, zc["targets"])
    assert float(betas[0, 1]) == 1.0 and torch.equal(t_star[0, 1], zc["targets"][0, 1]), "empty zone not kept at beta 1"
    # no root: all of the zone's mass where its target is 0
    h = np.zeros(255)
    h[10] = 5.0
    t = np.linspace(0, 1, 255)
    t[:11] = 0.0
    assert _raises(lambda: anchor_beta(h, t, 0.3)), "a case with no root did not raise"
    # refusals
    assert _raises(lambda: build_zones(images, s0, 16, 1, "anchored")), "anchored with one zone accepted"
    assert _raises(lambda: build_zones(images, s0, 16, 2, "global")), "an unknown target accepted"
    knots = make_knots(K, "quadratic")
    zm6, za = build_zones(images, s0, 16), build_zones(images, s0, 16, 2, "anchored")
    hi = init_heights("identity", knots)
    assert _raises(lambda: ZoneExposureCurve(knots, hi, s0, zm6, curves="shared")), "unknown curves accepted"
    assert _raises(lambda: ZoneExposureCurve(knots, hi, s0, zm6, target="anchored")), "anchored without betas accepted"
    assert _raises(lambda: ZoneExposureCurve(knots, hi, s0, za)), "betas with target 'zone' accepted"
    # determinism
    zb = build_zones(images, s0, 16, 2, "anchored")
    assert list(za) == ["weights", "targets", "shares", "centres", "betas"], f"keys {list(za)}"
    for key in za:
        assert torch.equal(za[key], zb[key]), f"anchored build is not deterministic in {key}"
    # state and summary
    z, _, _ = _pair_m6b(images, "anchored", "free", seed=16)
    assert set(z.state_dict()) == M6_STATE_KEYS, f"anchored state keys {sorted(z.state_dict())}"
    z2 = ZoneExposureCurve(knots, hi, s0, za, target="anchored")
    z2.load_state_dict(z.state_dict())
    assert torch.equal(z2.zone_heights(), z.zone_heights()) and torch.equal(z2.zone_targets, z.zone_targets)
    summ = z.summary()
    assert summ["target"] == "anchored" and summ["curves"] == "free" and len(summ["zone_betas"]) == len(images)
    # anchored, free: M6's gradients (both curves, this view's s only, rho)
    z = z.double()
    k = 1
    loss, parts = z.loss(z.composed_curves(k), z.zone_targets[k:k + 1], z.zone_shares[k:k + 1], 3000, "low", 0.1)
    assert set(parts) == {"cdf", "pseudo", "smooth", "w_cdf"}, f"parts keys {sorted(parts)}"
    loss.backward()
    others = [i for i in range(z.N) if i != k]
    assert bool((z.theta.grad.abs().amax(dim=1) > 0).all()), "a curve gets no gradient"
    assert float(z.s.grad[k]) != 0.0 and float(z.s.grad[others].abs().max()) == 0.0, "wrong s gradient"
    assert float(z.rho.grad.abs()) > 0, "rho gets no gradient"
    # tied: one theta row, both zones identical and increasing; the state has theta [1, K]
    zt, _, _ = _pair_m6b(images, "anchored", "tied", seed=16)
    assert torch.equal(zt.zone_heights()[0], zt.zone_heights()[1]) and zt.strictly_increasing()
    assert tuple(zt.state_dict()["theta"].shape) == (1, K) and zt.summary()["curves"] == "tied"
    assert _raises(lambda: z2.load_state_dict(zt.state_dict()), RuntimeError), "a free model accepted a tied state"


TESTS = [test_1_m1_is_rung2, test_2_equal_curves_half_weights, test_3_weights, test_4_monotone, test_5_histogram,
         test_6_exposure_invariance, test_7_gradients, test_8_build_state_refusals, test_9_loss_weighting_and_batch,
         test_10_defaults_unchanged, test_11_decomposition, test_12_anchoring, test_13_equal_zones,
         test_14_tied_is_rung2, test_15_tied_anchored, test_16_edges_refusals_state]


# ------------------------------------------------------------------ test 2: the CUDA op check
def cuda_check():
    """The convex mix, the composed curves and the loss on the GPU against the CPU (to 1e-6), with the image index as
    the trainer passes it (a CUDA LongTensor), and the buffers moved unchanged. M6b: for M6's configuration, anchored
    targets with free curves (rung3b) and anchored targets with tied curves (rung3bt)."""
    if not torch.cuda.is_available():
        raise SystemExit("--cuda: no CUDA device")
    for target, curves in (("zone", "free"), ("anchored", "free"), ("anchored", "tied")):
        cuda_check_one(target, curves)


def cuda_check_one(target: str, curves: str):
    images = _photos(seed=11)
    z, _, _ = _pair_m6b(images, target, curves, seed=11)
    zd = {"weights": z.weights, "targets": z.zone_targets, "shares": z.zone_shares, "centres": z.centres,
          **({"betas": z.zone_betas} if z.zone_betas is not None else {})}
    zc = ZoneExposureCurve(z.knots, init_heights("identity", z.knots), z.s_init, zd, curves=curves,
                           target=target).to("cuda")
    zc.load_state_dict(z.state_dict())
    names = ("weights", "zone_targets", "zone_shares", "centres", "knots", "grid") + \
        (("zone_betas",) if z.zone_betas is not None else ())
    for name in names:
        assert torch.equal(getattr(zc, name).cpu(), getattr(z, name)), f"{name} changed on the way to the GPU"
    worst = {"pseudo-target": 0.0, "composed curves": 0.0, "loss": 0.0}
    for k, img in enumerate(images):
        ids = torch.tensor([k], device="cuda")
        worst["pseudo-target"] = max(worst["pseudo-target"],
                                     float((zc.map_pixels(img.cuda(), ids).cpu() - z.map_pixels(img, k)).abs().max()))
        cg, cc = zc.composed_curves(ids), z.composed_curves(k)
        worst["composed curves"] = max(worst["composed curves"], float((cg.detach().cpu() - cc.detach()).abs().max()))
        lg = zc.loss(cg, zc.zone_targets[ids], zc.zone_shares[ids], 3000, "low", 0.1)[0]
        lc = z.loss(cc, z.zone_targets[k:k + 1], z.zone_shares[k:k + 1], 3000, "low", 0.1)[0]
        worst["loss"] = max(worst["loss"], abs(float(lg) - float(lc)))
        lg.backward()
    assert zc.theta.grad is not None and zc.s.grad is not None and zc.rho.grad is not None, "no gradient on the GPU"
    bad = {k: v for k, v in worst.items() if v > 1e-6}
    assert not bad, f"GPU differs from CPU ({target}, {curves}): {bad}"
    print(f"cuda check passed ({target} targets, {curves} curves): buffers moved unchanged; GPU vs CPU max |diff| " +
          ", ".join(f"{k} {v:.1e}" for k, v in worst.items()))


def main():
    torch.set_num_threads(2)  # light enough to run beside a training batch
    if "--cuda" in sys.argv[1:]:
        cuda_check()
        return
    failed = []
    for t in TESTS:
        try:
            t()
            print(f"PASS {t.__name__}")
        except Exception:
            failed.append(t.__name__)
            print(f"FAIL {t.__name__}")
            traceback.print_exc()
    print(f"{len(TESTS) - len(failed)}/{len(TESTS)} passed" + (f"; failed: {', '.join(failed)}" if failed else ""))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
