#!/usr/bin/env python3

# Simple test script for Asian option pricing
import sys
sys.path.append('.')

try:
    print("Importing modules...")
    from math import exp, sqrt, log, pi, erf
    import random
    import numpy as np
    print("Basic imports successful")
    
    # Test norm_cdf function
    def norm_cdf(x):
        """Cumulative distribution function for standard normal distribution"""
        return 0.5 * (1 + erf(x / sqrt(2)))
    
    print(f"norm_cdf(0) = {norm_cdf(0)}")  # Should be 0.5
    print(f"norm_cdf(1) = {norm_cdf(1):.4f}")  # Should be around 0.8413
    
    # Test basic Asian option setup
    s0, k, r, q, sig, T = 100, 100, 0.05, 0.02, 0.2, 1.0
    print(f"Parameters: S0={s0}, K={k}, r={r}, q={q}, sig={sig}, T={T}")
    
    # Test geometric Asian continuous closed form
    sig_adj = sig / sqrt(3)
    rho = 0.5 * (r - q - 0.5 * sig**2 + sig_adj**2)
    
    d1 = (log(s0 / k) + (rho + 0.5 * sig_adj**2) * T) / (sig_adj * sqrt(T))
    d2 = d1 - sig_adj * sqrt(T)
    
    call_price = exp(-r * T) * (s0 * exp((rho - q) * T) * norm_cdf(d1) - k * norm_cdf(d2))
    put_price = exp(-r * T) * (k * norm_cdf(-d2) - s0 * exp((rho - q) * T) * norm_cdf(-d1))
    
    print(f"Geometric Asian Call: {call_price:.4f}")
    print(f"Geometric Asian Put: {put_price:.4f}")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
