# lookback_mc.py
import numpy as np

def price_lookback_mc(
    S0: float,
    T: float,
    r: float,
    sigma: float,
    *,
    kind: str = "floating",       # "floating" or "fixed"
    option: str = "call",         # "call" or "put"
    K: float | None = None,       # needed for kind="fixed"
    steps: int = 252,             # time steps (more -> less discrete-bias)
    n_paths: int = 200_000,       # Monte Carlo paths
    antithetic: bool = True,
    seed: int | None = 7
):
    """
    European lookback option via Monte Carlo under GBM.
    - Floating call payoff: S_T - min_{0..T} S_t
      Floating put  payoff: max_{0..T} S_t - S_T
    - Fixed    call payoff: max( max_{0..T} S_t - K, 0 )
      Fixed    put  payoff: max( K - min_{0..T} S_t, 0 )

    NOTE: Discrete monitoring bias falls as `steps` increases.
    """
    if kind not in {"floating", "fixed"}:
        raise ValueError("kind must be 'floating' or 'fixed'")
    if option not in {"call", "put"}:
        raise ValueError("option must be 'call' or 'put'")
    if kind == "fixed" and K is None:
        raise ValueError("K is required for fixed-strike lookbacks")

    rng = np.random.default_rng(seed)
    dt   = T / steps
    nudt = (r - 0.5 * sigma**2) * dt
    sdt  = sigma * np.sqrt(dt)

    # Generate normals
    Z = rng.standard_normal((n_paths, steps))
    if antithetic:
        Z = np.vstack([Z, -Z])

    # Simulate log GBM paths (vectorized)
    logS = np.log(S0) + np.cumsum(nudt + sdt * Z, axis=1)
    S    = np.exp(logS)

    # Include the initial price for extrema
    S0_col = np.full((S.shape[0], 1), S0, dtype=float)
    S_full = np.hstack([S0_col, S])  # shape: (paths, steps+1)

    S_max = np.maximum.accumulate(S_full, axis=1)[:, -1]
    S_min = np.minimum.accumulate(S_full, axis=1)[:, -1]
    S_T   = S_full[:, -1]

    if kind == "floating":
        if option == "call":
            payoff = S_T - S_min
        else:  # put
            payoff = S_max - S_T
    else:  # fixed
        if option == "call":
            payoff = np.maximum(S_max - K, 0.0)
        else:
            payoff = np.maximum(K - S_min, 0.0)

    disc = np.exp(-r * T)
    pv   = disc * payoff
    price = pv.mean()
    stderr = pv.std(ddof=1) / np.sqrt(pv.size)
    return price, stderr


if __name__ == "__main__":
    # quick smoke tests
    S0, r, sigma, T = 100.0, 0.05, 0.2, 1.0
    print("Floating call (MC):", price_lookback_mc(S0, T, r, sigma, kind="floating", option="call"))
    print("Floating put  (MC):", price_lookback_mc(S0, T, r, sigma, kind="floating", option="put"))
    print("Fixed call    (MC):", price_lookback_mc(S0, T, r, sigma, kind="fixed", option="call", K=100))
    print("Fixed put     (MC):", price_lookback_mc(S0, T, r, sigma, kind="fixed", option="put",  K=100))
