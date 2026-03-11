from scipy.stats import norm
import numpy as np

def price_lookback_mc(
    S0: float,
    T: float,
    r: float,
    sigma: float,
    *,
    q: float = 0.0,              # continuous dividend yield
    kind: str = "floating",      # "floating" or "fixed"
    option: str = "call",        # "call" or "put"
    K: float | None = None,      # needed for kind="fixed"
    s_min: float | None = None,  # running min observed up to now
    s_max: float | None = None,  # running max observed up to now
    steps: int = 252,
    n_paths: int = 200_000,
    antithetic: bool = True,
    seed: int | None = 7
):
    """
    Discretely monitored European lookback under GBM with dividend yield q.
    Payoffs continue monitoring from now to T:

      Floating call: S_T - min(s_min, path_min)
      Floating put : max(s_max, path_max) - S_T
      Fixed call   : max(max(s_max, path_max) - K, 0)
      Fixed put    : max(K - min(s_min, path_min), 0)

    Note: discrete-monitoring bias shrinks as `steps`↑; closed-form below is continuous.
    """
    if kind not in {"floating", "fixed"}:
        raise ValueError("kind must be 'floating' or 'fixed'")
    if option not in {"call", "put"}:
        raise ValueError("option must be 'call' or 'put'")
    if kind == "fixed" and K is None:
        raise ValueError("K is required for fixed-strike lookbacks")

    rng  = np.random.default_rng(seed)
    dt   = T / steps
    b    = r - q
    nudt = (b - 0.5 * sigma**2) * dt
    sdt  = sigma * np.sqrt(dt)

    Z = rng.standard_normal((n_paths, steps))
    if antithetic:
        Z = np.vstack([Z, -Z])

    logS = np.log(S0) + np.cumsum(nudt + sdt * Z, axis=1)
    S    = np.exp(logS)

    S0_col = np.full((S.shape[0], 1), S0, dtype=float)
    S_full = np.hstack([S0_col, S])  # (paths, steps+1)
    S_T    = S_full[:, -1]
    path_min = np.minimum.accumulate(S_full, axis=1)[:, -1]
    path_max = np.maximum.accumulate(S_full, axis=1)[:, -1]

    total_min = np.minimum(path_min, s_min) if s_min is not None else path_min
    total_max = np.maximum(path_max, s_max) if s_max is not None else path_max

    if kind == "floating":
        payoff = (S_T - total_min) if option == "call" else (total_max - S_T)
    else:
        payoff = np.maximum(total_max - K, 0.0) if option == "call" else np.maximum(K - total_min, 0.0)

    pv = np.exp(-r * T) * payoff
    price  = pv.mean()
    stderr = pv.std(ddof=1) / np.sqrt(pv.size)
    return price, stderr

def monte_carlo_lookback_general(S0, r, sigma, T, q=0, option_type='floating_call', K=None, current_extremum=None, num_paths=100000, num_steps=252):
    """
    Price a European lookback option (floating or fixed strike, call or put) using Monte Carlo simulation,
    with dividend yield q, and accounting for a current realized extremum.
    
    Parameters:
    - S0: Current stock price
    - r: Risk-free rate
    - sigma: Volatility
    - T: Remaining time to maturity (in years)
    - q: Dividend yield (default 0)
    - option_type: One of 'floating_call', 'floating_put', 'fixed_call', 'fixed_put'
    - K: Strike price (required for fixed strike options)
    - current_extremum: Realized min or max so far (depending on option_type); defaults to S0
    - num_paths: Number of simulation paths
    - num_steps: Number of time steps per path (e.g., 252 for daily)
    
    Returns:
    - Price of the lookback option
    """
    if option_type not in ['floating_call', 'floating_put', 'fixed_call', 'fixed_put']:
        raise ValueError("Invalid option_type")
    
    if 'fixed' in option_type and K is None:
        raise ValueError("Strike K required for fixed strike options")
    
    if current_extremum is None:
        current_extremum = S0
    
    # Validation for current_extremum
    if option_type in ['floating_call', 'fixed_put'] and current_extremum > S0:
        raise ValueError("Current min cannot exceed current price")
    if option_type in ['floating_put', 'fixed_call'] and current_extremum < S0:
        raise ValueError("Current max cannot be below current price")
    
    dt = T / num_steps
    drift = (r - q - 0.5 * sigma**2) * dt
    diffusion = sigma * np.sqrt(dt)
    # Generate random increments
    Z = np.random.normal(0, 1, (num_paths, num_steps))
    # Simulate future paths starting from S0
    paths = S0 * np.exp(np.cumsum(drift + diffusion * Z, axis=1))
    # Compute future extremum
    if option_type in ['floating_call', 'fixed_put']:
        future_extrema = np.min(paths, axis=1)
        overall_extrema = np.minimum(current_extremum, future_extrema)
    else:  # 'floating_put', 'fixed_call'
        future_extrema = np.max(paths, axis=1)
        overall_extrema = np.maximum(current_extremum, future_extrema)
    # Compute payoffs
    ST = paths[:, -1]
    if 'floating' in option_type:
        if 'call' in option_type:
            payoffs = ST - overall_extrema
        else:  # put
            payoffs = overall_extrema - ST
    else:  # fixed
        if 'call' in option_type:
            payoffs = np.maximum(overall_extrema - K, 0)
        else:  # put
            payoffs = np.maximum(K - overall_extrema, 0)
    # Discounted average payoff
    price = np.exp(-r * T) * np.mean(payoffs)
    return price

