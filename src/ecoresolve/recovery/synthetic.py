"""SYNTHETIC paired-recovery trajectories for validating recovery-timing methods (never used as results).

Truth model (z-anomaly units, relative month ``rel``; drought months rel -8..-1, impact window (-8, 6)):
    s_i(t) = 0 before onset; linear decline to -depth at rel -2; then exponential return
             s_i(t) = -depth * exp(-(t + 2) / tau_i), tau_i chosen so s_i first exceeds -0.5 at the NOMINAL month T_i;
    x_i(t) = s_i(t) + u_i(t), u_i ~ AR(1) process variability (environmental, not measurement);
    y_i(t) = x_i(t) + e_i(t) + bias_i(t), observed only where the (real or thinned) observation mask is True.
Options: temporally correlated (AR(1)) and cross-index correlated measurement noise, an NDMI sensor-transition
bias, a genuine repeated disturbance and a genuine short-lived reversal after recovery.
The TRUE recovery month is computed from the true latent x with the same persistence rule as the methods.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

REL = np.arange(-8, 25)
IMPACT_WINDOW = (-8, 6)
FOLLOW_END = 24


@dataclass
class Scenario:
    name: str = "base"
    depth: float = 2.5
    tg_range: tuple[int, int] = (1, 10)
    proc_sd: float = 0.6
    proc_phi: float = 0.7
    proc_rho_gm: float = 0.0  # correlation of NDVI/NDMI environmental process variability
    noise_sd: tuple[float, float] = (0.55, 0.53)
    noise_ar: float = 0.0
    noise_rho_gm: float = 0.0
    ndmi_bias: float = 0.0
    bias_from_rel: int = 0
    thin: float = 1.0
    repeat_dip: bool = False
    short_reversal: bool = False
    extra: dict = field(default_factory=dict)


def _ar1(rng, shape_tp, phi, sd):
    T, P = shape_tp
    u = np.zeros((T, P))
    u[0] = rng.normal(0, sd, P)
    innov = sd * np.sqrt(1 - phi ** 2)
    for t in range(1, T):
        u[t] = phi * u[t - 1] + rng.normal(0, innov, P)
    return u


def _noise(rng, sc: Scenario, T: int, P: int):
    """(T, P, 2) measurement noise with optional AR(1) in time and correlation between indices."""
    z1 = _ar1(rng, (T, P), sc.noise_ar, 1.0) if sc.noise_ar > 0 else rng.normal(size=(T, P))
    z2 = _ar1(rng, (T, P), sc.noise_ar, 1.0) if sc.noise_ar > 0 else rng.normal(size=(T, P))
    z2 = sc.noise_rho_gm * z1 + np.sqrt(1 - sc.noise_rho_gm ** 2) * z2
    return np.stack([sc.noise_sd[0] * z1, sc.noise_sd[1] * z2], axis=-1)


def _process(rng, sc: Scenario, T: int, P: int):
    """(T, P, 2) AR(1) environmental variability, optionally correlated between the indices (same phi, so still AR(1))."""
    u1 = _ar1(rng, (T, P), sc.proc_phi, sc.proc_sd)
    u2 = _ar1(rng, (T, P), sc.proc_phi, sc.proc_sd)
    u2 = sc.proc_rho_gm * u1 + np.sqrt(1 - sc.proc_rho_gm ** 2) * u2
    return np.stack([u1, u2], axis=-1)


def reference_series(rng, sc: Scenario, masks: np.ndarray, n_months: int = 96):
    """Non-drought reference observations (T, P, 2) for parameter fitting (same noise/process model)."""
    P = masks.shape[1]
    x = _process(rng, sc, n_months, P)
    y = x + _noise(rng, sc, n_months, P)
    m = masks[:n_months]
    if sc.thin < 1:
        m = m & (rng.random(m.shape) < sc.thin)
    y[~m] = np.nan
    return y


def trajectories(rng, sc: Scenario, lag: int, masks: np.ndarray):
    """Return dict with observations y (T, P, 2), true latent x (T, P, 2) and nominal T_G, T_M.
    masks: (T, P) boolean observation masks aligned with REL (real pilot masks or synthetic)."""
    T, P = len(REL), masks.shape[1]
    TG = rng.integers(sc.tg_range[0], sc.tg_range[1] + 1, P).astype(float)
    TM = TG + lag
    xs = []
    for Tn in (TG, TM):
        Tn = np.maximum(Tn, 0)  # nominal crossing no earlier than rel 0
        # target -0.49 at the nominal month (not exactly -0.5: floating point would push the crossing one month late)
        tau = (Tn + 2.0) / np.log(sc.depth / 0.49)
        s = np.zeros((T, P))
        decl = (REL >= -8) & (REL <= -2)
        s[decl] = (-(REL[decl] + 8) / 6.0 * sc.depth)[:, None]
        after = REL > -2
        s[after] = -sc.depth * np.exp(-(REL[after][:, None] + 2.0) / tau[None, :])
        xs.append(s)
    x = np.stack(xs, axis=-1) + _process(rng, sc, T, P)
    if sc.repeat_dip or sc.short_reversal:
        for j, Tn in enumerate((TG, TM)):
            for p in range(P):
                start = int(Tn[p]) + (4 if sc.repeat_dip else 2)
                length = 4 if sc.repeat_dip else 1
                sel = (REL >= start) & (REL < start + length)
                x[sel, p, j] = -2.0 if sc.repeat_dip else -1.2
    y = x + _noise(rng, sc, T, P)
    if sc.ndmi_bias:
        y[REL >= sc.bias_from_rel, :, 1] += sc.ndmi_bias
    m = masks.copy()
    if sc.thin < 1:
        m = m & (rng.random(m.shape) < sc.thin)
    y[~m] = np.nan
    return {"y": y, "x": x, "TG_nominal": TG, "TM_nominal": TM, "mask": m}
