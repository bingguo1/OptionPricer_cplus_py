# -*- coding: utf-8 -*-

"""
Barrier Option Greeks Calculation

This module implements Greeks calculation for barrier options using:
1. Pathwise derivative method (for Delta, Gamma, Vega, Theta)
2. Likelihood ratio method (for Vega, Rho)

The implementation covers all major barrier option types:
- Up-and-Out/In, Down-and-Out/In
- Call and Put options
- With and without rebates

Parameters:
S0 = initial stock price
K = strike price
H = barrier level
r = risk-free rate
q = dividend yield
sigma = volatility
T = time to maturity
rebate = rebate amount (paid when barrier is hit)
"""

import numpy as np
from math import exp, sqrt, log, erf
import random
from typing import Dict, Tuple, Optional


def norm_cdf(x):
    """Standard normal cumulative distribution function"""
    return 0.5 * (1 + erf(x / sqrt(2)))


def norm_pdf(x):
    """Standard normal probability density function"""
    return exp(-0.5 * x**2) / sqrt(2 * np.pi)


class BarrierOptionGreeks:
    """
    Comprehensive Greeks calculation for barrier options using multiple methods
    """
    
    def __init__(self, S0, K, H, r, q, sigma, T, 
                 option_type="call", barrier_type="down-and-out", 
                 rebate=0.0, n_paths=100000, n_steps=252, seed=42):
        """
        Initialize barrier option parameters
        
        Args:
            option_type: "call" or "put"
            barrier_type: "up-and-out", "down-and-out", "up-and-in", "down-and-in"
        """
        self.S0 = S0
        self.K = K
        self.H = H
        self.r = r
        self.q = q
        self.sigma = sigma
        self.T = T
        self.option_type = option_type.lower()
        self.barrier_type = barrier_type.lower()
        self.rebate = rebate
        self.n_paths = n_paths
        self.n_steps = n_steps
        self.seed = seed
        
        # Derived parameters
        self.dt = T / n_steps
        self.is_call = self.option_type == "call"
        self.is_up = "up" in self.barrier_type
        self.is_in = "in" in self.barrier_type
        self.is_out = "out" in self.barrier_type
        
        # For reproducible results
        random.seed(self.seed)
        np.random.seed(self.seed)
    
    def simulate_paths(self, S_adj=None, vol_adj=None, rate_adj=None, div_adj=None):
        """
        Generate stock price paths with optional parameter adjustments for finite difference
        
        Returns:
            paths: (n_paths, n_steps+1) array of stock prices
            barrier_hit: (n_paths,) boolean array indicating if barrier was hit
            hit_times: (n_paths,) array of first hit times (or T if never hit)
        """
        # Use adjusted parameters if provided (for finite difference Greeks)
        S_start = S_adj if S_adj is not None else self.S0
        vol = vol_adj if vol_adj is not None else self.sigma
        r_rate = rate_adj if rate_adj is not None else self.r
        div_rate = div_adj if div_adj is not None else self.q
        
        # Initialize arrays
        paths = np.zeros((self.n_paths, self.n_steps + 1))
        paths[:, 0] = S_start
        barrier_hit = np.zeros(self.n_paths, dtype=bool)
        hit_times = np.full(self.n_paths, self.T)
        
        # GBM parameters
        drift = (r_rate - div_rate - 0.5 * vol**2) * self.dt
        diffusion = vol * sqrt(self.dt)
        
        for i in range(self.n_steps):
            # Generate random numbers
            Z = np.random.randn(self.n_paths)
            
            # Update stock prices
            paths[:, i+1] = paths[:, i] * np.exp(drift + diffusion * Z)
            
            # Check barrier condition
            current_time = (i + 1) * self.dt
            
            if self.is_up:
                # Up barrier: check if price goes above barrier
                hit_mask = (paths[:, i+1] >= self.H) & (~barrier_hit)
            else:
                # Down barrier: check if price goes below barrier
                hit_mask = (paths[:, i+1] <= self.H) & (~barrier_hit)
            
            # Update barrier hit status and times
            barrier_hit[hit_mask] = True
            hit_times[hit_mask] = current_time
        
        return paths, barrier_hit, hit_times
    
    def calculate_payoff(self, paths, barrier_hit, hit_times):
        """Calculate option payoffs considering barrier conditions"""
        final_prices = paths[:, -1]
        payoffs = np.zeros(self.n_paths)
        
        if self.is_call:
            intrinsic = np.maximum(final_prices - self.K, 0)
        else:
            intrinsic = np.maximum(self.K - final_prices, 0)
        
        if self.is_out:
            # Knock-out options: payoff only if barrier not hit
            payoffs = np.where(barrier_hit, self.rebate * np.exp(-self.r * hit_times), intrinsic)
        else:
            # Knock-in options: payoff only if barrier was hit
            payoffs = np.where(barrier_hit, intrinsic, 
                             self.rebate * np.exp(-self.r * self.T))
        
        # Discount payoffs
        return payoffs * np.exp(-self.r * self.T)
    
    # ============================================================================
    # PATHWISE DERIVATIVE METHODS
    # ============================================================================
    
    def pathwise_delta(self):
        """
        Calculate Delta using pathwise derivative method
        Delta = ∂V/∂S using automatic differentiation concepts
        """
        # Generate base paths
        paths, barrier_hit, hit_times = self.simulate_paths()
        
        # Calculate sensitivities along each path
        deltas = np.zeros(self.n_paths)
        
        for i in range(self.n_paths):
            if not barrier_hit[i] or self.is_in:
                # Path contributes to option value
                final_price = paths[i, -1]
                
                if self.is_call:
                    # Call option delta component
                    if final_price > self.K:
                        deltas[i] = (final_price / self.S0) * np.exp(-self.r * self.T)
                else:
                    # Put option delta component  
                    if final_price < self.K:
                        deltas[i] = -(final_price / self.S0) * np.exp(-self.r * self.T)
        
        # Average across paths
        return np.mean(deltas)
    
    def pathwise_gamma(self):
        """
        Calculate Gamma using pathwise derivative method
        Gamma = ∂²V/∂S² 
        """
        # For pathwise Gamma, we use the relationship with the underlying path derivatives
        epsilon = 0.01 * self.S0
        
        # Calculate Delta at S+ε and S-ε
        original_S0 = self.S0
        
        self.S0 = original_S0 + epsilon
        delta_up = self.pathwise_delta()
        
        self.S0 = original_S0 - epsilon  
        delta_down = self.pathwise_delta()
        
        self.S0 = original_S0  # Restore original value
        
        gamma = (delta_up - delta_down) / (2 * epsilon)
        return gamma
    
    def pathwise_vega(self):
        """
        Calculate Vega using pathwise derivative method
        Vega = ∂V/∂σ
        """
        paths, barrier_hit, hit_times = self.simulate_paths()
        vegas = np.zeros(self.n_paths)
        
        # For each path, calculate the sensitivity to volatility changes
        for i in range(self.n_paths):
            if not barrier_hit[i] or self.is_in:
                # Path contributes to option value
                path = paths[i, :]
                
                # Calculate log-return sensitivity to volatility
                log_returns = np.diff(np.log(path))
                Z_equiv = log_returns / (self.sigma * sqrt(self.dt)) - (self.r - self.q - 0.5 * self.sigma**2) * sqrt(self.dt) / self.sigma
                
                # Vega contribution from this path
                vega_factor = np.sum(Z_equiv) * sqrt(self.dt) - 0.5 * self.sigma * self.T
                final_price = path[-1]
                
                if self.is_call and final_price > self.K:
                    vegas[i] = (final_price - self.K) * vega_factor * np.exp(-self.r * self.T)
                elif not self.is_call and final_price < self.K:
                    vegas[i] = (self.K - final_price) * vega_factor * np.exp(-self.r * self.T)
        
        return np.mean(vegas)
    
    def pathwise_theta(self):
        """
        Calculate Theta using pathwise derivative method
        Theta = -∂V/∂T (negative because theta typically represents time decay)
        """
        epsilon_T = 0.01  # Small time increment
        
        original_T = self.T
        
        # Calculate option value at T and T + εT
        self.T = original_T
        price_T = self.monte_carlo_price()
        
        self.T = original_T + epsilon_T
        self.dt = self.T / self.n_steps  # Update dt
        price_T_plus = self.monte_carlo_price()
        
        # Restore original values
        self.T = original_T
        self.dt = self.T / self.n_steps
        
        theta = -(price_T_plus - price_T) / epsilon_T
        return theta
    
    # ============================================================================
    # LIKELIHOOD RATIO METHODS  
    # ============================================================================
    
    """
    Likelihood Ratio (LR) Method for Greeks:
    
    The LR method can be applied to all Greeks, but has different advantages:
    - Delta & Gamma: LR method works but can be noisy for barrier options due to 
      discontinuous payoffs. Pathwise method is often more stable.
    - Vega & Rho: LR method is particularly effective since these parameters appear 
      in the drift/diffusion of the underlying process.
    - Theta: Can be computed via LR but requires careful treatment of time-dependent terms.
    
    The LR method uses score functions ∂log(f)/∂θ where f is the probability density
    and θ is the parameter of interest. For GBM: dS = S[(r-q)dt + σdW]
    """
    
    def likelihood_ratio_delta(self):
        """
        Calculate Delta using likelihood ratio method
        Uses the score function with respect to initial stock price S₀
        """
        paths, barrier_hit, hit_times = self.simulate_paths()
        payoffs = self.calculate_payoff(paths, barrier_hit, hit_times)
        
        # Calculate likelihood ratio weights for initial stock price
        weights = np.zeros(self.n_paths)
        
        for i in range(self.n_paths):
            path = paths[i, :]
            log_returns = np.diff(np.log(path))
            
            # Score function for S₀: ∂log(f)/∂S₀
            # For GBM: dS = S[(r-q)dt + σdW], so log(S_t/S_0) ~ N((r-q-0.5σ²)t, σ²t)
            # Score w.r.t. S₀: ∂/∂S₀ log(f(S_T|S₀)) = (1/S₀) * (log(S_T/S₀) - (r-q-0.5σ²)T) / (σ²T)
            
            log_ratio = log(path[-1] / self.S0)
            expected_log = (self.r - self.q - 0.5 * self.sigma**2) * self.T
            
            score_S0 = (log_ratio - expected_log) / (self.sigma**2 * self.T * self.S0)
            weights[i] = score_S0
        
        # Delta = E[Payoff × Weight] × S₀ (multiply by S₀ to get absolute delta)
        delta = np.mean(payoffs * weights) * self.S0
        return delta
    
    def likelihood_ratio_gamma(self):
        """
        Calculate Gamma using likelihood ratio method
        Uses second-order score function or combination of first-order scores
        """
        paths, barrier_hit, hit_times = self.simulate_paths()
        payoffs = self.calculate_payoff(paths, barrier_hit, hit_times)
        
        # Calculate likelihood ratio weights for Gamma
        weights = np.zeros(self.n_paths)
        
        for i in range(self.n_paths):
            path = paths[i, :]
            
            # For Gamma, we use the second derivative of log-likelihood
            # Or equivalently: Γ = ∂²V/∂S² = ∂/∂S[E[V × ∂log(f)/∂S]]
            log_ratio = log(path[-1] / self.S0)
            expected_log = (self.r - self.q - 0.5 * self.sigma**2) * self.T
            variance = self.sigma**2 * self.T
            
            # Second-order score function
            # ∂²log(f)/∂S² = -1/S² × [(log(S_T/S₀) - (r-q-0.5σ²)T)/(σ²T) + 1/(σ²T)]
            first_term = (log_ratio - expected_log) / variance
            second_term = 1.0 / variance
            
            score_gamma = -(first_term + second_term) / (self.S0**2)
            
            # Alternative formulation using the identity: 
            # Γ = (1/S₀²)[Score₁² - Score₂] where Score₁ is first-order, Score₂ is second-order
            score_delta = (log_ratio - expected_log) / (variance * self.S0)
            gamma_weight = score_delta**2 - score_gamma
            
            weights[i] = gamma_weight
        
        # Gamma = E[Payoff × Weight] × S₀² (multiply by S₀² to get absolute gamma)
        gamma = np.mean(payoffs * weights)
        return gamma
    
    def likelihood_ratio_vega(self):
        """
        Calculate Vega using likelihood ratio method
        Uses the score function of the log-normal distribution
        """
        paths, barrier_hit, hit_times = self.simulate_paths()
        payoffs = self.calculate_payoff(paths, barrier_hit, hit_times)
        
        # Calculate likelihood ratio weights for volatility
        weights = np.zeros(self.n_paths)
        
        for i in range(self.n_paths):
            path = paths[i, :]
            log_returns = np.diff(np.log(path))
            
            # Score function for volatility in GBM
            score_sigma = 0
            for j in range(len(log_returns)):
                z_j = (log_returns[j] - (self.r - self.q - 0.5 * self.sigma**2) * self.dt) / (self.sigma * sqrt(self.dt))
                score_sigma += z_j**2 - 1
            
            score_sigma = score_sigma / self.sigma - 0.5 * self.sigma * self.T
            weights[i] = score_sigma
        
        # Vega = E[Payoff × Weight]
        vega = np.mean(payoffs * weights)
        return vega
    
    def likelihood_ratio_rho(self):
        """
        Calculate Rho using likelihood ratio method  
        Rho = ∂V/∂r
        """
        paths, barrier_hit, hit_times = self.simulate_paths()
        payoffs = self.calculate_payoff(paths, barrier_hit, hit_times)
        
        # Calculate likelihood ratio weights for interest rate
        weights = np.zeros(self.n_paths)
        
        for i in range(self.n_paths):
            path = paths[i, :]
            log_returns = np.diff(np.log(path))
            
            # Score function for drift (interest rate) in GBM
            score_r = np.sum(log_returns) / (self.sigma**2) - (self.r - self.q - 0.5 * self.sigma**2) * self.T / (self.sigma**2)
            weights[i] = score_r
        
        # Rho from likelihood ratio
        rho_lr = np.mean(payoffs * weights)
        
        # Add discounting effect
        rho_discount = -self.T * np.mean(payoffs)
        
        rho = rho_lr + rho_discount
        return rho
    
    def likelihood_ratio_dividend_sensitivity(self):
        """
        Calculate sensitivity to dividend yield using likelihood ratio method
        """
        paths, barrier_hit, hit_times = self.simulate_paths()
        payoffs = self.calculate_payoff(paths, barrier_hit, hit_times)
        
        # Calculate likelihood ratio weights for dividend yield
        weights = np.zeros(self.n_paths)
        
        for i in range(self.n_paths):
            path = paths[i, :]
            log_returns = np.diff(np.log(path))
            
            # Score function for dividend yield in GBM
            score_q = -np.sum(log_returns) / (self.sigma**2) + (self.r - self.q - 0.5 * self.sigma**2) * self.T / (self.sigma**2)
            weights[i] = score_q
        
        # Dividend sensitivity
        div_sensitivity = np.mean(payoffs * weights)
        return div_sensitivity
    
    # ============================================================================
    # FINITE DIFFERENCE METHODS (FOR COMPARISON)
    # ============================================================================
    
    def finite_difference_delta(self, epsilon=None):
        """Calculate Delta using central finite difference"""
        if epsilon is None:
            epsilon = 0.01 * self.S0
            
        original_S0 = self.S0
        
        self.S0 = original_S0 + epsilon
        price_up = self.monte_carlo_price()
        
        self.S0 = original_S0 - epsilon
        price_down = self.monte_carlo_price()
        
        self.S0 = original_S0
        
        delta = (price_up - price_down) / (2 * epsilon)
        return delta
    
    def finite_difference_gamma(self, epsilon=None):
        """Calculate Gamma using central finite difference"""
        if epsilon is None:
            epsilon = 0.01 * self.S0
            
        original_S0 = self.S0
        
        self.S0 = original_S0 + epsilon
        price_up = self.monte_carlo_price()
        
        self.S0 = original_S0
        price_center = self.monte_carlo_price()
        
        self.S0 = original_S0 - epsilon
        price_down = self.monte_carlo_price()
        
        self.S0 = original_S0
        
        gamma = (price_up - 2 * price_center + price_down) / (epsilon**2)
        return gamma
    
    def finite_difference_vega(self, epsilon=0.01):
        """Calculate Vega using central finite difference"""
        original_sigma = self.sigma
        
        self.sigma = original_sigma + epsilon
        price_up = self.monte_carlo_price()
        
        self.sigma = original_sigma - epsilon
        price_down = self.monte_carlo_price()
        
        self.sigma = original_sigma
        
        vega = (price_up - price_down) / (2 * epsilon)
        return vega
    
    def compare_methods(self, greek='delta', n_trials=5):
        """
        Compare different methods for calculating a specific Greek
        Useful for understanding method accuracy and variance
        
        Args:
            greek: 'delta', 'gamma', or 'vega'
            n_trials: number of independent trials to assess variance
        """
        print(f"\n=== Method Comparison for {greek.upper()} ===")
        
        pathwise_values = []
        likelihood_values = []
        finite_diff_values = []
        
        original_seed = self.seed
        
        for trial in range(n_trials):
            # Use different seed for each trial
            self.seed = original_seed + trial * 1000
            random.seed(self.seed)
            np.random.seed(self.seed)
            
            if greek == 'delta':
                pathwise_values.append(self.pathwise_delta())
                likelihood_values.append(self.likelihood_ratio_delta()) 
                finite_diff_values.append(self.finite_difference_delta())
            elif greek == 'gamma':
                pathwise_values.append(self.pathwise_gamma())
                likelihood_values.append(self.likelihood_ratio_gamma())
                finite_diff_values.append(self.finite_difference_gamma())
            elif greek == 'vega':
                pathwise_values.append(self.pathwise_vega())
                likelihood_values.append(self.likelihood_ratio_vega())
                finite_diff_values.append(self.finite_difference_vega())
        
        # Restore original seed
        self.seed = original_seed
        random.seed(self.seed)
        np.random.seed(self.seed)
        
        # Calculate statistics
        pw_mean, pw_std = np.mean(pathwise_values), np.std(pathwise_values)
        lr_mean, lr_std = np.mean(likelihood_values), np.std(likelihood_values)  
        fd_mean, fd_std = np.mean(finite_diff_values), np.std(finite_diff_values)
        
        print(f"Pathwise:        Mean = {pw_mean:.4f}, Std = {pw_std:.4f}")
        print(f"Likelihood Ratio: Mean = {lr_mean:.4f}, Std = {lr_std:.4f}")
        print(f"Finite Difference: Mean = {fd_mean:.4f}, Std = {fd_std:.4f}")
        
        print(f"\nVariance Comparison:")
        print(f"Pathwise variance ratio: 1.00")
        print(f"LR variance ratio: {(lr_std/pw_std)**2:.2f}")
        print(f"FD variance ratio: {(fd_std/pw_std)**2:.2f}")
        
        return {
            'pathwise': {'mean': pw_mean, 'std': pw_std},
            'likelihood_ratio': {'mean': lr_mean, 'std': lr_std},
            'finite_difference': {'mean': fd_mean, 'std': fd_std}
        }

    # ============================================================================
    # HELPER METHODS
    # ============================================================================
    
    def monte_carlo_price(self):
        """Calculate option price using Monte Carlo simulation"""
        paths, barrier_hit, hit_times = self.simulate_paths()
        payoffs = self.calculate_payoff(paths, barrier_hit, hit_times)
        return np.mean(payoffs)
    
    def calculate_all_greeks(self, method="both"):
        """
        Calculate all Greeks using specified method(s)
        
        Args:
            method: "pathwise", "likelihood_ratio", "finite_diff", or "both"
            
        Returns:
            Dictionary containing all calculated Greeks
        """
        results = {}
        
        # Always calculate price
        results['price'] = self.monte_carlo_price()
        
        if method in ["pathwise", "both"]:
            print("Calculating pathwise Greeks...")
            results['delta_pathwise'] = self.pathwise_delta()
            results['gamma_pathwise'] = self.pathwise_gamma()
            results['vega_pathwise'] = self.pathwise_vega()
            results['theta_pathwise'] = self.pathwise_theta()
        
        if method in ["likelihood_ratio", "both"]:
            print("Calculating likelihood ratio Greeks...")
            results['delta_likelihood'] = self.likelihood_ratio_delta()
            results['gamma_likelihood'] = self.likelihood_ratio_gamma()
            results['vega_likelihood'] = self.likelihood_ratio_vega()
            results['rho_likelihood'] = self.likelihood_ratio_rho()
            results['div_sensitivity'] = self.likelihood_ratio_dividend_sensitivity()
        
        if method in ["finite_diff", "both"]:
            print("Calculating finite difference Greeks...")
            results['delta_fd'] = self.finite_difference_delta()
            results['gamma_fd'] = self.finite_difference_gamma()
            results['vega_fd'] = self.finite_difference_vega()
        
        return results


