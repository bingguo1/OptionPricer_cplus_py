# -*- coding: utf-8 -*-

"""
Comprehensive Asian Option Pricing Implementation

This module implements Asian option pricing using various methods:
1. Geometric Average Asian Options - Closed Form
2. Arithmetic Average Asian Options - Monte Carlo
3. Both continuous and discrete averaging
4. Includes dividend yield adjustments

Parameters:
s0 = initial stock price
k = strike price  
r = risk-free rate
q = dividend yield
sig = volatility
T = time to maturity
n_obs = number of observations for discrete averaging
n_sim = number of Monte Carlo simulations
n_steps = number of time steps in simulation
"""

import numpy as np
from math import exp, sqrt, log, pi, erf
import random
from scipy.stats import norm


def norm_cdf(x):
    """
    Cumulative distribution function for standard normal distribution
    Using error function approximation to avoid scipy dependency
    """
    # return norm.cdf(x)
    return 0.5 * (1 + erf(x / sqrt(2)))


class AsianOption:
    """Asian Option pricing class with multiple implementation methods"""
    
    def __init__(self, s0, k, r, q, sig, T):
        self.s0 = s0  # Initial stock price
        self.k = k    # Strike price
        self.r = r    # Risk-free rate
        self.q = q    # Dividend yield
        self.sig = sig  # Volatility
        self.T = T    # Time to maturity
        
    # ============================================================================
    # GEOMETRIC AVERAGE ASIAN OPTIONS - CLOSED FORM SOLUTIONS
    # ============================================================================
    
    def geometric_asian_continuous_closed_form(self):
        """
        Closed form solution for continuously averaged geometric Asian options
        Uses the fact that geometric average of lognormal variables is lognormal
        Includes dividend yield adjustment
        """
        # Adjusted parameters for geometric averaging with dividends
        sig_adj = self.sig / sqrt(3)  # Adjusted volatility
        rho = 0.5 * (self.r - self.q - 0.5 * self.sig**2 + sig_adj**2)  # Adjusted drift with dividends
        print(f"Adjusted volatility: {sig_adj}, Adjusted drift: {rho}")
        # Black-Scholes formula with adjusted parameters
        d1 = (log(self.s0 / self.k) + (rho + 0.5 * sig_adj**2) * self.T) / (sig_adj * sqrt(self.T))
        d2 = d1 - sig_adj * sqrt(self.T)
        print(f"d1: {d1}, d2: {d2}")
        
        call_price = exp(-self.r * self.T) * (self.s0 * exp((rho - self.q) * self.T) * norm_cdf(d1) - self.k * norm_cdf(d2))
        put_price = exp(-self.r * self.T) * (self.k * norm_cdf(-d2) - self.s0 * exp(rho* self.T) * norm_cdf(-d1))
        
        return {
            'call_geometric_continuous': call_price,
            'put_geometric_continuous': put_price,
            'method': 'Closed Form - Continuous Geometric'
        }
    
    def geometric_asian_discrete_closed_form(self, n_obs):
        """
        Closed form solution for discretely averaged geometric Asian options
        n_obs: number of observation points
        Includes dividend yield adjustment
        """
        # Time points for discrete observations
        dt = self.T / n_obs
        
        # Adjusted volatility for discrete case
        sig_adj = self.sig * sqrt((2 * n_obs + 1) / (6 * n_obs))
        
        # Adjusted drift rate with dividends
        rho = self.r - self.q - 0.5 * self.sig**2 + 0.5 * sig_adj**2
        
        # Modified Black-Scholes formula
        d1 = (log(self.s0 / self.k) + rho * self.T) / (sig_adj * sqrt(self.T))
        d2 = d1 - sig_adj * sqrt(self.T)
        
        discount = exp(-self.r * self.T)
        forward = self.s0 * exp((rho - 0.5 * sig_adj**2) * self.T)
        
        call_price = discount * (forward * norm_cdf(d1) - self.k * norm_cdf(d2))
        put_price = discount * (self.k * norm_cdf(-d2) - forward * norm_cdf(-d1))
        
        return {
            'call_geometric_discrete': call_price,
            'put_geometric_discrete': put_price,
            'n_observations': n_obs,
            'method': 'Closed Form - Discrete Geometric'
        }
    
    # ============================================================================
    # ARITHMETIC AVERAGE ASIAN OPTIONS - MONTE CARLO METHODS  
    # ============================================================================
    
    def arithmetic_asian_continuous_mc(self, n_sim=100000, n_steps=1000):
        """
        Monte Carlo simulation for continuously averaged arithmetic Asian options
        Uses fine discretization to approximate continuous averaging
        Includes dividend yield adjustment
        """
        random.seed(42)  # For reproducible results
        np.random.seed(42)
        
        dt = self.T / n_steps
        drift = (self.r - self.q - 0.5 * self.sig**2) * dt  # Include dividend yield
        diffusion = self.sig * sqrt(dt)
        
        call_payoffs = []
        put_payoffs = []
        
        for i in range(n_sim):
            # Generate stock path
            stock_path = [self.s0]
            for j in range(n_steps):
                z = random.gauss(0, 1)
                s_new = stock_path[-1] * exp(drift + diffusion * z)
                stock_path.append(s_new)
            
            # Calculate arithmetic average (continuous approximation)
            avg_price = np.mean(stock_path)
            
            # Calculate payoffs
            call_payoff = max(avg_price - self.k, 0)
            put_payoff = max(self.k - avg_price, 0)
            
            call_payoffs.append(call_payoff)
            put_payoffs.append(put_payoff)
        
        # Discount to present value
        discount_factor = exp(-self.r * self.T)
        call_price = np.mean(call_payoffs) * discount_factor
        put_price = np.mean(put_payoffs) * discount_factor
        
        # Calculate standard errors
        call_se = np.std(call_payoffs) / sqrt(n_sim) * discount_factor
        put_se = np.std(put_payoffs) / sqrt(n_sim) * discount_factor
        
        return {
            'call_arithmetic_continuous': call_price,
            'put_arithmetic_continuous': put_price,
            'call_standard_error': call_se,
            'put_standard_error': put_se,
            'n_simulations': n_sim,
            'n_steps': n_steps,
            'method': 'Monte Carlo - Continuous Arithmetic'
        }
    
    def arithmetic_asian_discrete_mc(self, n_obs, n_sim=100000):
        """
        Monte Carlo simulation for discretely averaged arithmetic Asian options
        n_obs: number of discrete observation points
        Includes dividend yield adjustment
        """
        random.seed(42)  # For reproducible results
        
        # Time points for observations
        obs_times = np.linspace(0, self.T, n_obs + 1)[1:]  # Exclude t=0
        
        call_payoffs = []
        put_payoffs = []
        
        for i in range(n_sim):
            # Generate stock prices at observation times
            stock_prices = [self.s0]
            current_time = 0
            current_price = self.s0
            
            for obs_time in obs_times:
                dt = obs_time - current_time
                z = random.gauss(0, 1)
                current_price = current_price * exp((self.r - self.q - 0.5 * self.sig**2) * dt + self.sig * sqrt(dt) * z)
                stock_prices.append(current_price)
                current_time = obs_time
            
            # Calculate arithmetic average
            avg_price = np.mean(stock_prices)
            
            # Calculate payoffs
            call_payoff = max(avg_price - self.k, 0)
            put_payoff = max(self.k - avg_price, 0)
            
            call_payoffs.append(call_payoff)
            put_payoffs.append(put_payoff)
        
        # Discount to present value
        discount_factor = exp(-self.r * self.T)
        call_price = np.mean(call_payoffs) * discount_factor
        put_price = np.mean(put_payoffs) * discount_factor
        
        # Calculate standard errors
        call_se = np.std(call_payoffs) / sqrt(n_sim) * discount_factor
        put_se = np.std(put_payoffs) / sqrt(n_sim) * discount_factor
        
        return {
            'call_arithmetic_discrete': call_price,
            'put_arithmetic_discrete': put_price,
            'call_standard_error': call_se,
            'put_standard_error': put_se,
            'n_observations': n_obs,
            'n_simulations': n_sim,
            'method': 'Monte Carlo - Discrete Arithmetic'
        }
    
    # ============================================================================
    # CONTROL VARIATE METHOD FOR IMPROVED ACCURACY
    # ============================================================================
    
    def arithmetic_asian_mc_control_variate(self, n_obs, n_sim=100000):
        """
        Monte Carlo with control variate technique using geometric Asian option
        This reduces variance and improves accuracy for arithmetic Asian options
        Includes dividend yield adjustment
        """
        random.seed(42)
        
        # Get analytical geometric Asian price for control variate
        geometric_analytical = self.geometric_asian_discrete_closed_form(n_obs)
        
        # Time points for observations
        obs_times = np.linspace(0, self.T, n_obs + 1)[1:]
        
        call_payoffs_arith = []
        put_payoffs_arith = []
        call_payoffs_geom = []
        put_payoffs_geom = []
        
        for i in range(n_sim):
            # Generate stock prices at observation times
            stock_prices = [self.s0]
            current_time = 0
            current_price = self.s0
            
            for obs_time in obs_times:
                dt = obs_time - current_time
                z = random.gauss(0, 1)
                current_price = current_price * exp((self.r - self.q - 0.5 * self.sig**2) * dt + self.sig * sqrt(dt) * z)
                stock_prices.append(current_price)
                current_time = obs_time
            
            # Calculate both arithmetic and geometric averages
            arith_avg = np.mean(stock_prices)
            geom_avg = np.exp(np.mean(np.log(stock_prices)))
            
            # Calculate payoffs for both
            call_arith = max(arith_avg - self.k, 0)
            put_arith = max(self.k - arith_avg, 0)
            call_geom = max(geom_avg - self.k, 0)
            put_geom = max(self.k - geom_avg, 0)
            
            call_payoffs_arith.append(call_arith)
            put_payoffs_arith.append(put_arith)
            call_payoffs_geom.append(call_geom)
            put_payoffs_geom.append(put_geom)
        
        # Control variate adjustment
        discount_factor = exp(-self.r * self.T)
        
        # Calculate covariances for optimal control variate coefficient
        call_cov = np.cov(call_payoffs_arith, call_payoffs_geom)[0, 1]
        put_cov = np.cov(put_payoffs_arith, put_payoffs_geom)[0, 1]
        call_var_geom = np.var(call_payoffs_geom)
        put_var_geom = np.var(put_payoffs_geom)
        
        # Optimal control variate coefficients
        beta_call = call_cov / call_var_geom if call_var_geom > 0 else 0
        beta_put = put_cov / put_var_geom if put_var_geom > 0 else 0
        
        # Control variate adjustment
        call_geom_mc = np.mean(call_payoffs_geom) * discount_factor
        put_geom_mc = np.mean(put_payoffs_geom) * discount_factor
        
        call_adjusted = np.mean(call_payoffs_arith) * discount_factor - beta_call * (call_geom_mc - geometric_analytical['call_geometric_discrete'])
        put_adjusted = np.mean(put_payoffs_arith) * discount_factor - beta_put * (put_geom_mc - geometric_analytical['put_geometric_discrete'])
        
        return {
            'call_arithmetic_cv': call_adjusted,
            'put_arithmetic_cv': put_adjusted,
            'call_geometric_analytical': geometric_analytical['call_geometric_discrete'],
            'put_geometric_analytical': geometric_analytical['put_geometric_discrete'],
            'beta_call': beta_call,
            'beta_put': beta_put,
            'method': 'Monte Carlo with Control Variate'
        }
    
    # ============================================================================
    # COMPREHENSIVE PRICING METHOD
    # ============================================================================
    
    def price_all_methods(self, n_obs=50, n_sim=100000, n_steps=1000):
        """
        Calculate Asian option prices using all available methods
        Returns a comprehensive dictionary with all results
        """
        results = {}
        
        # Geometric Asian - Closed Form
        results.update(self.geometric_asian_continuous_closed_form())
        results.update(self.geometric_asian_discrete_closed_form(n_obs))
        
        # Arithmetic Asian - Monte Carlo
        results.update(self.arithmetic_asian_continuous_mc(n_sim, n_steps))
        results.update(self.arithmetic_asian_discrete_mc(n_obs, n_sim))
        
        # Control Variate Method
        results.update(self.arithmetic_asian_mc_control_variate(n_obs, n_sim))
        
        return results


