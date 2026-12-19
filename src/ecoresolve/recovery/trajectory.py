"""Partially pooled mean recovery path (Phase-2C bounded experiment; research/phase2c_protocol.md section 3).

Model TM, for a block-mean anomaly series m_i(t), t = months since the episode end (t = 0 first month after it):
    mu_i(t) = -A_i * (r_i + (1 - r_i) * exp(-t / tau_i)),  A > 0, r in [0, 0.95], tau in [0.25, 60]
Mean-curve timing T*_i = first integer t >= 0 with mu_i(t) >= -0.5 (inf if r_i * A_i >= 0.5); DeltaT* = T*_M - T*_G.
DeltaT* is a property of the BLOCK-MEAN path. It is NOT the share of pixels recovered and must not be compared with
the pixel-level estimands of M0/M2/M3.

Fitting: event-level pooled fit (weak prior), then block fits penalised towards the event values (prior SDs 0.5, 1.0,
0.5 on log A, logit r, log tau). Uncertainty: parametric bootstrap with a bivariate AR(1) residual process estimated
from the pre-onset reference window. Comparator C0: the M0 interval rule applied to the block-mean series.
The simulator (simulate_block) is frozen with the protocol; it is SYNTHETIC and never a result about real landscapes.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import least_squares

from .intervals import lag_bounds, recovery_interval

REC_THR = -0.5
PRIOR_SD = np.array([0.5, 1.0, 0.5])
EVENT_PRIOR = (np.array([np.log(2.0), 0.0, np.log(4.0)]), np.array([3.0, 3.0, 3.0]))
LB = np.array([np.log(0.05), -8.0, np.log(0.25)])
UB = np.array([np.log(10.0), 8.0, np.log(60.0)])
R_MAX = 0.95


def unpack(th):
    return np.exp(th[0]), R_MAX / (1 + np.exp(-th[1])), np.exp(th[2])


def curve(t, th):
    A, r, tau = unpack(th)
    return -A * (r + (1 - r) * np.exp(-np.asarray(t, float) / tau))


def tstar(th, thr=REC_THR) -> float:
    A, r, tau = unpack(th)
    if A <= -thr:
        return 0.0
    if r * A >= -thr:
        return np.inf
    x = (-thr / A - r) / (1 - r)
    return float(max(0.0, np.ceil(-tau * np.log(x) - 1e-9)))


def _fit(t, y, w, sigma, centre, sd, x0=None):
    t, y, w = np.asarray(t, float), np.asarray(y, float), np.asarray(w, float)
    sw = np.sqrt(w / w.mean()) / sigma

    def res(th):
        return np.r_[(y - curve(t, th)) * sw, (th - centre) / sd]

    starts = [x0] if x0 is not None else []
    starts += [np.clip(centre, LB + 1e-6, UB - 1e-6), np.array([np.log(max(-np.min(y), 0.2)), -2.0, np.log(3.0)])]
    best = None
    for s in starts:
        s = np.clip(s, LB + 1e-6, UB - 1e-6)
        try:
            r = least_squares(res, s, bounds=(LB, UB), method="trf", max_nfev=200)
        except Exception:  # noqa: BLE001
            continue
        if best is None or r.cost < best.cost:
            best = r
    return best


@dataclass
class TMResult:
    status: str  # ok | abstain_<reason>
    theta: dict = field(default_factory=dict)
    T_G: float = np.nan
    T_M: float = np.nan
    D_point: float = np.nan
    D_med: float = np.nan
    D_q05: float = np.nan
    D_q95: float = np.nan
    share_inf: float = np.nan
    call: str = "none"  # moisture_later | greenness_later | none


def event_fit(series: list[tuple], sigma: tuple[float, float]):
    """series: list of (t, yG, yM, n) for every block of the event. Returns the event-level theta per index."""
    out = {}
    for k, lab in enumerate("GM"):
        t = np.concatenate([s[0] for s in series])
        y = np.concatenate([s[1 + k] for s in series])
        n = np.concatenate([s[3] for s in series])
        ok = np.isfinite(y)
        r = _fit(t[ok], y[ok], n[ok], sigma[k], *EVENT_PRIOR)
        out[lab] = r.x if r is not None else EVENT_PRIOR[0]
    return out


def ar1_params(ref_G, ref_M):
    """phi, sd per index and lag-0 cross-correlation from a reference series (NaN = missing)."""
    out = {}
    for lab, x in (("G", ref_G), ("M", ref_M)):
        x = np.asarray(x, float)
        ok = np.isfinite(x)
        sd = float(np.nanstd(x)) if ok.sum() > 5 else 0.5
        pair = ok[1:] & ok[:-1]
        phi = float(np.corrcoef(x[1:][pair], x[:-1][pair])[0, 1]) if pair.sum() > 5 else 0.3
        out[lab] = (float(np.clip(np.nan_to_num(phi, nan=0.3), 0.0, 0.95)), max(sd, 0.05))
    both = np.isfinite(ref_G) & np.isfinite(ref_M)
    rho = float(np.corrcoef(np.asarray(ref_G)[both], np.asarray(ref_M)[both])[0, 1]) if both.sum() > 5 else 0.5
    out["rho"] = float(np.clip(np.nan_to_num(rho, nan=0.5), -0.99, 0.99))
    return out


def sim_ar1_pair(rng, n_t, phiG, sdG, phiM, sdM, rho, size=1):
    """Bivariate stationary AR(1) (common-shock correlation rho in the innovations), shape (size, n_t, 2)."""
    e = rng.multivariate_normal([0, 0], [[1, rho], [rho, 1]], size=(size, n_t))
    x = np.zeros((size, n_t, 2))
    phi = np.array([phiG, phiM])
    sd = np.array([sdG, sdM])
    innov = sd * np.sqrt(1 - phi ** 2)
    x[:, 0] = e[:, 0] * sd
    for t in range(1, n_t):
        x[:, t] = phi * x[:, t - 1] + innov * e[:, t]
    return x


def fit_block(t, yG, yM, n, event_theta, ar, rng, B=200, interval=0.90, min_amp=0.75, max_width=12.0, call_lag=2.0):
    t, n = np.asarray(t, float), np.asarray(n, float)
    sig = (ar["G"][1], ar["M"][1])
    th, fitted = {}, {}
    for k, (lab, y) in enumerate((("G", yG), ("M", yM))):
        y = np.asarray(y, float)
        ok = np.isfinite(y)
        if ok.sum() < 4:
            return TMResult("abstain_fit_failed")
        r = _fit(t[ok], y[ok], n[ok], sig[k], event_theta[lab], PRIOR_SD)
        if r is None:
            return TMResult("abstain_fit_failed")
        th[lab] = r.x
        fitted[lab] = ok
    A_G, A_M = unpack(th["G"])[0], unpack(th["M"])[0]
    res = TMResult("ok", {lab: dict(zip(("A", "r", "tau"), map(float, unpack(v)))) for lab, v in th.items()})
    res.T_G, res.T_M = tstar(th["G"]), tstar(th["M"])
    res.D_point = res.T_M - res.T_G if np.isfinite(res.T_G) or np.isfinite(res.T_M) else np.nan
    if min(A_G, A_M) < min_amp:
        res.status = "abstain_small_deficit"
        return res
    # parametric bootstrap
    noise = sim_ar1_pair(rng, len(t), ar["G"][0], ar["G"][1], ar["M"][0], ar["M"][1], ar["rho"], size=B)
    Ds, n_inf = [], 0
    muG, muM = curve(t, th["G"]), curve(t, th["M"])
    for b in range(B):
        TT = []
        for k, (lab, mu) in enumerate((("G", muG), ("M", muM))):
            ok = fitted[lab]
            yb = mu + noise[b, :, k]
            r = _fit(t[ok], yb[ok], n[ok], sig[k], event_theta[lab], PRIOR_SD, x0=th[lab])
            TT.append(tstar(r.x) if r is not None else np.nan)
        if not (np.isfinite(TT[0]) and np.isfinite(TT[1])):
            n_inf += 1
            Ds.append(np.inf if (np.isfinite(TT[0]) and not np.isfinite(TT[1])) else (-np.inf if np.isfinite(TT[1]) else np.nan))
        else:
            Ds.append(TT[1] - TT[0])
    Ds = np.array(Ds, float)
    res.share_inf = n_inf / B
    if res.share_inf > 0.5:
        res.status = "abstain_infinite"
        return res
    D = np.where(np.isnan(Ds), 1e3, Ds)
    D = np.clip(D, -1e3, 1e3)
    a = (1 - interval) / 2
    res.D_med = float(np.median(D))
    res.D_q05, res.D_q95 = (float(v) for v in np.quantile(D, [a, 1 - a]))
    if res.D_q95 - res.D_q05 > max_width:
        res.status = "abstain_wide"
        return res
    if res.D_q05 >= 0 and res.D_med >= call_lag:
        res.call = "moisture_later"
    elif res.D_q95 <= 0 and res.D_med <= -call_lag:
        res.call = "greenness_later"
    return res


def c0_block(t, yG, yM, onset_rel, fu_rel, call_lag=2):
    """M0 interval rule on the block-mean series (comparator C0). Returns (status, D_lo, D_hi, call)."""
    out = []
    for y in (yG, yM):
        y = np.asarray(y, float)
        ok = np.isfinite(y)
        out.append(recovery_interval(np.asarray(t)[ok], y[ok], (onset_rel, 6), fu_rel, -1.0, REC_THR, 2, 3, 2))
    g, m = out
    if g.status != "recovered" or m.status != "recovered":
        return f"abstain_G_{g.status}_M_{m.status}", np.nan, np.nan, "none"
    lo, hi = lag_bounds([g.L], [g.U], [m.L], [m.U])
    lo, hi = float(lo[0]), float(hi[0])
    call = "moisture_later" if lo >= call_lag else ("greenness_later" if hi <= -call_lag else "none")
    return "ok", lo, hi, call


# --------------------------------------------------------------------------------------------- simulator
SCENARIOS = {
    "S0": dict(lag=0), "Sp2": dict(lag=2), "Sm2": dict(lag=-2), "Sp4": dict(lag=4), "Sm4": dict(lag=-4),
    "S_uneq": dict(lag=0, noise=(1.0, 0.4)), "S_offset": dict(lag=0, offsetM=-0.3), "S_delay": dict(lag=0, delay=(3, 3)),
    "S_delayM": dict(lag=0, delay=(0, 3)), "S_logistic": dict(lag=2, shape="logistic"), "S_linear": dict(lag=0, shape="linear"),
    "S_recur": dict(lag=0, recur=True), "S_nonrecM": dict(lag=0, nonrec="M"), "S_nonrec2": dict(lag=0, nonrec="GM"),
}
SIM = dict(A=2.5, pixels=120, shared_phi=0.5, shared_sd=0.7, shared_rho=0.94, pix_phi=0.5, pix_sd=0.4, pix_rho=0.5,
           noise=(0.75, 0.55), jitter=1, min_valid_share=0.3)


def mean_path(t, Tstar, shape="exp", A=2.5, delay=0, nonrec=False):
    """Deterministic post-end path for one pixel (t may be negative: drought ramp from onset handled by the caller)."""
    t = np.asarray(t, float)
    s = np.maximum(t - delay, 0)
    if nonrec:
        r = 0.8 / A
        tau = 3.0
        return -A * (r + (1 - r) * np.exp(-s / tau))
    if shape == "exp":
        tau = max(Tstar - 0.01, 0.05) / np.log(A / 0.5)
        return -A * np.exp(-s / tau)
    if shape == "logistic":
        sc = 1.0
        t50 = Tstar - 0.01 - sc * np.log(4.0)
        return -A / (1 + np.exp((s - t50) / sc))
    if shape == "linear":
        T0 = (Tstar - 0.01) * A / (A - 0.5)
        return -A * np.clip(1 - s / T0, 0, 1)
    raise ValueError(shape)


def simulate_block(rng, mask, onset_rel, fu_rel, rel_lo, scen: dict, T_ref: int):
    """One synthetic block on the real relative-month axis rel_lo..fu_rel with a real per-pixel valid mask (T, P).

    Returns dict(t_all, mG, mM, n, truth_D, truth_TG, truth_TM). Before onset the mean path is 0; between onset and
    the episode end it ramps linearly to the t = 0 value; after the end it follows the scenario path. The later index
    receives |lag|: lag >= 0 -> T*_G = T_ref, T*_M = T_ref + lag; lag < 0 -> T*_M = T_ref, T*_G = T_ref + |lag|.
    """
    rel = np.arange(rel_lo, fu_rel + 1)
    nT, P = len(rel), mask.shape[1]
    lag = scen.get("lag", 0)
    TG, TM = (T_ref, T_ref + lag) if lag >= 0 else (T_ref + abs(lag), T_ref)
    shape = scen.get("shape", "exp")
    dG, dM = scen.get("delay", (0, 0))
    nonrec = scen.get("nonrec", "")
    A = SIM["A"]
    jit = rng.integers(-SIM["jitter"], SIM["jitter"] + 1, P)
    det = np.zeros((nT, P, 2))
    post = rel >= 0
    for k, (T_, d_, nr) in enumerate(((TG, dG, "G" in nonrec), (TM, dM, "M" in nonrec))):
        for p in range(P):
            tt = rel[post] - jit[p]
            det[post, p, k] = mean_path(tt, T_, shape, A, d_, nr)
            # jitter can put t < 0 for the first months: the path is held at -A there
        ramp = (rel >= onset_rel) & ~post
        if ramp.any():
            frac = (rel[ramp] - onset_rel + 1) / (0 - onset_rel + 1)
            det[ramp, :, k] = -A * frac[:, None]
    if scen.get("recur"):
        det[(rel >= 8) & (rel <= 10)] -= 1.5
    truth = det.mean(axis=1)  # noise-free block-mean path
    tpost = rel[post]

    def first_cross(x):
        idx = np.flatnonzero(x[post] >= REC_THR)
        return float(tpost[idx[0]]) if len(idx) else np.inf

    tTG, tTM = first_cross(truth[:, 0]), first_cross(truth[:, 1])
    shared = sim_ar1_pair(rng, nT, SIM["shared_phi"], SIM["shared_sd"], SIM["shared_phi"], SIM["shared_sd"], SIM["shared_rho"])[0]
    pix = sim_ar1_pair(rng, nT, SIM["pix_phi"], SIM["pix_sd"], SIM["pix_phi"], SIM["pix_sd"], SIM["pix_rho"], size=P).transpose(1, 0, 2)
    nsd = scen.get("noise", SIM["noise"])
    z = det + shared[:, None, :] + pix + rng.normal(0, 1, (nT, P, 2)) * np.array(nsd)
    if "offsetM" in scen:
        z[rel >= 3, :, 1] += scen["offsetM"]
    z[~mask] = np.nan
    nv = mask.sum(1)
    ok = nv >= SIM["min_valid_share"] * P
    with np.errstate(all="ignore"):
        mG = np.where(ok, np.nanmean(z[..., 0], axis=1), np.nan)
        mM = np.where(ok, np.nanmean(z[..., 1], axis=1), np.nan)
    if np.isfinite(tTG) and np.isfinite(tTM):
        D = tTM - tTG
    elif np.isfinite(tTG):
        D = np.inf
    elif np.isfinite(tTM):
        D = -np.inf
    else:
        D = np.nan
    return dict(rel=rel, mG=mG, mM=mM, n=nv, truth_D=D, truth_TG=tTG, truth_TM=tTM)
