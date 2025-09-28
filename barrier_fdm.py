import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve

def price_down_and_out_call_barrier(S0, K, B, T, r, sigma, Nt=500, Ns=500):
    """
    Price a down-and-out European call barrier option using Crank-Nicolson finite difference method.
    
    Parameters:
    S0: initial stock price
    K: strike price
    B: barrier level (B < S0)
    T: time to maturity
    r: risk-free rate
    sigma: volatility
    Nt: number of time steps
    Ns: number of space steps
    
    Returns:
    option price at S0
    """
    if B >= S0:
        return 0.0  # Already knocked out
    
    S_max = max(S0 * 3, K * 3)  # Large enough upper bound
    ds = (S_max - B) / Ns
    dt = T / Nt
    
    # Space grid
    S = B + np.arange(0, Ns + 1) * ds
    
    # Initialize value grid
    V = np.zeros((Ns + 1, Nt + 1))
    
    # Payoff at maturity
    payoff = np.maximum(S - K, 0)
    V[:, -1] = payoff
    
    # Boundary conditions
    V[0, :] = 0  # At barrier, value is 0
    tau_grid = np.linspace(T, 0, Nt + 1)  # Time to maturity from T to 0
    V[-1, :] = S_max - K * np.exp(-r * tau_grid)  # Asymptotic behavior for call
    
    # Coefficients
    I = np.arange(0, Ns + 1)
    alpha = 0.25 * dt * (sigma**2 * (S**2 / ds**2) - r * (S / ds))
    beta = -0.5 * dt * (sigma**2 * (S**2 / ds**2) + r)
    gamma = 0.25 * dt * (sigma**2 * (S**2 / ds**2) + r * (S / ds))
    
    # Left matrix (implicit)
    ML_data = [-alpha[2:], 1 - beta[1:Ns], -gamma[1:Ns-1]]
    ML = diags(ML_data, [-1, 0, 1], shape=(Ns-1, Ns-1)).tocsc()
    
    # Right matrix (explicit)
    MR_data = [alpha[2:], 1 + beta[1:Ns], gamma[1:Ns-1]]
    MR = diags(MR_data, [-1, 0, 1], shape=(Ns-1, Ns-1)).tocsc()
    
    # Solve backward in time
    for t in range(Nt - 1, -1, -1):
        boundary_t = np.zeros(Ns - 1)
        # Lower boundary adjustment
        boundary_t[0] = alpha[1] * (V[0, t] + V[0, t + 1])
        # Upper boundary adjustment
        boundary_t[-1] = gamma[Ns - 1] * (V[Ns, t] + V[Ns, t + 1])
        
        b = MR.dot(V[1:Ns, t + 1]) + boundary_t
        V[1:Ns, t] = spsolve(ML, b)
    
    # Interpolate to find value at S0
    idx = np.searchsorted(S, S0) - 1
    if idx < 0 or idx >= Ns:
        raise ValueError("S0 out of grid range")
    w = (S0 - S[idx]) / ds
    price = (1 - w) * V[idx, 0] + w * V[idx + 1, 0]
    
    return price

if __name__ == "__main__":
    S0 = 100  # Initial stock price
    K = 100   # Strike price
    B = 90    # Barrier level
    T = 0.5   # Time to maturity
    r = 0.08  # Risk-free rate
    sigma = 0.3  # Volatility
    
    option_price = price_down_and_out_call_barrier(S0, K, B, T, r, sigma)
    print(f"Down-and-out Call Barrier Option Price: {option_price:.4f}")
    from bsm import bsm
    bsm_price= bsm(S0, K, r, sigma, T, option_type="call")  # For comparison
    print(f"Vanilla Call Option Price (BSM): {bsm_price:.4f}")