# ============================================================================
# STANDALONE FUNCTIONS FOR BACKWARD COMPATIBILITY
# ============================================================================

def geometric_asian_closed_form(s0, k, r, q, sig, T, averaging_type='continuous', n_obs=None):
    """Standalone function for geometric Asian option closed form pricing"""
    option = AsianOption(s0, k, r, q, sig, T)
    if averaging_type == 'continuous':
        return option.geometric_asian_continuous_closed_form()
    elif averaging_type == 'discrete' and n_obs is not None:
        return option.geometric_asian_discrete_closed_form(n_obs)
    else:
        raise ValueError("For discrete averaging, n_obs must be specified")


def arithmetic_asian_monte_carlo(s0, k, r, q, sig, T, averaging_type='discrete', n_obs=50, n_sim=100000, n_steps=1000):
    """Standalone function for arithmetic Asian option Monte Carlo pricing"""
    option = AsianOption(s0, k, r, q, sig, T)
    if averaging_type == 'continuous':
        return option.arithmetic_asian_continuous_mc(n_sim, n_steps)
    elif averaging_type == 'discrete':
        return option.arithmetic_asian_discrete_mc(n_obs, n_sim)
    else:
        raise ValueError("averaging_type must be 'continuous' or 'discrete'")


# ============================================================================
# EXAMPLE USAGE AND TESTING
# ============================================================================

