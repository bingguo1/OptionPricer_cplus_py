# Option Greeks Calculation: Lookback and Asian Options

This repository contains comprehensive implementations for calculating Greeks of Lookback and Asian options using both **Pathwise Derivative** and **Likelihood Ratio** methods.

## Files Overview

### Main Implementation Files

1. **`lookback_greeks.py`** - Greeks calculation for lookback options
2. **`asian_greeks.py`** - Greeks calculation for Asian options  
3. **`test_greeks.py`** - Comprehensive testing and demonstration script

### Features

Both implementations calculate the following Greeks:

- **Delta (Δ)**: Sensitivity to underlying asset price
- **Gamma (Γ)**: Second-order sensitivity to underlying price
- **Vega (ν)**: Sensitivity to volatility
- **Theta (Θ)**: Time decay
- **Rho (ρ)**: Sensitivity to interest rate

## Lookback Options (`lookback_greeks.py`)

### Supported Option Types

- **Floating Lookback Call**: Payoff = S_T - min(S_t)
- **Floating Lookback Put**: Payoff = max(S_t) - S_T
- **Fixed Lookback Call**: Payoff = max(max(S_t) - K, 0)
- **Fixed Lookback Put**: Payoff = max(K - min(S_t), 0)

### Methods Implemented

1. **Pathwise Derivative Method**
   - Direct differentiation of payoff functions
   - Handles discontinuities in extrema calculations
   - More stable for Delta and Gamma

2. **Likelihood Ratio Method**
   - Uses score functions of the probability density
   - Better for Vega and Rho calculations
   - Can have higher variance

### Usage Example

```python
from lookback_greeks import LookbackOptionGreeks

# Create calculator
calculator = LookbackOptionGreeks(
    S0=100.0,           # Initial stock price
    r=0.05,             # Risk-free rate
    q=0.02,             # Dividend yield
    sigma=0.2,          # Volatility
    T=1.0,              # Time to maturity
    kind="floating",    # "floating" or "fixed"
    option_type="call", # "call" or "put"
    K=None,             # Strike (required for fixed)
    n_paths=100000,     # Monte Carlo paths
    n_steps=252,        # Time steps
    seed=42
)

# Calculate all Greeks
results = calculator.calculate_all_greeks()
calculator.print_results(results)
```

## Asian Options (`asian_greeks.py`)

### Supported Option Types

- **Arithmetic Asian Call**: Payoff = max(A_arithmetic - K, 0)
- **Arithmetic Asian Put**: Payoff = max(K - A_arithmetic, 0)
- **Geometric Asian Call**: Payoff = max(A_geometric - K, 0)
- **Geometric Asian Put**: Payoff = max(K - A_geometric, 0)

### Special Features

- **Closed-form validation** for geometric Asian options
- **Discrete averaging** with configurable observation points
- **Comparison with analytical solutions** where available

### Usage Example

```python
from asian_greeks import AsianOptionGreeks

# Create calculator
calculator = AsianOptionGreeks(
    S0=100.0,                    # Initial stock price
    K=100.0,                     # Strike price
    r=0.05,                      # Risk-free rate
    q=0.02,                      # Dividend yield
    sigma=0.2,                   # Volatility
    T=1.0,                       # Time to maturity
    average_type="arithmetic",   # "arithmetic" or "geometric"
    option_type="call",          # "call" or "put"
    n_obs=50,                    # Observation points
    n_paths=100000,              # Monte Carlo paths
    seed=42
)

# Calculate all Greeks
results = calculator.calculate_all_greeks()
calculator.print_results(results)
```

## Testing and Validation (`test_greeks.py`)

The testing script provides:

- **Comprehensive testing** of all option types
- **Method comparison** between pathwise and likelihood ratio
- **Accuracy validation** against closed-form solutions
- **Sensitivity analysis** across different parameters
- **Performance benchmarking**

### Run Tests

```bash
cd Option_Pricing
python test_greeks.py
```

## Mathematical Background

### Pathwise Derivative Method

For a payoff function V(S), the pathwise derivative calculates:

```
∂V/∂θ = E[∂V/∂S × ∂S/∂θ]
```

Where θ is the parameter of interest (S₀, σ, r, etc.).

### Likelihood Ratio Method

Uses the score function approach:

```
∂E[V]/∂θ = E[V × ∂ln f/∂θ]
```

Where f is the probability density of the underlying process.

## Key Implementation Details

### Lookback Options

- **Extrema tracking**: Careful handling of maximum/minimum calculations
- **Path dependence**: Full path simulation required
- **Discrete monitoring**: Uses daily steps (252 per year by default)

### Asian Options

- **Average calculation**: Both arithmetic and geometric methods
- **Numerical stability**: Log-space calculations for geometric averages
- **Validation**: Geometric Asian has closed-form solutions for comparison

## Accuracy and Performance

### Typical Accuracy (with 100,000 paths):

- **Price accuracy**: ~0.01 for at-the-money options
- **Delta accuracy**: ~0.001 (pathwise method)
- **Vega accuracy**: ~0.1-1.0 depending on volatility

### Performance Considerations:

- **Memory usage**: O(n_paths × n_steps) for path storage
- **Computational time**: ~1-5 seconds per option on modern hardware
- **Convergence**: √n convergence rate for Monte Carlo

## Parameter Guidelines

### Recommended Settings:

- **n_paths**: 50,000-100,000 for production use
- **n_steps**: 252 (daily) for annual options
- **seed**: Fix for reproducible results
- **vol range**: 0.1-0.5 for realistic scenarios

### Accuracy vs Speed Trade-offs:

- More paths → higher accuracy, longer computation
- More time steps → less discretization bias, longer computation
- Pathwise method → more stable, but requires more computation for some Greeks

## Error Analysis

The implementation includes comprehensive error checking:

- **Parameter validation**: Ensures valid option configurations
- **Numerical stability**: Guards against extreme parameter values
- **Convergence monitoring**: Built-in comparison with analytical solutions

## Future Enhancements

Possible extensions include:

1. **American-style exercise** for early exercise features
2. **Jump-diffusion models** beyond geometric Brownian motion
3. **Multi-asset versions** for basket options
4. **GPU acceleration** for large-scale computations
5. **Advanced variance reduction** techniques

## References

1. Glasserman, P. (2004). *Monte Carlo Methods in Financial Engineering*
2. Hull, J. (2018). *Options, Futures, and Other Derivatives*
3. Broadie, M. & Glasserman, P. (1996). "Estimating security price derivatives using simulation"

---

*This implementation is for educational and research purposes. Please validate thoroughly before using in production environments.*