# ============================================================================
# STANDALONE FUNCTIONS
# ============================================================================

def barrier_greeks_pathwise(S0, K, H, r, q, sigma, T, 
                           option_type="call", barrier_type="down-and-out", 
                           rebate=0.0, n_paths=100000):
    """Standalone function for pathwise Greeks calculation"""
    calculator = BarrierOptionGreeks(S0, K, H, r, q, sigma, T, 
                                   option_type, barrier_type, rebate, n_paths)
    
    return {
        'price': calculator.monte_carlo_price(),
        'delta': calculator.pathwise_delta(),
        'gamma': calculator.pathwise_gamma(),  
        'vega': calculator.pathwise_vega(),
        'theta': calculator.pathwise_theta()
    }


def barrier_greeks_likelihood_ratio(S0, K, H, r, q, sigma, T,
                                  option_type="call", barrier_type="down-and-out",
                                  rebate=0.0, n_paths=100000):
    """Standalone function for likelihood ratio Greeks calculation"""
    calculator = BarrierOptionGreeks(S0, K, H, r, q, sigma, T,
                                   option_type, barrier_type, rebate, n_paths)
    
    return {
        'price': calculator.monte_carlo_price(),
        'delta': calculator.likelihood_ratio_delta(),
        'gamma': calculator.likelihood_ratio_gamma(),
        'vega': calculator.likelihood_ratio_vega(),
        'rho': calculator.likelihood_ratio_rho(),
        'dividend_sensitivity': calculator.likelihood_ratio_dividend_sensitivity()
    }


