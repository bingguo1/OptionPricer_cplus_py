import numpy as np
from math import erf, sqrt, exp
from scipy.stats import norm

def norm_cdf(x: float) -> float:
    # Standard normal CDF via error function
    return 0.5 * (1.0 + erf(x / sqrt(2.0)))

def bs_price(S0, K, r, q, sigma, T, call=True):
    if T <= 0 or sigma <= 0:
        # Immediate expiry or zero vol: intrinsic value discounted
        fwd = S0 * exp((r - q) * T)
        disc = exp(-r * T)
        if call:
            return disc * max(fwd - K, 0.0)
        else:
            return disc * max(K - fwd, 0.0)
    vsqrt = sigma * sqrt(T)
    if vsqrt == 0:
        d1 = float('inf') if S0 > K else float('-inf')
    else:
        d1 = (np.log(S0 / K) + (r - q + 0.5 * sigma * sigma) * T) / vsqrt
    d2 = d1 - vsqrt
    disc = exp(-r * T)
    fwd_disc = S0 * exp(-q * T)
    if call:
        return fwd_disc * norm_cdf(d1) - disc * K * norm_cdf(d2)
    else:
        return disc * K * norm_cdf(-d2) - fwd_disc * norm_cdf(-d1)

def simulate_barrier_mc(
    S0: float,
    K: float,
    r: float,
    q: float,
    sigma: float,
    T: float,
    barrier: float,
    barrier_type: str = "up-and-out",  # 'up-and-out', 'down-and-out', 'up-and-in', 'down-and-in'
    rebate: float = 0.0,
    n_paths: int = 200_000,
    n_steps: int = 64,
    antithetic: bool = True,
    control_variate: bool = True,
    seed: int | None = None,
):
    """
    Efficient Monte Carlo for barrier options under GBM (risk-neutral).
    - Vectorized Euler scheme with exact GBM step.
    - Brownian-bridge crossing probability to detect continuous barrier hits between steps.
    - Antithetic variates.
    - Control variate using the corresponding vanilla (same K, T, call/put inferred from payoff).

    Returns: dict with price, stderr, ci_low, ci_high, raw_mc_price (no control variate), eff_paths
    """
    # Parse option direction (call/put) from K vs payoff later; assume call if barrier is "up" on call and "down" on put typically,
    # but we'll infer from barrier_type naming; default to call unless name includes "put"
    is_call = True  # default; user can change K/payoff rule below if needed

    if seed is not None:
        np.random.seed(seed)

    # time grid
    dt = T / n_steps
    nudt = (r - q - 0.5 * sigma * sigma) * dt
    sig_sqrt_dt = sigma * np.sqrt(dt)

    # paths
    m = n_paths
    z = np.random.standard_normal((n_steps, m))
    if antithetic:
        z = np.concatenate([z, -z], axis=1)
    m_eff = z.shape[1]

    logS = np.full(m_eff, np.log(S0), dtype=float)
    hit = np.zeros(m_eff, dtype=bool)  # whether barrier has been hit (for out) or yet (for in)
    rebate_paid = np.zeros(m_eff, dtype=bool)

    log_barrier = np.log(barrier)
    up_barrier = "up" in barrier_type
    out_option = "out" in barrier_type

    # Precompute discount
    disc = np.exp(-r * T)

    for t in range(n_steps):
        x0 = logS.copy()
        # Advance one exact GBM log step
        logS = logS + nudt + sig_sqrt_dt * z[t]

        # Endpoint hit detection (if endpoint beyond barrier, it's definitely crossed)
        if up_barrier:
            crossed_end = (x0 >= log_barrier) | (logS >= log_barrier)
            # Brownian-bridge cross prob if both below barrier
            mask = (~crossed_end)  # both below
            if np.any(mask):
                # Crossing probability for Brownian bridge (conditioned on endpoints), no drift needed
                p = np.exp(-2.0 * (log_barrier - x0[mask]) * (log_barrier - logS[mask]) / (sigma * sigma * dt))
                # Sample uniforms for masked entries
                u = np.random.rand(p.size)
                bb_cross = u < p
                crossed = crossed_end.copy()
                crossed[np.where(mask)[0][bb_cross]] = True
            else:
                crossed = crossed_end
        else:
            crossed_end = (x0 <= log_barrier) | (logS <= log_barrier)
            mask = (~crossed_end)  # both above
            if np.any(mask):
                p = np.exp(-2.0 * (x0[mask] - log_barrier) * (logS[mask] - log_barrier) / (sigma * sigma * dt))
                u = np.random.rand(p.size)
                bb_cross = u < p
                crossed = crossed_end.copy()
                crossed[np.where(mask)[0][bb_cross]] = True
            else:
                crossed = crossed_end

        # Update hit status
        hit = hit | crossed

        # If rebate is instant on first hit for out-options, one could track, but here we pay rebate at expiry if knocked out
        # (common convention); if needed, adapt here for instant rebate

    S_T = np.exp(logS)
    # Payoff
    if is_call:
        vanilla_payoff = np.maximum(S_T - K, 0.0)
    else:
        vanilla_payoff = np.maximum(K - S_T, 0.0)

    if out_option:
        payoff = np.where(~hit, vanilla_payoff, rebate)
    else:  # in-option
        payoff = np.where(hit, vanilla_payoff, rebate)

    # Discounted payoff
    disc_payoff = disc * payoff

    # Control variate with vanilla European
    raw_mc = disc_payoff.mean()
    std_err = disc_payoff.std(ddof=1) / np.sqrt(m_eff)

    if control_variate:
        # Use vanilla as control variate
        vanilla_mc = disc * vanilla_payoff
        # Exact vanilla price (Black-Scholes)
        vanilla_exact = bs_price(S0, K, r, q, sigma, T, call=is_call)
        # Optimal beta = Cov(X, Y) / Var(Y); estimate via sample stats
        y = vanilla_mc - vanilla_exact  # centered control
        x = disc_payoff
        cov_xy = np.cov(x, y, ddof=1)[0, 1]
        var_y = y.var(ddof=1)
        beta = 0.0 if var_y == 0 else cov_xy / var_y
        cv_est = x - beta * y
        price = cv_est.mean()
        std_err = cv_est.std(ddof=1) / np.sqrt(m_eff)
    else:
        price = raw_mc

    # 95% CI
    ci_low = price - 1.96 * std_err
    ci_high = price + 1.96 * std_err

    return {
        "price": float(price),
        "stderr": float(std_err),
        "ci_low": float(ci_low),
        "ci_high": float(ci_high),
        "raw_mc_price": float(raw_mc),
        "eff_paths": int(m_eff),
    }

if __name__ == "__main__":
    # Quick demo
    res = simulate_barrier_mc(
        S0=100.0, K=100.0, r=0.03, q=0.00, sigma=0.2, T=1.0,
        barrier=120.0, barrier_type="up-and-out", rebate=0.0,
        n_paths=200_000, n_steps=64, antithetic=True, control_variate=True, seed=42
    )
    print(res)
