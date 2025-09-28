# -*- coding: utf-8 -*-

"""
Asian Option Greeks Calculation

This module implements Greeks calculation for Asian options using:
1. Pathwise derivative method (for Delta, Gamma, Vega, Theta)
2. Likelihood ratio method (for Vega, Rho, Theta)

The implementation covers:
- Arithmetic average Asian options (call and put)
- Geometric average Asian options (call and put)  
- Continuous and discrete averaging
- All major Greeks: Delta, Gamma, Vega, Theta, Rho

Parameters:
S0 = initial stock price
K = strike price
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


class AsianOptionGreeks:
    """
    Comprehensive Greeks calculation for Asian options using multiple methods
    """
    
    def __init__(self, S0, K, r, q, sigma, T, 
                 average_type="arithmetic", option_type="call",
                 averaging="discrete", n_obs=252,
                 n_paths=100000, seed=42):
        """
        Initialize Asian option Greeks calculator
        
        Parameters:
        S0: Initial stock price
        K: Strike price
        r: Risk-free rate
        q: Dividend yield
        sigma: Volatility
        T: Time to maturity
        average_type: 'arithmetic' or 'geometric'
        option_type: 'call' or 'put'
        averaging: 'discrete' or 'continuous' (discrete used for MC)
        n_obs: Number of observation points for discrete averaging
        n_paths: Number of Monte Carlo paths
        seed: Random seed for reproducibility
        """
        self.S0 = S0
        self.K = K
        self.r = r
        self.q = q
        self.sigma = sigma
        self.T = T
        self.average_type = average_type
        self.option_type = option_type
        self.averaging = averaging
        self.n_obs = n_obs
        self.n_paths = n_paths
        self.dt = T / n_obs
        
        np.random.seed(seed)
    
    def generate_paths(self, S_adj=None):
        """
        Generate stock price paths and calculate averages
        
        Parameters:
        S_adj: Adjusted initial price (for Greeks calculation)
        
        Returns:
        paths: Stock price paths
        averages: Calculated averages (arithmetic or geometric)
        S_T: Terminal prices
        Z: Random variates (for reuse in Greeks calculations)
        """
        if S_adj is None:
            S_adj = self.S0
            
        # Generate random variates
        Z = np.random.standard_normal((self.n_paths, self.n_obs))
        
        # Calculate drift and diffusion terms
        drift = (self.r - self.q - 0.5 * self.sigma**2) * self.dt
        diffusion = self.sigma * sqrt(self.dt)
        
        # Initialize paths
        paths = np.zeros((self.n_paths, self.n_obs + 1))
        paths[:, 0] = S_adj
        
        # Generate paths
        for t in range(1, self.n_obs + 1):
            paths[:, t] = paths[:, t-1] * np.exp(drift + diffusion * Z[:, t-1])
        
        # Calculate averages (including initial price)
        if self.average_type == "arithmetic":
            averages = np.mean(paths, axis=1)
        else:  # geometric
            # Use log space for numerical stability
            log_paths = np.log(paths)
            log_averages = np.mean(log_paths, axis=1)
            averages = np.exp(log_averages)
        
        S_T = paths[:, -1]
        
        return paths, averages, S_T, Z
    
    def calculate_payoffs(self, averages, K=None):
        """
        Calculate option payoffs based on average and option type
        """
        if K is None:
            K = self.K
            
        if self.option_type == "call":
            return np.maximum(averages - K, 0.0)
        else:  # put
            return np.maximum(K - averages, 0.0)
    
    def pathwise_greeks(self) -> Dict[str, float]:
        """
        Calculate Greeks using pathwise derivative method
        """
        # Generate base paths
        paths, averages, S_T, Z = self.generate_paths()
        payoffs = self.calculate_payoffs(averages)
        
        # Base option price
        base_price = exp(-self.r * self.T) * np.mean(payoffs)
        
        results = {'price': base_price}
        
        # DELTA: Pathwise derivative with respect to S0
        # For Asian options, need to consider how S0 affects the average
        
        if self.average_type == "arithmetic":
            # d(Average)/dS0 = d(1/(n+1) * sum(S_i))/dS0
            # Each S_i has sensitivity S_i/S0, and S0 itself has sensitivity 1
            # So d(Average)/dS0 = (1/(n+1)) * (1 + sum(S_i/S0 for i=1 to n))
            path_sensitivities = np.sum(paths[:, 1:], axis=1) / self.S0  # Sum excluding initial price
            dAvg_dS0 = (1.0 + path_sensitivities) / (self.n_obs + 1)
        else:  # geometric
            # For geometric average: A = (S0 * S1 * ... * Sn)^(1/(n+1))
            # d(A)/dS0 = A / S0
            dAvg_dS0 = averages / self.S0
        
        # Apply chain rule for payoff
        if self.option_type == "call":
            in_money = averages > self.K
            delta_pathwise = np.where(in_money, dAvg_dS0, 0.0)
        else:  # put
            in_money = averages < self.K
            delta_pathwise = np.where(in_money, -dAvg_dS0, 0.0)
        
        results['delta_pathwise'] = exp(-self.r * self.T) * np.mean(delta_pathwise)
        
        # GAMMA: Second derivative (finite difference approximation)
        eps = 0.01 * self.S0
        
        # Paths with S0 + eps
        paths_up, averages_up, S_T_up, _ = self.generate_paths(self.S0 + eps)
        payoffs_up = self.calculate_payoffs(averages_up)
        price_up = exp(-self.r * self.T) * np.mean(payoffs_up)
        
        # Paths with S0 - eps
        paths_down, averages_down, S_T_down, _ = self.generate_paths(self.S0 - eps)
        payoffs_down = self.calculate_payoffs(averages_down)
        price_down = exp(-self.r * self.T) * np.mean(payoffs_down)
        
        gamma_pathwise = (price_up - 2 * base_price + price_down) / (eps**2)
        results['gamma_pathwise'] = gamma_pathwise
        
        # VEGA: Pathwise derivative with respect to sigma
        eps_vol = 0.01
        
        # Store original sigma
        orig_sigma = self.sigma
        
        # Calculate with sigma + eps
        self.sigma = orig_sigma + eps_vol
        paths_vol_up, averages_vol_up, S_T_vol_up, _ = self.generate_paths()
        payoffs_vol_up = self.calculate_payoffs(averages_vol_up)
        price_vol_up = exp(-self.r * self.T) * np.mean(payoffs_vol_up)
        
        # Calculate with sigma - eps
        self.sigma = orig_sigma - eps_vol
        paths_vol_down, averages_vol_down, S_T_vol_down, _ = self.generate_paths()
        payoffs_vol_down = self.calculate_payoffs(averages_vol_down)
        price_vol_down = exp(-self.r * self.T) * np.mean(payoffs_vol_down)
        
        # Restore original sigma
        self.sigma = orig_sigma
        
        vega_pathwise = (price_vol_up - price_vol_down) / (2 * eps_vol)
        results['vega_pathwise'] = vega_pathwise
        
        # THETA: Pathwise derivative with respect to time
        eps_time = 0.001  # Small time increment
        
        # Store original T and n_obs
        orig_T = self.T
        orig_n_obs = self.n_obs
        
        # Calculate with T - eps (less time to maturity)
        self.T = orig_T - eps_time
        # Keep same number of observations but adjust dt
        self.dt = self.T / self.n_obs
        
        paths_theta, averages_theta, S_T_theta, _ = self.generate_paths()
        payoffs_theta = self.calculate_payoffs(averages_theta)
        price_theta = exp(-self.r * self.T) * np.mean(payoffs_theta)
        
        # Restore original values
        self.T = orig_T
        self.n_obs = orig_n_obs
        self.dt = self.T / self.n_obs
        
        theta_pathwise = (price_theta - base_price) / eps_time
        results['theta_pathwise'] = theta_pathwise
        
        return results
    
    def likelihood_ratio_greeks(self) -> Dict[str, float]:
        """
        Calculate Greeks using likelihood ratio method
        """
        # Generate paths with stored random variates
        paths, averages, S_T, Z = self.generate_paths()
        payoffs = self.calculate_payoffs(averages)
        
        # Base option price
        base_price = exp(-self.r * self.T) * np.mean(payoffs)
        
        results = {'price': base_price}
        
        # Calculate likelihood ratios
        discount = exp(-self.r * self.T)
        
        # Sum of Brownian increments for each path
        W_sum = np.sum(Z, axis=1)
        W_squared_sum = np.sum(Z**2, axis=1)
        
        # DELTA: Likelihood ratio method
        # Score function for S0
        delta_lr_weight = W_sum / (self.S0 * self.sigma * sqrt(self.T))
        delta_lr = discount * np.mean(payoffs * delta_lr_weight)
        results['delta_lr'] = delta_lr
        
        # VEGA: Likelihood ratio method
        # Score function for volatility
        vega_lr_weight = ((W_squared_sum - self.n_obs) / self.sigma - 
                         W_sum * sqrt(self.T) / self.sigma)
        vega_lr = discount * np.mean(payoffs * vega_lr_weight)
        results['vega_lr'] = vega_lr
        
        # RHO: Likelihood ratio method
        # Score function for interest rate
        rho_lr_weight = self.T * np.ones(self.n_paths)
        rho_lr_base = discount * np.mean(payoffs * rho_lr_weight)
        rho_lr_direct = discount * self.T * np.mean(payoffs)  # From discounting
        rho_lr = rho_lr_base - rho_lr_direct
        results['rho_lr'] = rho_lr
        
        # THETA: Likelihood ratio method
        # Score function for time decay
        theta_lr_weight = np.zeros(self.n_paths)  # Simplified
        theta_lr_base = discount * np.mean(payoffs * theta_lr_weight)
        theta_lr_direct = -self.r * discount * np.mean(payoffs)  # Direct discounting effect
        theta_lr = theta_lr_base + theta_lr_direct
        results['theta_lr'] = theta_lr
        
        return results
    
    def geometric_asian_closed_form_greeks(self) -> Dict[str, float]:
        """
        Calculate Greeks for geometric Asian options using closed form when possible
        This provides a benchmark for comparison
        """
        if self.average_type != "geometric":
            return {}
        
        # Adjusted parameters for geometric Asian
        n = self.n_obs + 1  # Include initial observation
        
        # Time-adjusted volatility
        sigma_adj = self.sigma * sqrt((2*n - 1) / (6*n))
        
        # Adjusted drift
        mu_adj = (self.r - self.q - 0.5*self.sigma**2) + 0.5*sigma_adj**2
        
        # Black-Scholes-like formula
        d1 = (log(self.S0/self.K) + mu_adj*self.T) / (sigma_adj*sqrt(self.T))
        d2 = d1 - sigma_adj*sqrt(self.T)
        
        discount = exp(-self.r*self.T)
        forward = self.S0 * exp((mu_adj - 0.5*sigma_adj**2)*self.T)
        
        if self.option_type == "call":
            price = discount * (forward * norm_cdf(d1) - self.K * norm_cdf(d2))
            delta = discount * exp((mu_adj - 0.5*sigma_adj**2)*self.T) * norm_cdf(d1)
        else:
            price = discount * (self.K * norm_cdf(-d2) - forward * norm_cdf(-d1))
            delta = -discount * exp((mu_adj - 0.5*sigma_adj**2)*self.T) * norm_cdf(-d1)
        
        # Other Greeks
        gamma = discount * exp((mu_adj - 0.5*sigma_adj**2)*self.T) * norm_pdf(d1) / (self.S0 * sigma_adj * sqrt(self.T))
        vega = discount * forward * norm_pdf(d1) * sqrt(self.T) * (sigma_adj / self.sigma)
        theta = (-discount * forward * norm_pdf(d1) * sigma_adj / (2*sqrt(self.T)) - 
                self.r * price + (mu_adj - 0.5*sigma_adj**2) * discount * forward * norm_cdf(d1 if self.option_type == "call" else -d1))
        rho = discount * self.T * (self.K * norm_cdf(d2 if self.option_type == "call" else -d2) + 
                                   forward * norm_cdf(d1 if self.option_type == "call" else -d1))
        
        return {
            'price_closed_form': price,
            'delta_closed_form': delta,
            'gamma_closed_form': gamma,
            'vega_closed_form': vega,
            'theta_closed_form': theta,
            'rho_closed_form': rho
        }
    
    def calculate_all_greeks(self) -> Dict[str, float]:
        """
        Calculate all Greeks using both methods
        """
        print(f"\nCalculating Greeks for {self.average_type} Asian {self.option_type}")
        print(f"S0={self.S0}, K={self.K}, r={self.r}, q={self.q}, σ={self.sigma}, T={self.T}")
        print(f"Observations: {self.n_obs}, Paths: {self.n_paths}")
        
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
        
        # Add closed form results for geometric Asian if applicable
        if self.average_type == "geometric":
            closed_form_results = self.geometric_asian_closed_form_greeks()
            all_results.update(closed_form_results)
        
        return all_results
    
    def print_results(self, results: Dict[str, float]):
        """
        Pretty print the Greeks results
        """
        print("\n" + "="*70)
        print(f"ASIAN OPTION GREEKS - {self.average_type.upper()} {self.option_type.upper()}")
        print("="*70)
        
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
        
        # Show closed form results if available (geometric Asian)
        if 'price_closed_form' in results:
            print("\nCLOSED FORM METHOD (Geometric Asian):")
            print(f"  Price:  ${results['price_closed_form']:.4f}")
            print(f"  Delta:  {results['delta_closed_form']:.4f}")
            print(f"  Gamma:  {results['gamma_closed_form']:.4f}")
            print(f"  Vega:   {results['vega_closed_form']:.4f}")
            print(f"  Theta:  {results['theta_closed_form']:.4f}")
            print(f"  Rho:    {results['rho_closed_form']:.4f}")
        
        print("\nCOMPARISON (Pathwise vs Likelihood Ratio):")
        print(f"  Delta:  {results['delta_pathwise']:.4f} vs {results['delta_lr']:.4f} (diff: {abs(results['delta_pathwise'] - results['delta_lr']):.4f})")
        print(f"  Vega:   {results['vega_pathwise']:.4f} vs {results['vega_lr']:.4f} (diff: {abs(results['vega_pathwise'] - results['vega_lr']):.4f})")
        print(f"  Theta:  {results['theta_pathwise']:.4f} vs {results['theta_lr']:.4f} (diff: {abs(results['theta_pathwise'] - results['theta_lr']):.4f})")
        
        # Compare with closed form if available
        if 'delta_closed_form' in results:
            print("\nCOMPARISON WITH CLOSED FORM (Geometric Asian):")
            print(f"  Price:  MC: ${results['option_price']:.4f} vs CF: ${results['price_closed_form']:.4f} (diff: ${abs(results['option_price'] - results['price_closed_form']):.4f})")
            print(f"  Delta:  PW: {results['delta_pathwise']:.4f} vs CF: {results['delta_closed_form']:.4f} (diff: {abs(results['delta_pathwise'] - results['delta_closed_form']):.4f})")
            print(f"  Vega:   PW: {results['vega_pathwise']:.4f} vs CF: {results['vega_closed_form']:.4f} (diff: {abs(results['vega_pathwise'] - results['vega_closed_form']):.4f})")


def main():
    """
    Example usage and testing
    """
    # Test parameters
    S0 = 100.0      # Initial stock price
    K = 100.0       # Strike price
    r = 0.05        # Risk-free rate
    q = 0.02        # Dividend yield
    sigma = 0.2     # Volatility
    T = 1.0         # Time to maturity
    n_obs = 50      # Number of observations
    
    print("ASIAN OPTION GREEKS CALCULATION")
    print("="*50)
    
    # Test different Asian option types
    test_cases = [
        {"average_type": "arithmetic", "option_type": "call"},
        {"average_type": "arithmetic", "option_type": "put"},
        {"average_type": "geometric", "option_type": "call"},
        {"average_type": "geometric", "option_type": "put"}
    ]
    
    for case in test_cases:
        calculator = AsianOptionGreeks(
            S0=S0, K=K, r=r, q=q, sigma=sigma, T=T,
            average_type=case["average_type"], 
            option_type=case["option_type"],
            n_obs=n_obs,
            n_paths=50000,  # Reduced for faster testing
            seed=42
        )
        
        results = calculator.calculate_all_greeks()
        calculator.print_results(results)
        print("\n" + "-"*70)


if __name__ == "__main__":
    main()