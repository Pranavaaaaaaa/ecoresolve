"""Measurement-aware latent-state models for spectral-anomaly trajectories (research/measurement_model_methodology.md).

Observation model (per pixel, monthly time step t; z = standardised anomaly from an origin-safe baseline)

    x_t = F x_{t-1} + w_t,          w_t ~ N(0, Q)                (latent spectral-anomaly state; AR(1) per index)
    y_t = x_t + e_t,                e_t ~ N(0, R * n_t^(-alpha))  (monthly composite of n_t valid scenes)

* k = 1 (univariate: one index) or k = 2 (bivariate NDVI/NDMI with correlated process AND measurement errors;
  NDVI and NDMI share the NIR band, so their measurement errors need not be independent).
* Missing months (cloud, SLC-off, monsoon) are handled exactly by the Kalman recursions (the observation is
  skipped); missing components of a bivariate observation get an infinite-variance surrogate.
* ``kalman_filter`` is FORECAST-ORIGIN SAFE: the filtered state at t uses y_1..y_t only.
  ``rts_smoother`` and ``ffbs`` (forward filtering, backward sampling) use ALL observations and are for
  RETROSPECTIVE label construction only; posterior draws carry label uncertainty forward.
* The latent state is a statistical construct (the noise-free spectral anomaly implied by the model), not a
  physiological or ecological state.

All functions are vectorised over pixels: y has shape (T, P, k), n (scene counts) shape (T, P).
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

import numpy as np
from scipy.optimize import minimize

BIG = 1e8


@dataclass
class SSMParams:
    phi: np.ndarray        # (k,) AR(1) coefficients
    q: np.ndarray          # (k,) process variances
    r: np.ndarray          # (k,) measurement variances for a single-scene composite
    rho_q: float = 0.0     # process correlation (k = 2)
    rho_r: float = 0.0     # measurement-error correlation (k = 2)
    alpha: float = 0.0     # quality exponent: R_t = R * n_t^-alpha

    @property
    def k(self) -> int:
        return len(self.phi)

    def F(self):
        return np.diag(self.phi)

    def Q(self):
        Q = np.diag(self.q).astype(float)
        if self.k == 2:
            Q[0, 1] = Q[1, 0] = self.rho_q * np.sqrt(self.q[0] * self.q[1])
        return Q

    def R(self):
        R = np.diag(self.r).astype(float)
        if self.k == 2:
            R[0, 1] = R[1, 0] = self.rho_r * np.sqrt(self.r[0] * self.r[1])
        return R

    def to_dict(self) -> dict:
        return {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in asdict(self).items()}


def _stationary_cov(p: SSMParams) -> np.ndarray:
    F, Q = p.F(), p.Q()
    k = p.k
    # vec(P) = (I - F (x) F)^-1 vec(Q)
    return np.linalg.solve(np.eye(k * k) - np.kron(F, F), Q.reshape(-1)).reshape(k, k)


def kalman_filter(y: np.ndarray, n: np.ndarray | None, p: SSMParams):
    """Forward Kalman filter. y: (T, P, k) with NaN = missing. Returns dict with filtered means/covs
    m (T,P,k), C (T,P,k,k), predicted a (T,P,k), Rp (T,P,k,k) and per-pixel log-likelihood (P,)."""
    T, P, k = y.shape
    F, Q, R0 = p.F(), p.Q(), p.R()
    n = np.ones((T, P)) if n is None else np.maximum(np.nan_to_num(n, nan=1.0), 1.0)
    m = np.zeros((T, P, k))
    C = np.zeros((T, P, k, k))
    a_s = np.zeros((T, P, k))
    R_s = np.zeros((T, P, k, k))
    ll = np.zeros(P)
    mt = np.zeros((P, k))
    Ct = np.broadcast_to(_stationary_cov(p), (P, k, k)).copy()
    I = np.eye(k)
    for t in range(T):
        a = mt @ F.T if t > 0 else mt
        Rp = (F @ Ct @ F.T + Q) if t > 0 else Ct
        a_s[t], R_s[t] = a, Rp
        yt = y[t]
        obs = np.isfinite(yt)
        anyobs = obs.any(axis=1)
        Rt = R0[None] * (n[t] ** (-p.alpha))[:, None, None]
        # missing components: decouple and inflate
        miss = ~obs
        if miss.any():
            Rt = Rt.copy()
            for j in range(k):
                mj = miss[:, j]
                Rt[mj, j, :] = 0.0
                Rt[mj, :, j] = 0.0
                Rt[mj, j, j] = BIG
        yz = np.where(obs, yt, 0.0)
        S = Rp + Rt
        Sinv = np.linalg.inv(S)
        K = Rp @ Sinv
        v = yz - a
        v = np.where(obs, v, 0.0)
        mt = a + np.einsum("pij,pj->pi", K, v)
        Ct = np.einsum("ij,pjk->pik", I, Rp) - K @ Rp
        Ct = 0.5 * (Ct + np.swapaxes(Ct, 1, 2))
        # log-likelihood over observed components only
        if anyobs.any():
            for j_obs_pattern in np.unique(obs[anyobs], axis=0):
                sel = anyobs & np.all(obs == j_obs_pattern, axis=1)
                idx = np.flatnonzero(j_obs_pattern)
                Ss = S[sel][:, idx][:, :, idx]
                vs = v[sel][:, idx]
                sign, logdet = np.linalg.slogdet(Ss)
                quad = np.einsum("pi,pij,pj->p", vs, np.linalg.inv(Ss), vs)
                ll[sel] += -0.5 * (len(idx) * np.log(2 * np.pi) + logdet + quad)
        m[t], C[t] = mt, Ct
    return {"m": m, "C": C, "a": a_s, "Rp": R_s, "loglik": ll}


def rts_smoother(kf: dict, p: SSMParams):
    """Rauch-Tung-Striebel smoothed means/covariances (RETROSPECTIVE: uses future observations)."""
    m, C, a, Rp = kf["m"], kf["C"], kf["a"], kf["Rp"]
    T = m.shape[0]
    F = p.F()
    ms, Cs = m.copy(), C.copy()
    for t in range(T - 2, -1, -1):
        J = C[t] @ F.T @ np.linalg.inv(Rp[t + 1])
        ms[t] = m[t] + np.einsum("pij,pj->pi", J, ms[t + 1] - a[t + 1])
        Cs[t] = C[t] + J @ (Cs[t + 1] - Rp[t + 1]) @ np.swapaxes(J, 1, 2)
    return ms, Cs


def _chol(S):
    k = S.shape[-1]
    return np.linalg.cholesky(S + 1e-9 * np.eye(k))


def ffbs(kf: dict, p: SSMParams, n_draws: int, rng: np.random.Generator, t_from: int = 0) -> np.ndarray:
    """Forward-filtering backward-sampling draws of the latent path for t in [t_from, T-1].
    Returns (n_draws, T - t_from, P, k). RETROSPECTIVE (smoothing) use only."""
    m, C, a, Rp = kf["m"], kf["C"], kf["a"], kf["Rp"]
    T, P, k = m.shape
    F = p.F()
    out = np.zeros((n_draws, T - t_from, P, k))
    L = _chol(C[T - 1])
    x = m[T - 1][None] + np.einsum("pij,spj->spi", L, rng.standard_normal((n_draws, P, k)))
    out[:, -1] = x
    for t in range(T - 2, t_from - 1, -1):
        J = C[t] @ F.T @ np.linalg.inv(Rp[t + 1])
        mean = m[t][None] + np.einsum("pij,spj->spi", J, x - a[t + 1][None])
        cov = C[t] - J @ Rp[t + 1] @ np.swapaxes(J, 1, 2)
        cov = 0.5 * (cov + np.swapaxes(cov, 1, 2))
        if k == 1:
            cov = np.maximum(cov, 1e-12)
        Lc = _chol(cov)
        x = mean + np.einsum("pij,spj->spi", Lc, rng.standard_normal((n_draws, P, k)))
        out[:, t - t_from] = x
    return out


# ------------------------------------------------------------------------------- estimation
def _unpack(theta: np.ndarray, k: int, fit_alpha: bool) -> SSMParams:
    phi = np.tanh(theta[0:k]) * 0.995
    q = np.exp(theta[k:2 * k])
    r = np.exp(theta[2 * k:3 * k])
    i = 3 * k
    rho_q = rho_r = 0.0
    if k == 2:
        rho_q, rho_r = np.tanh(theta[i]) * 0.95, np.tanh(theta[i + 1]) * 0.95
        i += 2
    alpha = float(1 / (1 + np.exp(-theta[i]))) if fit_alpha else 0.0
    return SSMParams(phi, q, r, float(rho_q), float(rho_r), alpha)


def _pack(p: SSMParams, fit_alpha: bool) -> np.ndarray:
    th = [np.arctanh(np.clip(p.phi / 0.995, -0.999, 0.999)), np.log(p.q), np.log(p.r)]
    if p.k == 2:
        th.append(np.arctanh(np.clip(np.array([p.rho_q, p.rho_r]) / 0.95, -0.999, 0.999)))
    if fit_alpha:
        a = np.clip(p.alpha, 1e-3, 1 - 1e-3)
        th.append(np.array([np.log(a / (1 - a))]))
    return np.concatenate(th)


def fit_ssm(y: np.ndarray, n: np.ndarray | None = None, fit_alpha: bool = True, max_pixels: int = 400,
            seed: int = 0, init: SSMParams | None = None, maxiter: int = 300) -> tuple[SSMParams, dict]:
    """Maximum-likelihood parameters pooled over pixels (one parameter set per block x index x episode reference).
    y: (T, P, k) z-anomalies from the NON-DROUGHT reference window only (no outcome information)."""
    T, P, k = y.shape
    rng = np.random.default_rng(seed)
    ok = np.isfinite(y).any(axis=2).sum(axis=0) >= 12
    idx = np.flatnonzero(ok)
    if len(idx) == 0:
        raise ValueError("no pixel has >= 12 reference observations")
    if len(idx) > max_pixels:
        idx = rng.choice(idx, max_pixels, replace=False)
    yy = y[:, idx]
    nn = None if n is None else n[:, idx]
    # moment-based start: lag-1 autocorrelation of observed z
    v0 = np.nanvar(yy, axis=(0, 1))
    th0 = np.concatenate([np.full(k, np.arctanh(0.5)), np.log(0.3 * v0 + 1e-3), np.log(0.5 * v0 + 1e-3)])
    if k == 2:
        th0 = np.concatenate([th0, [0.5, 0.3]])
    if fit_alpha:
        th0 = np.concatenate([th0, [0.0]])
    if init is not None and init.k == k:  # warm start (e.g. from the previous window of the same block)
        th0 = _pack(init, fit_alpha)

    def nll(th):
        try:
            pp = _unpack(th, k, fit_alpha)
            return -kalman_filter(yy, nn, pp)["loglik"].sum()
        except np.linalg.LinAlgError:
            return 1e12

    res = minimize(nll, th0, method="L-BFGS-B", options={"maxiter": maxiter})
    p = _unpack(res.x, k, fit_alpha)
    return p, {"converged": bool(res.success), "nll": float(res.fun), "pixels": int(len(idx)), "n_obs": int(np.isfinite(yy).sum())}


# ------------------------------------------------------------------------------- recovery from latent paths
def recovery_from_paths(paths: np.ndarray, rel: np.ndarray, impact_window: tuple[int, int], follow_end: int,
                        impact_thr: float = -1.0, rec_thr: float = -0.5, persistence: int = 2):
    """Recovery times from latent paths. paths: (S, T, P) for one index; rel: (T,) relative months.

    Per draw and pixel: impacted if the path is <= impact_thr for ``persistence`` consecutive months inside
    the impact window; T = first month after the window minimum at which the path stays >= rec_thr for
    ``persistence`` consecutive months, within follow-up; otherwise +inf (right-censored).
    Returns impacted (S,P) bool and T (S,P) float (NaN if not impacted)."""
    S, T, P = paths.shape
    win = (rel >= impact_window[0]) & (rel <= impact_window[1])
    below = paths <= impact_thr
    run = np.zeros((S, P), int)
    impacted = np.zeros((S, P), bool)
    for t in np.flatnonzero(win):
        run = np.where(below[:, t], run + 1, 0)
        impacted |= run >= persistence
    pw = np.where(win[None, :, None], paths, np.inf)
    trough = np.argmin(pw, axis=1)  # (S,P) index of minimum within window
    above = paths >= rec_thr
    Tout = np.full((S, P), np.inf)
    run = np.zeros((S, P), int)
    found = np.zeros((S, P), bool)
    for t in range(T):
        if rel[t] > follow_end:
            break
        act = t > trough
        run = np.where(act & above[:, t], run + 1, 0)
        hit = (run >= persistence) & ~found
        Tout[hit] = rel[t - persistence + 1]
        found |= hit
    Tout[~impacted] = np.nan
    return impacted, Tout


def summarise_pair(TG: np.ndarray, TM: np.ndarray, impG: np.ndarray, impM: np.ndarray, ks=(1, 2, 3),
                   p_definite: float = 0.9) -> dict:
    """Posterior summaries per pixel from paired draws (S,P). D = T_M - T_G per draw (+-inf if one censored).
    Lag classes use posterior probabilities: definite if P(D >= k) >= p_definite, ruled out if <= 1 - p_definite."""
    both = impG & impM
    pG, pM = impG.mean(0), impM.mean(0)
    pboth = both.mean(0)
    D = TM - TG  # inf-inf -> nan (both censored)
    out = {"p_impact_G": pG, "p_impact_M": pM, "p_impact_both": pboth}
    for lab, T_, imp in (("G", TG, impG), ("M", TM, impM)):
        Tf = np.where(imp, T_, np.nan)
        with np.errstate(all="ignore"):
            out[f"p_recovered_{lab}"] = np.nanmean(np.where(imp, np.isfinite(T_), np.nan), axis=0)
            q = np.nanquantile(np.where(np.isfinite(Tf), Tf, np.nan), [0.05, 0.5, 0.95], axis=0)
        out[f"T_{lab}_q05"], out[f"T_{lab}_med"], out[f"T_{lab}_q95"] = q
    Db = np.where(both, D, np.nan)
    valid = np.isfinite(Db) | np.isinf(Db)
    nvalid = valid.sum(0)
    with np.errstate(all="ignore"):
        out["D_med"] = np.nanmedian(np.where(valid, np.clip(Db, -99, 99), np.nan), axis=0)
        out["D_q05"] = np.nanquantile(np.where(valid, np.clip(Db, -99, 99), np.nan), 0.05, axis=0)
        out["D_q95"] = np.nanquantile(np.where(valid, np.clip(Db, -99, 99), np.nan), 0.95, axis=0)
        for k in ks:
            pm = np.where(nvalid > 0, (np.where(valid, Db, -np.inf) >= k).sum(0) / np.maximum(nvalid, 1), np.nan)
            pg = np.where(nvalid > 0, (np.where(valid, Db, np.inf) <= -k).sum(0) / np.maximum(nvalid, 1), np.nan)
            out[f"P_Mlag>={k}"] = pm
            out[f"P_Glag>={k}"] = pg
            out[f"class_Mlag>={k}"] = np.select([nvalid == 0, pm >= p_definite, pm <= 1 - p_definite],
                                                ["unresolved", "definite", "ruled_out"], "indeterminate")
            out[f"class_Glag>={k}"] = np.select([nvalid == 0, pg >= p_definite, pg <= 1 - p_definite],
                                                ["unresolved", "definite", "ruled_out"], "indeterminate")
    return out


def robust_smooth(z: np.ndarray) -> np.ndarray:
    """M1 baseline: running median of 3 consecutive VALID observations per pixel (gaps are not filled).
    z: (T, P). Endpoints keep their value. Removes isolated single-observation spikes."""
    out = z.copy()
    for j in range(z.shape[1]):
        idx = np.flatnonzero(np.isfinite(z[:, j]))
        if len(idx) < 3:
            continue
        v = z[idx, j]
        sm = v.copy()
        sm[1:-1] = np.median(np.stack([v[:-2], v[1:-1], v[2:]]), axis=0)
        out[idx, j] = sm
    return out
