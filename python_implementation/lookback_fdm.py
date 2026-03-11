import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve

def price_floating_strike_lookback_put(S0, T, r, sigma, Nt=500, Nx=500):
    """
    Price a floating-strike European lookback put option using Crank-Nicolson finite difference method.
    Payoff: max_{0<=t<=T} S_t - S_T
    
    Parameters:
    S0: initial stock price (also initial max)
    T: time to maturity
    r: risk-free rate
    sigma: volatility
    Nt: number of time steps
    Nx: number of space steps in x = ln(M/S)
    
    Returns:
    option price at S0
    """
    a = 0.5 * sigma**2
    b = - (r + 0.5 * sigma**2)
    x_max = max(4.0, sigma * np.sqrt(T) * 4)  # Adjust as needed for accuracy
    dx = x_max / Nx
    dt = T / Nt
    
    # Space grid
    x = np.arange(0, Nx + 1) * dx
    
    # Time grid (tau from T to 0, but array index 0 = T, -1 = 0)
    tau_grid = np.linspace(T, 0, Nt + 1)
    
    # Initialize value grid U(x, tau)
    U = np.zeros((Nx + 1, Nt + 1))
    
    # Terminal condition at tau = 0
    U[:, -1] = np.exp(x) - 1
    
    # Boundary at x_max
    U[-1, :] = np.exp(-r * tau_grid) * np.exp(x_max)
    
    # Coefficients (constant)
    alpha = 0.25 * dt * (2 * a / dx**2 - b / dx)
    beta = -0.5 * dt * (2 * a / dx**2)
    gamma = 0.25 * dt * (2 * a / dx**2 + b / dx)
    
    # Left matrix (implicit)
    lower_data = [-alpha] * (Nx - 1)
    diag_data = [1 - beta] * Nx
    upper_data = [-gamma] * (Nx - 1)
    
    # Modify for Neumann at x=0: add alpha to gamma for first upper
    upper_data[0] = - (gamma + alpha)
    
    ML = diags([lower_data, diag_data, upper_data], [-1, 0, 1], shape=(Nx, Nx)).tocsc()
    
    # Right matrix (explicit)
    lower_data_r = [alpha] * (Nx - 1)
    diag_data_r = [1 + beta] * Nx
    upper_data_r = [gamma] * (Nx - 1)
    
    # Modify for Neumann at x=0
    upper_data_r[0] = gamma + alpha
    
    MR = diags([lower_data_r, diag_data_r, upper_data_r], [-1, 0, 1], shape=(Nx, Nx)).tocsc()
    
    # Solve backward in time
    for t in range(Nt - 1, -1, -1):
        boundary_t = np.zeros(Nx)
        # Upper boundary adjustment for last row
        boundary_t[-1] = gamma * (U[Nx, t] + U[Nx, t + 1])
        
        b = MR @ U[0:Nx, t + 1] + boundary_t
        U[0:Nx, t] = spsolve(ML, b)
    
    # Price = S0 * U(0, T)
    price = S0 * U[0, 0]
    
    return price

def price_floating_strike_lookback_call(S0, T, r, sigma, Nt=500, Nx=500):
    """
    Price a floating-strike European lookback call option using Crank-Nicolson finite difference method.
    Payoff: S_T - min_{0<=t<=T} S_t
    
    Parameters:
    S0: initial stock price (also initial min)
    T: time to maturity
    r: risk-free rate
    sigma: volatility
    Nt: number of time steps
    Nx: number of space steps in z = ln(S/m)
    
    Returns:
    option price at S0
    """
    a = 0.5 * sigma**2
    b = r + 0.5 * sigma**2  # Note the positive sign
    z_max = max(4.0, sigma * np.sqrt(T) * 4)
    dz = z_max / Nx
    dt = T / Nt
    
    # Space grid
    z = np.arange(0, Nx + 1) * dz
    
    # Time grid
    tau_grid = np.linspace(T, 0, Nt + 1)
    
    # Initialize value grid h(z, tau)
    h = np.zeros((Nx + 1, Nt + 1))
    
    # Terminal condition at tau = 0
    h[:, -1] = 1 - np.exp(-z)
    
    # Boundary at z_max
    h[-1, :] = 1 - np.exp(-r * tau_grid - z_max)
    
    # Coefficients
    alpha = 0.25 * dt * (2 * a / dz**2 - b / dz)
    beta = -0.5 * dt * (2 * a / dz**2)
    gamma = 0.25 * dt * (2 * a / dz**2 + b / dz)
    
    # Left matrix (implicit)
    lower_data = [-alpha] * (Nx - 1)
    diag_data = [1 - beta] * Nx
    upper_data = [-gamma] * (Nx - 1)
    
    # Modify for Neumann at z=0
    upper_data[0] = - (gamma + alpha)
    
    ML = diags([lower_data, diag_data, upper_data], [-1, 0, 1], shape=(Nx, Nx)).tocsc()
    
    # Right matrix (explicit)
    lower_data_r = [alpha] * (Nx - 1)
    diag_data_r = [1 + beta] * Nx
    upper_data_r = [gamma] * (Nx - 1)
    
    # Modify for Neumann at z=0
    upper_data_r[0] = gamma + alpha
    
    MR = diags([lower_data_r, diag_data_r, upper_data_r], [-1, 0, 1], shape=(Nx, Nx)).tocsc()
    
    # Solve backward in time
    for t in range(Nt - 1, -1, -1):
        boundary_t = np.zeros(Nx)
        # Upper boundary adjustment
        boundary_t[-1] = gamma * (h[Nx, t] + h[Nx, t + 1])
        
        b = MR @ h[0:Nx, t + 1] + boundary_t
        h[0:Nx, t] = spsolve(ML, b)
    
    # Price = S0 * h(0, T)
    price = S0 * h[0, 0]
    
    return price


if __name__ == "__main__":
    # Simple test
    S0 = 100.0
    m0 = 100.0
    r = 0.1
    q = 0.0
    sigma = 0.2
    T = 0.5
    for sigma in [0.1, 0.2, 0.3]:
        call_price = price_floating_strike_lookback_call(S0, T, r, sigma)
        print(f"{call_price:.4f}", end=", ")
    for sigma in [0.1, 0.2, 0.3]:
        put_price = price_floating_strike_lookback_put(S0, T, r, sigma)
        print(f"{put_price:.4f}", end=", ")
