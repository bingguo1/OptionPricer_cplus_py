# Exotic Option Pricing & Greeks

A full-stack implementation of exotic option pricing and Greeks calculation, developed in three layers:

1. **Python prototypes** (`python_implementation/`) — readable reference implementations
2. **C++ core** (`cpp_implementation/`) — high-performance, optimized library (~20–100× faster)
3. **Python API** (`python_api/`) — pybind11 bindings that expose the C++ library as a native Python module

## Table of Contents

- [Overview](#overview)
- [Project Structure](#project-structure)
- [Pricing Methods Summary](#pricing-methods-summary)
- [Greeks Calculation Methods Summary](#greeks-calculation-methods-summary)
- [Implementation Details](#implementation-details)
  - [Asian Options](#asian-options)
  - [Barrier Options](#barrier-options)
  - [Lookback Options](#lookback-options)
  - [Greeks Calculation](#greeks-calculation)
- [C++ Implementation](#c-implementation)
- [Python API (pybind11 Wrapper)](#python-api-pybind11-wrapper)
- [Quick Start](#quick-start)
- [References](#references)

---

## Overview

This project implements pricing and sensitivity (Greeks) calculation for three families of path-dependent exotic options under Geometric Brownian Motion (GBM):

| Option Family | Subtypes |
|---|---|
| **Asian** | Arithmetic-average, Geometric-average; Continuous & Discrete monitoring |
| **Barrier** | Up-and-Out, Up-and-In, Down-and-Out, Down-and-In; Call & Put; with optional rebate |
| **Lookback** | Floating-strike (call/put), Fixed-strike (call/put); Continuous & Discrete monitoring |

All models support a dividend yield `q` via the cost-of-carry parameterisation `b = r − q`.

---

## Project Structure

```
Option_Pricing/
├── python_implementation/     # Pure-Python reference implementations
│   ├── bsm.py                 # Black-Scholes-Merton vanilla baseline
│   ├── asian_option_comprehensive.py   # Asian: closed-form + MC
│   ├── asian_greeks.py        # Asian: pathwise + LR + closed-form Greeks
│   ├── barrier_closed_form.py # Barrier: full Rubinstein-Reiner closed form
│   ├── barrier_fdm.py         # Barrier: Crank-Nicolson FDM (down-and-out call)
│   ├── barrier_mc.py          # Barrier: MC with Brownian bridge + antithetics
│   ├── barrier_greeks.py      # Barrier: pathwise + LR + FD Greeks
│   ├── lookback_closed_form.py        # Lookback: Goldman-Sosin-Gatto closed form
│   ├── lookback_closedform_grok.py    # Lookback: extended closed form with running extremum
│   ├── lookback_fdm.py        # Lookback: Crank-Nicolson FDM (floating strike)
│   ├── lookback_mc.py         # Lookback: MC with antithetics
│   ├── lookback_greeks.py     # Lookback: pathwise + LR + FD Greeks
│   ├── test_asian.py
│   └── test_greeks.py
│
├── cpp_implementation/        # C++ high-performance core
│   ├── option_utils.hpp/cpp   # Shared utilities, RNG, result structs
│   ├── asian_options.hpp/cpp  # Asian pricing (MC + closed form)
│   ├── asian_greeks.hpp/cpp   # Asian Greeks (pathwise, LR, FD, closed form)
│   ├── barrier_options.hpp/cpp # Barrier pricing (MC + closed form)
│   ├── barrier_greeks.hpp/cpp  # Barrier Greeks (pathwise, LR, FD)
│   ├── lookback_options.hpp/cpp # Lookback pricing (MC + closed form)
│   ├── lookback_greeks.hpp/cpp  # Lookback Greeks (pathwise, LR, FD)
│   ├── lookback_fdm.hpp/cpp    # Lookback FDM (Crank-Nicolson, floating strike)
│   ├── main.cpp               # Test driver
│   └── Makefile
│
└── python_api/                # pybind11 Python bindings
    ├── python_bindings.cpp    # pybind11 module definition
    ├── option_pricing_py.py   # High-level Pythonic wrapper classes
    ├── setup.py
    └── Makefile
```

---

## Pricing Methods Summary

### Asian Options

| Option Type | Method | Notes |
|---|---|---|
| **Geometric Asian** (continuous) | Closed Form | Adjusted BSM formula; σ_adj = σ/√3 |
| **Geometric Asian** (discrete, n obs) | Closed Form | σ_adj = σ√((2n+1)/(6n)) |
| **Arithmetic Asian** (continuous) | Monte Carlo | GBM paths, continuous averaging approx. |
| **Arithmetic Asian** (discrete, n obs) | Monte Carlo | Exact discrete observation times |

Both call and put variants. Dividend yield supported via `q`.

### Barrier Options

| Option Type | Method | Notes |
|---|---|---|
| **All 4 types** (Up/Down × Out/In, call/put) | Closed Form | Full Rubinstein-Reiner formula with rebate (at-hit or at-expiry) |
| **All 4 types** (call/put) | Monte Carlo | Exact GBM steps + Brownian bridge crossing probability + antithetic variates + control variate |
| **Down-and-Out Call** | FDM (Crank-Nicolson) | Space grid on S directly; implicit-explicit scheme |

### Lookback Options

| Option Type | Method | Notes |
|---|---|---|
| **Floating-strike** call/put | Closed Form | Goldman-Sosin-Gatto formula; b = r − q |
| **Fixed-strike** call/put | Closed Form | Derived from auxiliary functions H(·) and h(·) |
| **Floating-strike** call/put | Monte Carlo | Antithetic variates; discrete monitoring bias decreases with steps |
| **Fixed-strike** call/put | Monte Carlo | Same simulation, different payoff |
| **Floating-strike** call/put | FDM (Crank-Nicolson) | PDE reduction via log-ratio transformation; Thomas algorithm solver |

---

## Greeks Calculation Methods Summary

Greeks computed: **Delta (Δ)**, **Gamma (Γ)**, **Vega (ν)**, **Theta (Θ)**, **Rho (ρ)**

### Asian Options

| Method | Delta | Gamma | Vega | Theta | Rho |
|---|---|---|---|---|---|
| **Pathwise Derivative** | ✓ | ✓ (FD on Δ) | ✓ (FD on σ) | ✓ (FD on T) | ✓ (FD on r) |
| **Likelihood Ratio (LR)** | ✓ | — | ✓ | ✓ | ✓ |
| **Closed Form** (geometric only) | ✓ | ✓ | ✓ | ✓ | ✓ |

### Barrier Options

| Method | Delta | Gamma | Vega | Theta | Rho |
|---|---|---|---|---|---|
| **Pathwise Derivative** | ✓ | ✓ (FD on Δ) | ✓ | ✓ (FD on T) | ✓ (FD on r) |
| **Likelihood Ratio (LR)** | ✓ | — | ✓ | ✓ | ✓ |
| **Finite Difference (FD)** | ✓ | ✓ | ✓ | ✓ | ✓ |

### Lookback Options

| Method | Delta | Gamma | Vega | Theta | Rho |
|---|---|---|---|---|---|
| **Pathwise Derivative** | ✓ | ✓ (FD on Δ) | ✓ | ✓ (FD on T) | ✓ (FD on r) |
| **Likelihood Ratio (LR)** | ✓ | — | ✓ | ✓ | ✓ |
| **Finite Difference (FD)** | ✓ | ✓ | ✓ | ✓ | ✓ |

---

## Implementation Details

### Asian Options

#### Geometric Asian — Closed Form

The geometric average of log-normal prices is itself log-normal, which allows an exact BSM-style formula with adjusted parameters.

**Continuous monitoring:**

$$\sigma_{\text{adj}} = \frac{\sigma}{\sqrt{3}}, \quad
\rho = \frac{1}{2}\!\left(r - q - \frac{\sigma^2}{2} + \sigma_{\text{adj}}^2\right)$$

$$C = e^{-rT}\!\left[S_0 e^{(\rho - q)T} N(d_1) - K N(d_2)\right]$$

**Discrete monitoring** (n observations):

$$\sigma_{\text{adj}} = \sigma\sqrt{\frac{2n+1}{6n}}$$

The adjusted volatility and drift substitute directly into the Black-Scholes formula.

#### Arithmetic Asian — Monte Carlo

Because the arithmetic average of log-normals has no closed form, Monte Carlo simulation is used:

1. Simulate GBM paths: $S_{t+\Delta t} = S_t \exp\!\left[(r - q - \tfrac{\sigma^2}{2})\Delta t + \sigma\sqrt{\Delta t}\,Z\right]$
2. Average stock prices at observation times.
3. Payoff: $\max(A - K, 0)$ for a call, $\max(K - A, 0)$ for a put.
4. Discount to present value; estimate standard error.

Both continuous (many fine steps) and discrete (exact observation-time jumps) averaging are supported.

---

### Barrier Options

#### Closed Form — Rubinstein-Reiner

The full Rubinstein-Reiner (1991) analytic solution handles all eight barrier types (4 barrier structures × call/put). The formula builds six auxiliary terms (A, B, C, D, E, F) from normal CDF evaluations:

- **A**: Standard BSM price component
- **B**: BSM evaluated at the barrier level H instead of K
- **C, D**: Mirror-image terms using $(H/S)^{2(\mu+1)}$ and $(H/S)^{2\mu}$ factors
- **E**: Rebate paid at expiry (discounted)
- **F**: Rebate paid at barrier hit (uses $\lambda$ from the reflection principle)

The correct combination of these terms is selected by the barrier direction (up/down) and knock-in/out flag, and the relative position of K to H.

#### Monte Carlo with Brownian Bridge

Naïve discrete monitoring misses barrier crossings that occur between time steps. The implementation improves this using the **Brownian bridge barrier-crossing probability**:

$$P(\text{cross} \mid S_t = s_1, S_{t+\Delta t} = s_2) = \exp\!\left(\frac{-2\,(b - \ln s_1)(b - \ln s_2)}{\sigma^2 \Delta t}\right)$$

where $b = \ln H$. Additional variance-reduction techniques are applied:
- **Antithetic variates**: paired paths with $-Z$ reduce variance by ~30–50%.
- **Control variate**: the corresponding vanilla Black-Scholes price adjusts the raw MC estimate.

#### FDM (Crank-Nicolson) — Down-and-Out Call

The Black-Scholes PDE is discretised on the grid $S \in [B, S_{\max}]$, backward in time from expiry to now:

$$\frac{\partial V}{\partial t} + \frac{1}{2}\sigma^2 S^2 \frac{\partial^2 V}{\partial S^2} + rS\frac{\partial V}{\partial S} - rV = 0$$

The Crank-Nicolson scheme uses half-implicit, half-explicit steps, yielding second-order accuracy in both time and space. Boundary conditions: $V(B, t) = 0$ (barrier), $V(S_{\max}, t) = S_{\max} - Ke^{-r(T-t)}$ (asymptotic call).

---

### Lookback Options

#### Closed Form — Goldman-Sosin-Gatto (with cost-of-carry)

The formulas are parameterised by the cost-of-carry $b = r - q$.

**Floating-strike call** (payoff: $S_T - \min_t S_t$):

$$C = S e^{-qT} N(d) - m e^{-rT} N(d - \sigma\sqrt{T}) + \frac{\sigma^2}{2b} S e^{-rT}\!\left[\left(\frac{S}{m}\right)^{-2b/\sigma^2}\!N\!\left(-d + \frac{2b}{\sigma}\sqrt{T}\right) - e^{bT}N(-d)\right]$$

where $d = \frac{\ln(S/m) + (b + \sigma^2/2)T}{\sigma\sqrt{T}}$ and $m$ is the running minimum.

**Fixed-strike** variants are derived from auxiliary functions $H(S, T; K)$ and $h(S, T; K)$ that price the expected discounted maximum and minimum respectively, decomposing fixed lookbacks into floating components.

#### Monte Carlo

Vectorised simulation tracks the running maximum and minimum across all paths simultaneously using `np.maximum.accumulate` / `np.minimum.accumulate`. Antithetic variates (`−Z` pairs) are used for variance reduction. The initial stock price is included in the extremum tracking to avoid bias.

#### FDM (Crank-Nicolson) — Floating-Strike Options

A **log-ratio coordinate transformation** reduces the 2D PDE (depending on both $S$ and the running extremum) to a 1D PDE:

| Option | Transformation | PDE variable | Boundary at 0 |
|---|---|---|---|
| Floating-strike Put | $x = \ln(M/S)$ | $U(x, \tau)$ | Neumann (reflection) |
| Floating-strike Call | $z = \ln(S/m)$ | $V(z, \tau)$ | Neumann (reflection) |

The resulting constant-coefficient PDE is solved backward in time with the Crank-Nicolson scheme. The tridiagonal linear system at each time step is solved with the **Thomas algorithm** (LU factorisation for tridiagonal matrices, $O(N)$ per step). The Neumann condition at the origin (`dU/dx = 0` at `x = 0`) is implemented by modifying the first off-diagonal entry of the matrix.

---

## Greeks Calculation

Three Monte Carlo Greeks methods are implemented for all three option families:

### 1. Pathwise Derivative Method

Differentiates the payoff function along each simulated path and averages:

$$\hat{\Delta} = e^{-rT} \frac{1}{N} \sum_{i=1}^{N} \frac{\partial f(S^{(i)})}{\partial S_0}$$

For a path starting at $S_0$, each stock price at time $t$ satisfies $S_t \propto S_0$, so the sensitivity propagates multiplicatively: $\partial S_t / \partial S_0 = S_t / S_0$.

- **Asian**: $\partial A_{\text{arith}} / \partial S_0 = \bar{S} / S_0$ (arithmetic); $\partial A_{\text{geom}} / \partial S_0 = A_{\text{geom}} / S_0$ (geometric).
- **Lookback**: Tracks which path element achieves the extremum; the derivative is $S_{\text{ext}} / S_0$ if the extremum is not the initial price.
- **Barrier**: Delta is $0$ for knocked-out paths; for surviving paths, $\partial S_T / \partial S_0 = S_T / S_0$.

Pathwise Delta is exact (no bias from finite differences) but requires differentiability of the payoff. Gamma is estimated via a finite-difference bump on the pathwise Delta.

### 2. Likelihood Ratio (Score Function) Method

Differentiates the sampling density rather than the payoff:

$$\hat{\Delta}^{LR} = e^{-rT} \frac{1}{N} \sum_{i=1}^{N} f(S^{(i)}) \cdot w_\Delta^{(i)}$$

where the score (weight) for Delta is:

$$w_\Delta = \frac{\partial \ln p(Z)}{\partial S_0} = \frac{\sum_t Z_t}{S_0 \sigma \sqrt{T}}$$

Weights for other Greeks use the score functions of the GBM density with respect to $\sigma$, $r$, and $T$. The LR method works for discontinuous payoffs (e.g. binary options) but has higher variance than pathwise, especially for Delta.

### 3. Finite Difference (Bump-and-Reprice) Method

A central-difference numerical bump applied to each parameter:

$$\hat{\Delta}^{FD} = \frac{V(S_0 + \epsilon) - V(S_0 - \epsilon)}{2\epsilon}$$

The **same random seed** is used for all bump evaluations to ensure common random numbers, which significantly reduces the noise in the finite-difference estimate. This method is used as a validation benchmark and for Greeks where analytical expressions are not available (e.g., Gamma from closed form, Theta for barrier options).

---

## C++ Implementation

The C++ core (`cpp_implementation/`) mirrors the Python implementations with performance in mind:

- **Namespace structure**: `AsianOptions`, `BarrierOptions`, `LookbackOptions`, `AsianGreeks`, `BarrierGreeks`, `LookbackGreeks`, `LookbackFDM`, `OptionUtils`
- **RNG**: Mersenne Twister (`std::mt19937`) with `std::normal_distribution` for reproducible paths
- **FDM solver**: In-place Thomas algorithm for the tridiagonal system — $O(N)$ per time step, ~27× faster than the SciPy sparse-solver equivalent in Python
- **Variance reduction**: Antithetic variates and control variates implemented as compile-time flags
- **Build**: `Makefile` with `-O3 -march=native -ffast-math` optimisation flags; targets for debug, release, static/shared library, and testing

**Performance comparison (floating-strike lookback FDM, 400×400 grid):**

| Implementation | Time |
|---|---|
| Python (SciPy sparse) | ~81 ms |
| C++ (Thomas algorithm) | ~3 ms |
| **Speedup** | **~27×** |

Overall Monte Carlo speedup across all option types: **20–100×**.

---

## Python API (pybind11 Wrapper)

`python_api/` exposes the full C++ library to Python via [pybind11](https://pybind11.readthedocs.io/), providing:

- **Enum bindings** for barrier types, lookback kinds, option types
- **Function bindings** for pricing and Greeks
- **Class bindings** for Greeks calculators (`barrier.Greeks`, `lookback.Greeks`, `asian.Greeks`)
- **FDM class binding** (`lookback.FDM`) with access to the full solution grid

A thin Pythonic wrapper (`option_pricing_py.py`) converts string arguments to enums and provides docstrings and type hints.

### Installation

```bash
cd python_api
pip install numpy pybind11 setuptools
make setup-dev   # or: python setup.py build_ext --inplace
```

### Usage

```python
import option_pricing_py as op

# ── Barrier option ───────────────────────────────────────────────────────────
price = op.barrier.price(
    S0=100, K=100, T=1.0, r=0.05, sigma=0.2,
    barrier=120, rebate=0.0,
    barrier_type='up_and_out',
    option_type='call',
    method='monte_carlo',      # or 'closed_form'
    num_paths=100_000
)

# Greeks via three methods
g = op.barrier.Greeks(S0=100, K=100, T=1.0, r=0.05, sigma=0.2,
                      barrier=120, rebate=0.0,
                      barrier_type='up_and_out', option_type='call')
results = g.calculate_all()   # {'pathwise': {...}, 'likelihood_ratio': {...}, 'finite_difference': {...}}

# ── Lookback option ──────────────────────────────────────────────────────────
price = op.lookback.price(S0=100, T=1.0, r=0.05, sigma=0.2,
                          lookback_type='floating_call',
                          method='closed_form')

fdm = op.lookback.FDM(S0=100, T=1.0, r=0.05, sigma=0.2, Nt=500, Nx=500)
put_price = fdm.price_floating_put()
call_price = fdm.price_floating_call()

# ── Asian option ─────────────────────────────────────────────────────────────
price = op.asian.price(S0=100, K=100, T=1.0, r=0.05, q=0.02, sigma=0.2,
                       average_type='geometric',
                       option_type='call',
                       method='closed_form',
                       n_obs=252)
```

---

## References

- Glasserman, P. (2003). *Monte Carlo Methods in Financial Engineering*. Springer.
- Haug, E. G. (2007). *The Complete Guide to Option Pricing Formulas* (2nd ed.). McGraw-Hill.
- Hull, J. (2014). *Options, Futures and Other Derivatives* (9th ed.). China Machine Press.
- Goldman, M. B., Sosin, H. B., & Gatto, M. A. (1979). Path-dependent options. *Journal of Finance*, 34(5), 1111–1127.
- Rubinstein, M., & Reiner, E. (1991). Breaking down the barriers. *Risk*, 4(8), 28–35.
- Broadie, M., & Glasserman, P. (1996). Estimating security price derivatives using simulation. *Management Science*, 42(2), 269–285.

## Maintainer

[@ITNeri](https://github.com/ITNeri)

## License

[MIT](https://github.com/ITNeri/Option_Pricing/blob/main/license.txt)