def closed_form_lookback_general(S0, r, sigma, T, q=0, option_type='floating_call', K=None, current_extremum=None):
    """
    Closed-form price for European lookback option (floating or fixed strike, call or put),
    with dividend yield q, and accounting for a current realized extremum.
    
    Parameters:
    - S0: Current stock price
    - r: Risk-free rate (assumes r > q for formula stability)
    - sigma: Volatility
    - T: Remaining time to maturity (in years)
    - q: Dividend yield (default 0)
    - option_type: One of 'floating_call', 'floating_put', 'fixed_call', 'fixed_put'
    - K: Strike price (required for fixed strike options)
    - current_extremum: Realized min or max so far (depending on option_type); defaults to S0
    
    Returns:
    - Price of the lookback option
    """
    if option_type not in ['floating_call', 'floating_put', 'fixed_call', 'fixed_put']:
        raise ValueError("Invalid option_type")
    
    if 'fixed' in option_type and K is None:
        raise ValueError("Strike K required for fixed strike options")
    
    b = r - q
    if np.isclose(b, 0):
        raise ValueError("Formula assumes r != q; use Monte Carlo for r = q")
    
    if current_extremum is None:
        current_extremum = S0
    
    tau = T
    if tau == 0:
        if 'floating' in option_type:
            if 'call' in option_type:
                return max(S0 - current_extremum, 0)
            else:
                return max(current_extremum - S0, 0)
        else:  # fixed
            if 'call' in option_type:
                return max(current_extremum - K, 0)
            else:
                return max(K - current_extremum, 0)
    
    # Validation for current_extremum
    if option_type in ['floating_call', 'fixed_put'] and current_extremum > S0:
        raise ValueError("Current min cannot exceed current price")
    if option_type in ['floating_put', 'fixed_call'] and current_extremum < S0:
        raise ValueError("Current max cannot be below current price")
    
    N = norm.cdf
    if 'floating' in option_type:
        if 'call' in option_type:
            m = current_extremum
            log_term = np.log(S0 / m)
            a1 = (log_term + (b + 0.5 * sigma**2) * tau) / (sigma * np.sqrt(tau))
            a2 = a1 - sigma * np.sqrt(tau)
            a3 = a1 - (2 * b * np.sqrt(tau)) / sigma
            term1 = S0 * np.exp(-q * tau) * N(a1)
            term2 = -m * np.exp(-r * tau) * N(a2)
            term3 = - (S0 * np.exp(-q * tau) * sigma**2 / (2 * b)) * (N(-a1) - np.exp(-b * tau) * (m / S0)**(2 * b / sigma**2) * N(-a3))
            price = term1 + term2 + term3
        else:  # floating_put
            M = current_extremum
            log_term = np.log(S0 / M)
            a1 = (log_term + (b + 0.5 * sigma**2) * tau) / (sigma * np.sqrt(tau))
            a2 = a1 - sigma * np.sqrt(tau)
            a3 = a1 - (2 * b * np.sqrt(tau)) / sigma
            term1 = -S0 * np.exp(-q * tau) * N(-a1)
            term2 = M * np.exp(-r * tau) * N(-a2)
            term3 = (S0 * np.exp(-q * tau) * sigma**2 / (2 * b)) * (N(a1) - np.exp(-b * tau) * (M / S0)**(2 * b / sigma**2) * N(a3))
            price = term1 + term2 + term3
    else:  # fixed strike
        def compute_H(S, tau, K, r, q, sigma, b):  # For fixed_call helper
            d1 = (np.log(S / K) + (b + 0.5 * sigma**2) * tau) / (sigma * np.sqrt(tau))
            d2 = d1 - sigma * np.sqrt(tau)
            d3 = d1 - (2 * b * np.sqrt(tau)) / sigma
            vanilla = S * np.exp(-q * tau) * N(d1) - K * np.exp(-r * tau) * N(d2)
            adjust1 = (sigma**2 / (2 * b)) * S * np.exp(-q * tau) * N(d1)
            adjust2 = - (sigma**2 / (2 * b)) * S * np.exp(-r * tau) * (S / K)**(-2 * b / sigma**2) * N(d3)  # Adjusted to match no-q case
            # Note: Simplifies to Kwok's form when q=0
            return vanilla + adjust1 + adjust2
        
        def compute_h(S, tau, K, r, q, sigma, b):  # For fixed_put helper
            d1 = (np.log(S / K) + (b + 0.5 * sigma**2) * tau) / (sigma * np.sqrt(tau))
            d2 = d1 - sigma * np.sqrt(tau)
            d3 = d1 - (2 * b * np.sqrt(tau)) / sigma
            vanilla = K * np.exp(-r * tau) * N(-d2) - S * np.exp(-q * tau) * N(-d1)
            adjust1 = - (sigma**2 / (2 * b)) * S * np.exp(-q * tau) * N(-d1)
            adjust2 = (sigma**2 / (2 * b)) * S * np.exp(-r * tau) * (S / K)**(-2 * b / sigma**2) * N(-d3)
            return vanilla + adjust1 + adjust2
        
        if 'call' in option_type:
            M = current_extremum
            if M <= K:
                price = compute_H(S0, tau, K, r, q, sigma, b)
            else:
                price = np.exp(-r * tau) * (M - K) + compute_H(S0, tau, M, r, q, sigma, b)
        else:  # fixed_put
            m = current_extremum
            if m >= K:
                price = compute_h(S0, tau, K, r, q, sigma, b)
                # print(f"Debug: price without extra term: {price}")
            else:
                price = np.exp(-r * tau) * (K - m) + compute_h(S0, tau, m, r, q, sigma, b)
    return price