# ============================================================================
# EXAMPLE USAGE AND TESTING
# ============================================================================

def example_usage():
    """Comprehensive example demonstrating all Greeks calculation methods"""
    print("=== Barrier Option Greeks Calculation Example ===\n")
    
    # Parameters
    S0 = 100     # Current stock price
    K = 100      # Strike price
    H = 80       # Barrier level
    r = 0.05     # Risk-free rate
    q = 0.02     # Dividend yield  
    sigma = 0.2  # Volatility
    T = 1.0      # Time to maturity
    rebate = 5   # Rebate amount
    
    print(f"Parameters:")
    print(f"S0=${S0}, K=${K}, H=${H}, r={r:.1%}, q={q:.1%}")
    print(f"σ={sigma:.1%}, T={T} years, Rebate=${rebate}")
    
    # Test different barrier option types
    option_types = [("call", "down-and-out"), ("put", "up-and-in")]
    
    for option_type, barrier_type in option_types:
        print(f"\n--- {option_type.upper()} {barrier_type.upper()} ---")
        
        calculator = BarrierOptionGreeks(
            S0, K, H, r, q, sigma, T, 
            option_type=option_type, 
            barrier_type=barrier_type,
            rebate=rebate,
            n_paths=50000  # Smaller sample for demo
        )
        
        # Calculate Greeks using all methods
        results = calculator.calculate_all_greeks(method="both")
        
        print(f"Option Price: ${results['price']:.4f}")
        print("\nPathwise Method:")
        print(f"  Delta:  {results.get('delta_pathwise', 'N/A'):.4f}")
        print(f"  Gamma:  {results.get('gamma_pathwise', 'N/A'):.6f}")
        print(f"  Vega:   {results.get('vega_pathwise', 'N/A'):.4f}")
        print(f"  Theta:  {results.get('theta_pathwise', 'N/A'):.4f}")
        
        print("\nLikelihood Ratio Method:")
        print(f"  Delta:  {results.get('delta_likelihood', 'N/A'):.4f}")
        print(f"  Gamma:  {results.get('gamma_likelihood', 'N/A'):.6f}")
        print(f"  Vega:   {results.get('vega_likelihood', 'N/A'):.4f}")
        print(f"  Rho:    {results.get('rho_likelihood', 'N/A'):.4f}")
        print(f"  Div Sens: {results.get('div_sensitivity', 'N/A'):.4f}")
        
        print("\nFinite Difference (for comparison):")
        print(f"  Delta:  {results.get('delta_fd', 'N/A'):.4f}")
        print(f"  Gamma:  {results.get('gamma_fd', 'N/A'):.6f}")
        print(f"  Vega:   {results.get('vega_fd', 'N/A'):.4f}")


if __name__ == "__main__":
    example_usage()
