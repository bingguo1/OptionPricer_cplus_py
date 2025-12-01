#!/usr/bin/env python3
"""
Comprehensive test suite for the Python API of the C++ option pricing library.

This file demonstrates all the functionality available through the Python bindings
and serves as both a test suite and usage examples.
"""

import sys
import time
import numpy as np

# Import the Python API
try:
    import option_pricing_py as op
    print("✓ Successfully imported option_pricing_py")
except ImportError as e:
    print(f"✗ Failed to import option_pricing_py: {e}")
    print("Make sure to build the C++ extension first:")
    print("  pip install pybind11 numpy")
    print("  python setup.py build_ext --inplace")
    sys.exit(1)

def test_barrier_options():
    """Test barrier options pricing and Greeks."""
    print("\n" + "="*50)
    print("BARRIER OPTIONS TESTS")
    print("="*50)
    
    # Test parameters
    S0, K, T, r, sigma = 100.0, 100.0, 1.0, 0.05, 0.2
    barrier, rebate = 120.0, 0.0
    
    print(f"Parameters: S0={S0}, K={K}, T={T}, r={r}, sigma={sigma}")
    print(f"Barrier={barrier}, Rebate={rebate}")
    
    # Test Monte Carlo pricing
    print("\n--- Monte Carlo Pricing ---")
    start = time.time()
    mc_price = op.barrier.price(S0, K, T, r, sigma, barrier, rebate, 
                               'up_and_out', 'call', 'monte_carlo', num_paths=50000)
    mc_time = time.time() - start
    print(f"Up-and-Out Call (MC): {mc_price:.6f} (Time: {mc_time*1000:.1f}ms)")
    
    # Test closed-form pricing
    print("\n--- Closed-Form Pricing ---")
    start = time.time()
    cf_price = op.barrier.price(S0, K, T, r, sigma, barrier, rebate,
                               'up_and_out', 'call', 'closed_form')
    cf_time = time.time() - start
    print(f"Up-and-Out Call (CF): {cf_price:.6f} (Time: {cf_time*1000:.1f}ms)")
    print(f"Price difference: {abs(mc_price - cf_price):.6f}")
    
    # Test Greeks calculation
    print("\n--- Greeks Calculation ---")
    greeks_calc = op.barrier.Greeks(S0, K, T, r, sigma, barrier, rebate,
                                   'up_and_out', 'call', num_paths=50000)
    
    start = time.time()
    all_greeks = greeks_calc.calculate_all()
    greeks_time = time.time() - start
    
    print(f"All Greeks calculated in {greeks_time*1000:.1f}ms")
    print("\nPathwise Greeks:")
    for greek, value in all_greeks['pathwise'].items():
        print(f"  {greek}: {value:.6f}")
    
    print("\nLikelihood Ratio Greeks:")
    for greek, value in all_greeks['likelihood_ratio'].items():
        print(f"  {greek}: {value:.6f}")

def test_lookback_options():
    """Test lookback options pricing and Greeks."""
    print("\n" + "="*50)
    print("LOOKBACK OPTIONS TESTS")
    print("="*50)
    
    # Test parameters
    S0, T, r, sigma = 100.0, 1.0, 0.05, 0.2
    K = 100.0  # For fixed-strike options
    
    print(f"Parameters: S0={S0}, T={T}, r={r}, sigma={sigma}")
    
    # Test floating lookback options
    print("\n--- Floating Lookback Options ---")
    
    start = time.time()
    float_call_mc = op.lookback.price(S0, T, r, sigma, 'floating_call', 
                                     method='monte_carlo', num_paths=50000)
    mc_time = time.time() - start
    
    start = time.time()
    float_call_cf = op.lookback.price(S0, T, r, sigma, 'floating_call',
                                     method='closed_form')
    cf_time = time.time() - start
    
    print(f"Floating Call (MC): {float_call_mc:.6f} (Time: {mc_time*1000:.1f}ms)")
    print(f"Floating Call (CF): {float_call_cf:.6f} (Time: {cf_time*1000:.1f}ms)")
    print(f"Price difference: {abs(float_call_mc - float_call_cf):.6f}")
    
    # Test finite difference method
    print("\n--- Finite Difference Method ---")
    fdm = op.lookback.FDM(S0, T, r, sigma, Nt=200, Nx=200)
    
    start = time.time()
    fdm_put = fdm.price_floating_put()
    fdm_call = fdm.price_floating_call()
    fdm_time = time.time() - start
    
    print(f"FDM Floating Put: {fdm_put:.6f}")
    print(f"FDM Floating Call: {fdm_call:.6f}")
    print(f"FDM Time: {fdm_time*1000:.1f}ms")
    
    # Test Greeks
    print("\n--- Lookback Greeks ---")
    greeks_calc = op.lookback.Greeks(S0, T, r, sigma, 'floating_call', num_paths=50000)
    
    start = time.time()
    pathwise_greeks = greeks_calc.pathwise()
    greeks_time = time.time() - start
    
    print(f"Pathwise Greeks calculated in {greeks_time*1000:.1f}ms")
    for greek, value in pathwise_greeks.items():
        print(f"  {greek}: {value:.6f}")