if __name__ == "__main__":

    # Example from book Haug
    # price = closed_form_lookback_general(S0=120, r=0.1, sigma=0.3, T=0.5, q=0.06, option_type='floating_call', current_extremum=100)
    # print(price)
    floating = True
    compare_with_mc = False
    for T in [0.5, 1]:
        for K in [95,100, 105]:
            print(f"T={T}, K={K}: ", end="")
            for option_type in ['call', 'put']:
                for sigma in [0.1, 0.2, 0.3]:
                    if floating:
                        price = closed_form_lookback_general(S0=100, r=0.1, sigma=sigma, T=T, q=0, option_type=f"floating_{option_type}", K= K, current_extremum=100)
                        price_mc = monte_carlo_lookback_general(S0=100, r=0.1, sigma=sigma, T=T, q=0, option_type=f"floating_{option_type}", K=K, current_extremum=100)
                        price_mc2 = price_lookback_mc(S0=100, T=T, r=0.1, sigma=sigma, q=0, kind="floating", option=option_type, K=K, s_max=100 if option_type=="call" else None, s_min=100 if option_type=="put" else None, steps=252, n_paths=100000)[0]
                        print(f"{price:.04f} ({price_mc:04f}, {price_mc2:04f})", end=", ")
                    else:                        
                        price = closed_form_lookback_general(S0=100, r=0.1, sigma=sigma, T=T, q=0, option_type=f"fixed_{option_type}", K= K, current_extremum=100)
                        price_mc = monte_carlo_lookback_general(S0=100, r=0.1, sigma=sigma, T=T, q=0, option_type=f"fixed_{option_type}", K=K, current_extremum=100)
                        price_mc2 = price_lookback_mc(S0=100, T=T, r=0.1, sigma=sigma, q=0, kind="fixed", option=option_type, K=K, s_max=100 if option_type=="call" else None, s_min=100 if option_type=="put" else None, steps=252, n_paths=100000)[0]
                        print(f"{price:.04f} ({price_mc:04f}, {price_mc2:04f})", end=", ")
            print()
    # Example for fixed put with q:
    # price = closed_form_lookback_general(S0=100, r=0.05, sigma=0.2, T=1, q=0.03, option_type='fixed_put', K=100, current_extremum=95)
    # print(price)