# -*- coding: utf-8 -*-

"""
Lookback Option Greeks Calculation

This module implements Greeks calculation for lookback options using:
1. Pathwise derivative method (for Delta, Gamma, Vega, Theta)
2. Likelihood ratio method (for Vega, Rho, Theta)

The implementation covers:
- Floating lookback options (call and put)
- Fixed lookback options (call and put)
- All major Greeks: Delta, Gamma, Vega, Theta, Rho

Parameters:
S0 = initial stock price
K = strike price (for fixed lookback only)
r = risk-free rate
q = dividend yield
sigma = volatility
T = time to maturity
"""

import numpy as np
from math import exp, sqrt, log, erf
from typing import Dict, Tuple, Optional


def norm_cdf(x):
    """Standard normal cumulative distribution function"""
    return 0.5 * (1 + erf(x / sqrt(2)))


def norm_pdf(x):
    """Standard normal probability density function"""
    return exp(-0.5 * x**2) / sqrt(2 * np.pi)


class LookbackOptionGreeks:
    """
    Comprehensive Greeks calculation for lookback options using multiple methods
    """
    
    def __init__(self, S0, r, q, sigma, T, 
                 kind="floating", option_type="call", K=None,
                 n_paths=100000, n_steps=252, seed=42):
        """
        Initialize lookback option Greeks calculator
        
        Parameters:
        S0: Initial stock price
        r: Risk-free rate
        q: Dividend yield
        sigma: Volatility
        T: Time to maturity
        kind: 'floating' or 'fixed'
        option_type: 'call' or 'put'
        K: Strike price (required for fixed lookback)
        n_paths: Number of Monte Carlo paths
        n_steps: Number of time steps
        seed: Random seed for reproducibility
        """
        self.S0 = S0
        self.r = r
        self.q = q
        self.sigma = sigma
        self.T = T
        self.kind = kind
        self.option_type = option_type
        self.K = K
        self.n_paths = n_paths
        self.n_steps = n_steps
        self.dt = T / n_steps
        
        if kind == "fixed" and K is None:
            raise ValueError("Strike price K is required for fixed lookback options")
        
        np.random.seed(seed)
    
    def generate_paths(self, S_adj=None):
        """
        Generate stock price paths using geometric Brownian motion
        
        Parameters:
        S_adj: Adjusted initial price (for Greeks calculation)
        
        Returns:
        paths: Stock price paths
        S_max: Maximum prices along each path
        S_min: Minimum prices along each path
        S_T: Terminal prices
        Z: Random variates (for reuse in Greeks calculations)
        """
        if S_adj is None:
            S_adj = self.S0
            
        # Generate random variates
        Z = np.random.standard_normal((self.n_paths, self.n_steps))
        
        # Calculate drift and diffusion terms
        drift = (self.r - self.q - 0.5 * self.sigma**2) * self.dt
        diffusion = self.sigma * sqrt(self.dt)
        
        # Initialize paths
        paths = np.zeros((self.n_paths, self.n_steps + 1))
        paths[:, 0] = S_adj
        
        # Generate paths
        for t in range(1, self.n_steps + 1):
            paths[:, t] = paths[:, t-1] * np.exp(drift + diffusion * Z[:, t-1])
        
        # Calculate extrema including initial price
        S_max = np.maximum.reduce(paths, axis=1)
        S_min = np.minimum.reduce(paths, axis=1)
        S_T = paths[:, -1]
        
        return paths, S_max, S_min, S_T, Z
    
    def calculate_payoffs(self, S_max, S_min, S_T, K=None):
        """
        Calculate option payoffs based on type and kind
        """
        if K is None:
            K = self.K
            
        if self.kind == "floating":
            if self.option_type == "call":
                return S_T - S_min
            else:  # put
                return S_max - S_T
        else:  # fixed
            if self.option_type == "call":
                return np.maximum(S_max - K, 0.0)
            else:  # put
                return np.maximum(K - S_min, 0.0)
    
    def pathwise_greeks(self) -> Dict[str, float]:
        """
        Calculate Greeks using pathwise derivative method
        """
        # Generate base paths
        paths, S_max, S_min, S_T, Z = self.generate_paths()
        payoffs = self.calculate_payoffs(S_max, S_min, S_T)
        
        # Base option price
        base_price = exp(-self.r * self.T) * np.mean(payoffs)
        
        results = {'price': base_price}
        
        # DELTA: Pathwise derivative with respect to S0
        if self.kind == "floating":
            if self.option_type == "call":
                # For floating call: payoff = S_T - S_min
                # d(payoff)/dS0 = d(S_T)/dS0 - d(S_min)/dS0
                dST_dS0 = S_T / self.S0  # Chain rule
                
                # For minimum calculation, need to track which path element is minimum
                min_indices = np.argmin(paths, axis=1)
                dSmin_dS0 = np.zeros(self.n_paths)
                
                for i in range(self.n_paths):
                    if min_indices[i] == 0:  # Minimum is at initial point
                        dSmin_dS0[i] = 1.0
                    else:  # Minimum is at some other point
                        dSmin_dS0[i] = S_min[i] / self.S0
                
                delta_pathwise = dST_dS0 - dSmin_dS0
                
            else:  # put
                # For floating put: payoff = S_max - S_T
                # d(payoff)/dS0 = d(S_max)/dS0 - d(S_T)/dS0
                dST_dS0 = S_T / self.S0
                
                max_indices = np.argmax(paths, axis=1)
                dSmax_dS0 = np.zeros(self.n_paths)
                
                for i in range(self.n_paths):
                    if max_indices[i] == 0:  # Maximum is at initial point
                        dSmax_dS0[i] = 1.0
                    else:  # Maximum is at some other point
                        dSmax_dS0[i] = S_max[i] / self.S0
                
                delta_pathwise = dSmax_dS0 - dST_dS0
        
        else:  # fixed
            if self.option_type == "call":
                # For fixed call: payoff = max(S_max - K, 0)
                in_money = S_max > self.K
                max_indices = np.argmax(paths, axis=1)
                dSmax_dS0 = np.zeros(self.n_paths)
                
                for i in range(self.n_paths):
                    if in_money[i]:
                        if max_indices[i] == 0:
                            dSmax_dS0[i] = 1.0
                        else:
                            dSmax_dS0[i] = S_max[i] / self.S0
                
                delta_pathwise = dSmax_dS0
                
            else:  # put
                # For fixed put: payoff = max(K - S_min, 0)
                in_money = S_min < self.K
                min_indices = np.argmin(paths, axis=1)
                dSmin_dS0 = np.zeros(self.n_paths)
                
                for i in range(self.n_paths):
                    if in_money[i]:
                        if min_indices[i] == 0:
                            dSmin_dS0[i] = 1.0
                        else:
                            dSmin_dS0[i] = S_min[i] / self.S0
                
                delta_pathwise = -dSmin_dS0
        
        results['delta_pathwise'] = exp(-self.r * self.T) * np.mean(delta_pathwise)
        
        # GAMMA: Second derivative (finite difference approximation)
        eps = 0.01 * self.S0
        
        # Paths with S0 + eps
        paths_up, S_max_up, S_min_up, S_T_up, _ = self.generate_paths(self.S0 + eps)
        payoffs_up = self.calculate_payoffs(S_max_up, S_min_up, S_T_up)
        price_up = exp(-self.r * self.T) * np.mean(payoffs_up)
        
        # Paths with S0 - eps
        paths_down, S_max_down, S_min_down, S_T_down, _ = self.generate_paths(self.S0 - eps)
        payoffs_down = self.calculate_payoffs(S_max_down, S_min_down, S_T_down)
        price_down = exp(-self.r * self.T) * np.mean(payoffs_down)
        
        gamma_pathwise = (price_up - 2 * base_price + price_down) / (eps**2)
        results['gamma_pathwise'] = gamma_pathwise
        
        # VEGA: Pathwise derivative with respect to sigma
        # Using finite difference
        eps_vol = 0.01
        
        # Store original sigma
        orig_sigma = self.sigma
        
        # Calculate with sigma + eps
        self.sigma = orig_sigma + eps_vol
        paths_vol_up, S_max_vol_up, S_min_vol_up, S_T_vol_up, _ = self.generate_paths()
        payoffs_vol_up = self.calculate_payoffs(S_max_vol_up, S_min_vol_up, S_T_vol_up)
        price_vol_up = exp(-self.r * self.T) * np.mean(payoffs_vol_up)
        
        # Calculate with sigma - eps
        self.sigma = orig_sigma - eps_vol
        paths_vol_down, S_max_vol_down, S_min_vol_down, S_T_vol_down, _ = self.generate_paths()
        payoffs_vol_down = self.calculate_payoffs(S_max_vol_down, S_min_vol_down, S_T_vol_down)
        price_vol_down = exp(-self.r * self.T) * np.mean(payoffs_vol_down)
        
        # Restore original sigma
        self.sigma = orig_sigma
        
        vega_pathwise = (price_vol_up - price_vol_down) / (2 * eps_vol)
        results['vega_pathwise'] = vega_pathwise
        
        # THETA: Pathwise derivative with respect to time
        eps_time = 0.001  # 1 day approximately
        
        # Store original T
        orig_T = self.T
        
        # Calculate with T - eps (less time to maturity)
        self.T = orig_T - eps_time
        self.dt = self.T / self.n_steps
        paths_theta, S_max_theta, S_min_theta, S_T_theta, _ = self.generate_paths()
        payoffs_theta = self.calculate_payoffs(S_max_theta, S_min_theta, S_T_theta)
        price_theta = exp(-self.r * self.T) * np.mean(payoffs_theta)
        
        # Restore original T
        self.T = orig_T
        self.dt = self.T / self.n_steps
        
        theta_pathwise = (price_theta - base_price) / eps_time
        results['theta_pathwise'] = theta_pathwise
        
        return results
    
    def likelihood_ratio_greeks(self) -> Dict[str, float]:
        """
        Calculate Greeks using likelihood ratio method
        """
        # Generate paths with stored random variates
        paths, S_max, S_min, S_T, Z = self.generate_paths()
        payoffs = self.calculate_payoffs(S_max, S_min, S_T)
        
        # Base option price
        base_price = exp(-self.r * self.T) * np.mean(payoffs)
        
        results = {'price': base_price}
        
        # Calculate likelihood ratios
        discount = exp(-self.r * self.T)
        
        # DELTA: Likelihood ratio method
        # The score function for S0 is sum(dW_i)/S0*sigma*sqrt(dt)
        W_sum = np.sum(Z, axis=1)  # Sum of standardized increments
        delta_lr_weight = W_sum / (self.S0 * self.sigma * sqrt(self.T))
        delta_lr = discount * np.mean(payoffs * delta_lr_weight)
        results['delta_lr'] = delta_lr
        
        # VEGA: Likelihood ratio method
        # Score function for volatility
        W_squared_sum = np.sum(Z**2, axis=1)
        vega_lr_weight = ((W_squared_sum - self.n_steps) / self.sigma - 
                         W_sum * sqrt(self.T) / self.sigma)
        vega_lr = discount * np.mean(payoffs * vega_lr_weight)
        results['vega_lr'] = vega_lr
        
        # RHO: Likelihood ratio method
        # Score function for interest rate
        rho_lr_weight = self.T * np.ones(self.n_paths)
        rho_lr_base = discount * np.mean(payoffs * rho_lr_weight)
        rho_lr_direct = discount * self.T * np.mean(payoffs)  # From discounting term
        rho_lr = rho_lr_base - rho_lr_direct
        results['rho_lr'] = rho_lr
        
        # THETA: Likelihood ratio method  
        # Score function for time - more complex for path-dependent options
        theta_lr_weight = np.zeros(self.n_paths)  # Simplified - mainly from discounting
        theta_lr_base = discount * np.mean(payoffs * theta_lr_weight)
        theta_lr_direct = -self.r * discount * np.mean(payoffs)  # Direct discounting effect
        theta_lr = theta_lr_base + theta_lr_direct
        results['theta_lr'] = theta_lr
        
        return results
    
    def calculate_all_greeks(self) -> Dict[str, float]:
        """
        Calculate all Greeks using both methods
        """
        print(f"\nCalculating Greeks for {self.kind} lookback {self.option_type}")
        print(f"S0={self.S0}, K={self.K}, r={self.r}, q={self.q}, σ={self.sigma}, T={self.T}")
        print(f"Paths: {self.n_paths}, Steps: {self.n_steps}")
        
        # Calculate using both methods
        pathwise_results = self.pathwise_greeks()
        lr_results = self.likelihood_ratio_greeks()
        
        # Combine results
        all_results = {
            'option_price': pathwise_results['price'],
            'delta_pathwise': pathwise_results['delta_pathwise'],
            'gamma_pathwise': pathwise_results['gamma_pathwise'],
            'vega_pathwise': pathwise_results['vega_pathwise'],
            'theta_pathwise': pathwise_results['theta_pathwise'],
            'delta_lr': lr_results['delta_lr'],
            'vega_lr': lr_results['vega_lr'],
            'rho_lr': lr_results['rho_lr'],
            'theta_lr': lr_results['theta_lr']
        }
        
        return all_results
    
    def print_results(self, results: Dict[str, float]):
        """
        Pretty print the Greeks results
        """
        print("\n" + "="*60)
        print(f"LOOKBACK OPTION GREEKS - {self.kind.upper()} {self.option_type.upper()}")
        print("="*60)
        
        print(f"\nOption Price: ${results['option_price']:.4f}")
        
        print("\nPATHWISE METHOD:")
        print(f"  Delta:  {results['delta_pathwise']:.4f}")
        print(f"  Gamma:  {results['gamma_pathwise']:.4f}")
        print(f"  Vega:   {results['vega_pathwise']:.4f}")
        print(f"  Theta:  {results['theta_pathwise']:.4f}")
        
        print("\nLIKELIHOOD RATIO METHOD:")
        print(f"  Delta:  {results['delta_lr']:.4f}")
        print(f"  Vega:   {results['vega_lr']:.4f}")
        print(f"  Rho:    {results['rho_lr']:.4f}")
        print(f"  Theta:  {results['theta_lr']:.4f}")
        
        print("\nCOMPARISON (Pathwise vs Likelihood Ratio):")
        print(f"  Delta:  {results['delta_pathwise']:.4f} vs {results['delta_lr']:.4f} (diff: {abs(results['delta_pathwise'] - results['delta_lr']):.4f})")
        print(f"  Vega:   {results['vega_pathwise']:.4f} vs {results['vega_lr']:.4f} (diff: {abs(results['vega_pathwise'] - results['vega_lr']):.4f})")
        print(f"  Theta:  {results['theta_pathwise']:.4f} vs {results['theta_lr']:.4f} (diff: {abs(results['theta_pathwise'] - results['theta_lr']):.4f})")


def main():
    """
    Example usage and testing
    """
    # Test parameters
    S0 = 100.0      # Initial stock price
    K = 100.0       # Strike price (for fixed lookback)
    r = 0.05        # Risk-free rate
    q = 0.02        # Dividend yield
    sigma = 0.2     # Volatility
    T = 1.0         # Time to maturity
    
    print("LOOKBACK OPTION GREEKS CALCULATION")
    print("="*50)
    
    # Test different lookback option types
    test_cases = [
        {"kind": "floating", "option_type": "call", "K": None},
        {"kind": "floating", "option_type": "put", "K": None},
        {"kind": "fixed", "option_type": "call", "K": K},
        {"kind": "fixed", "option_type": "put", "K": K}
    ]
    
    for case in test_cases:
        calculator = LookbackOptionGreeks(
            S0=S0, r=r, q=q, sigma=sigma, T=T,
            kind=case["kind"], 
            option_type=case["option_type"], 
            K=case["K"],
            n_paths=50000,  # Reduced for faster testing
            n_steps=100,
            seed=42
        )
        
        results = calculator.calculate_all_greeks()
        calculator.print_results(results)
        print("\n" + "-"*60)


if __name__ == "__main__":
    main()