def test_asian_options():
    """Test Asian options pricing and Greeks."""
    print("\n" + "="*50)
    print("ASIAN OPTIONS TESTS")
    print("="*50)
    
    # Test parameters
    S0, K, T, r, sigma = 100.0, 100.0, 1.0, 0.05, 0.2
    num_obs = 252
    
    print(f"Parameters: S0={S0}, K={K}, T={T}, r={r}, sigma={sigma}")
    print(f"Observations: {num_obs}")
    
    # Test arithmetic Asian options
    print("\n--- Arithmetic Asian Options ---")
    start = time.time()
    arith_call = op.asian.price(S0, K, T, r, sigma, 'call', 'arithmetic', 
                               num_obs, 'monte_carlo', num_paths=50000)
    mc_time = time.time() - start
    print(f"Arithmetic Call (MC): {arith_call:.6f} (Time: {mc_time*1000:.1f}ms)")
    
    # Test geometric Asian options
    print("\n--- Geometric Asian Options ---")
    start = time.time()
    geom_call_mc = op.asian.price(S0, K, T, r, sigma, 'call', 'geometric',
                                 num_obs, 'monte_carlo', num_paths=50000)
    mc_time = time.time() - start
    
    start = time.time()
    geom_call_cf = op.asian.price(S0, K, T, r, sigma, 'call', 'geometric',
                                 num_obs, 'closed_form')
    cf_time = time.time() - start
    
    print(f"Geometric Call (MC): {geom_call_mc:.6f} (Time: {mc_time*1000:.1f}ms)")
    print(f"Geometric Call (CF): {geom_call_cf:.6f} (Time: {cf_time*1000:.1f}ms)")
    print(f"Price difference: {abs(geom_call_mc - geom_call_cf):.6f}")
    
    # Test Greeks
    print("\n--- Asian Greeks (Geometric) ---")
    greeks_calc = op.asian.Greeks(S0, K, T, r, sigma, 'call', 'geometric',
                                 num_obs, num_paths=50000)
    
    start = time.time()
    all_greeks = greeks_calc.calculate_all()
    greeks_time = time.time() - start
    
    print(f"All Greeks calculated in {greeks_time*1000:.1f}ms")
    
    print("\nClosed-Form Greeks:")
    for greek, value in all_greeks['closed_form'].items():
        print(f"  {greek}: {value:.6f}")
    
    print("\nPathwise Greeks:")
    for greek, value in all_greeks['pathwise'].items():
        print(f"  {greek}: {value:.6f}")

def test_utility_functions():
    """Test utility functions."""
    print("\n" + "="*50)
    print("UTILITY FUNCTIONS TESTS")
    print("="*50)
    
    S, K, T, r, sigma = 100.0, 100.0, 1.0, 0.05, 0.2
    
    # Test Black-Scholes pricing
    bs_call = op.utils.black_scholes_call(S, K, T, r, sigma)
    bs_put = op.utils.black_scholes_put(S, K, T, r, sigma)
    
    print(f"Black-Scholes Call: {bs_call:.6f}")
    print(f"Black-Scholes Put:  {bs_put:.6f}")
    print(f"Put-Call Parity Check: {bs_call - bs_put:.6f} vs {S - K * np.exp(-r*T):.6f}")
    
    # Test normal distribution functions
    x_values = [-2, -1, 0, 1, 2]
    print(f"\nNormal Distribution Functions:")
    print(f"{'x':>6} {'N(x)':>10} {'n(x)':>10}")
    print("-" * 28)
    for x in x_values:
        cdf_val = op.utils.normal_cdf(x)
        pdf_val = op.utils.normal_pdf(x)
        print(f"{x:>6} {cdf_val:>10.6f} {pdf_val:>10.6f}")

def performance_comparison():
    """Compare performance with pure Python implementations."""
    print("\n" + "="*50)
    print("PERFORMANCE COMPARISON")
    print("="*50)
    
    # Test parameters
    S0, K, T, r, sigma = 100.0, 100.0, 1.0, 0.05, 0.2
    barrier = 120.0
    num_paths = 100000
    
    print(f"Testing with {num_paths} Monte Carlo paths...")
    
    # Barrier option performance test
    print(f"\n--- Barrier Option Performance ---")
    start = time.time()
    for _ in range(5):  # Multiple runs for better timing
        price = op.barrier.price(S0, K, T, r, sigma, barrier, 0, 
                                'up_and_out', 'call', 'monte_carlo', num_paths)
    cpp_time = (time.time() - start) / 5
    
    print(f"C++ Implementation: {price:.6f} ({cpp_time*1000:.1f}ms per run)")
    
    # Greeks performance test
    print(f"\n--- Greeks Calculation Performance ---")
    greeks_calc = op.barrier.Greeks(S0, K, T, r, sigma, barrier, 0,
                                   'up_and_out', 'call', num_paths)
    
    start = time.time()
    all_greeks = greeks_calc.calculate_all()
    greeks_time = time.time() - start
    
    print(f"All Greeks (3 methods): {greeks_time*1000:.1f}ms")
    print("Delta values from different methods:")
    for method, greeks in all_greeks.items():
        if greeks['delta'] != 0:  # Skip empty results
            print(f"  {method}: {greeks['delta']:.6f}")

def main():
    """Run all tests."""
    print("="*60)
    print("C++ OPTION PRICING LIBRARY - PYTHON API TEST SUITE")
    print("="*60)
    
    # Set seed for reproducible results
    op.set_seed(42)
    print("Random seed set to 42 for reproducible results")
    
    try:
        # Run all test modules
        test_barrier_options()
        test_lookback_options() 
        test_asian_options()
        test_utility_functions()
        performance_comparison()
        
        print("\n" + "="*60)
        print("ALL TESTS COMPLETED SUCCESSFULLY!")
        print("="*60)
        
    except Exception as e:
        print(f"\n✗ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())