def example_usage():
    """Example demonstrating all pricing methods"""
    # Parameters
    s0 = 80    # Initial stock price
    k = 85       # Strike price
    r = 0.05      # Risk-free rate (5%)
    q = -0.03      # Dividend yield (2%)
    sig = 0.2     # Volatility (20%)
    T = 0.25       # 1 year to maturity
    n_obs = 12    # Monthly observations
    
    print("=== Asian Option Pricing Comprehensive Example ===\n")
    print(f"Parameters: S0=${s0}, K=${k}, r={r:.1%}, q={q:.1%}, σ={sig:.1%}, T={T} years")
    print(f"Discrete observations: {n_obs}\n")
    
    # Create option instance
    asian_opt = AsianOption(s0, k, r, q, sig, T)
    
    # Price using all methods
    results = asian_opt.price_all_methods(n_obs=n_obs, n_sim=50000)
    
    # Display results
    print("GEOMETRIC AVERAGE ASIAN OPTIONS (Closed Form):")
    print("-" * 50)
    print(f"Continuous - Call: ${results['call_geometric_continuous']:.4f}")
    print(f"Continuous - Put:  ${results['put_geometric_continuous']:.4f}")
    print(f"Discrete - Call:   ${results['call_geometric_discrete']:.4f}")
    print(f"Discrete - Put:    ${results['put_geometric_discrete']:.4f}")
    
    print("\nARITHMETIC AVERAGE ASIAN OPTIONS (Monte Carlo):")
    print("-" * 50)
    print(f"Continuous - Call: ${results['call_arithmetic_continuous']:.4f} ± {results['call_standard_error']:.4f}")
    print(f"Continuous - Put:  ${results['put_arithmetic_continuous']:.4f} ± {results['put_standard_error']:.4f}")
    print(f"Discrete - Call:   ${results['call_arithmetic_discrete']:.4f} ± {results['call_standard_error']:.4f}")
    print(f"Discrete - Put:    ${results['put_arithmetic_discrete']:.4f} ± {results['put_standard_error']:.4f}")
    
    print("\nCONTROL VARIATE METHOD:")
    print("-" * 50)
    print(f"Call: ${results['call_arithmetic_cv']:.4f}")
    print(f"Put:  ${results['put_arithmetic_cv']:.4f}")


if __name__ == "__main__":
    # example_usage()
    s0 = 80    # Initial stock price
    k = 85       # Strike price
    r = 0.05      # Risk-free rate (5%)
    q = -0.03      # Dividend yield (2%)
    sig = 0.2     # Volatility (20%)
    T = 0.25       # 1 year to maturity
    n_obs = 12    # Monthly observations
    result = geometric_asian_closed_form(s0, k, r, q, sig, T, averaging_type='continuous', n_obs=None)
    print(result)
