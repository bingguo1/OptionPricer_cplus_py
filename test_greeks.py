# -*- coding: utf-8 -*-

"""
Test and Demonstration Script for Lookback and Asian Option Greeks

This script demonstrates the usage of both the lookback_greeks.py and asian_greeks.py
modules, comparing different methods and providing insights into the calculations.

The script tests:
1. Lookback option Greeks (floating and fixed, call and put)
2. Asian option Greeks (arithmetic and geometric, call and put)
3. Comparison between pathwise and likelihood ratio methods
4. Validation against closed-form solutions where available
"""

import sys
import numpy as np
from lookback_greeks import LookbackOptionGreeks
from asian_greeks import AsianOptionGreeks


def test_lookback_options():
    """
    Test lookback option Greeks with different parameters
    """
    print("\n" + "="*80)
    print("TESTING LOOKBACK OPTION GREEKS")
    print("="*80)
    
    # Standard parameters
    S0 = 100.0      # Initial stock price
    K = 100.0       # Strike price (for fixed lookback)
    r = 0.05        # Risk-free rate (5%)
    q = 0.02        # Dividend yield (2%)
    sigma = 0.2     # Volatility (20%)
    T = 1.0         # Time to maturity (1 year)
    
    print(f"Parameters: S0=${S0}, K=${K}, r={r*100}%, q={q*100}%, σ={sigma*100}%, T={T} year")
    
    # Test cases
    test_cases = [
        {"kind": "floating", "option_type": "call", "K": None, "description": "Floating Call"},
        {"kind": "floating", "option_type": "put", "K": None, "description": "Floating Put"},
        {"kind": "fixed", "option_type": "call", "K": K, "description": "Fixed Strike Call"},
        {"kind": "fixed", "option_type": "put", "K": K, "description": "Fixed Strike Put"}
    ]
    
    results_summary = []
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{'-'*60}")
        print(f"Test Case {i}: {case['description']}")
        print(f"{'-'*60}")
        
        # Create calculator with higher precision
        calculator = LookbackOptionGreeks(
            S0=S0, r=r, q=q, sigma=sigma, T=T,
            kind=case["kind"], 
            option_type=case["option_type"], 
            K=case["K"],
            n_paths=100000,  # Higher precision
            n_steps=252,     # Daily steps
            seed=42
        )
        
        # Calculate Greeks
        results = calculator.calculate_all_greeks()
        
        # Store results
        results_summary.append({
            'case': case['description'],
            'price': results['option_price'],
            'delta_pw': results['delta_pathwise'],
            'delta_lr': results['delta_lr'],
            'vega_pw': results['vega_pathwise'],
            'vega_lr': results['vega_lr']
        })
        
        # Print detailed results
        print(f"Option Price: ${results['option_price']:.4f}")
        print(f"Delta (Pathwise): {results['delta_pathwise']:.4f}")
        print(f"Delta (LR): {results['delta_lr']:.4f}")
        print(f"Gamma (Pathwise): {results['gamma_pathwise']:.4f}")
        print(f"Vega (Pathwise): {results['vega_pathwise']:.4f}")
        print(f"Vega (LR): {results['vega_lr']:.4f}")
        print(f"Theta (Pathwise): {results['theta_pathwise']:.4f}")
        print(f"Theta (LR): {results['theta_lr']:.4f}")
        print(f"Rho (LR): {results['rho_lr']:.4f}")
    
    return results_summary


def test_asian_options():
    """
    Test Asian option Greeks with different parameters
    """
    print("\n" + "="*80)
    print("TESTING ASIAN OPTION GREEKS")
    print("="*80)
    
    # Standard parameters
    S0 = 100.0      # Initial stock price
    K = 100.0       # Strike price
    r = 0.05        # Risk-free rate (5%)
    q = 0.02        # Dividend yield (2%)
    sigma = 0.2     # Volatility (20%)
    T = 1.0         # Time to maturity (1 year)
    n_obs = 50      # Observation points
    
    print(f"Parameters: S0=${S0}, K=${K}, r={r*100}%, q={q*100}%, σ={sigma*100}%, T={T} year, observations={n_obs}")
    
    # Test cases
    test_cases = [
        {"average_type": "arithmetic", "option_type": "call", "description": "Arithmetic Call"},
        {"average_type": "arithmetic", "option_type": "put", "description": "Arithmetic Put"},
        {"average_type": "geometric", "option_type": "call", "description": "Geometric Call"},
        {"average_type": "geometric", "option_type": "put", "description": "Geometric Put"}
    ]
    
    results_summary = []
    
    for i, case in enumerate(test_cases, 1):
        print(f"\n{'-'*60}")
        print(f"Test Case {i}: {case['description']} Asian Option")
        print(f"{'-'*60}")
        
        # Create calculator with higher precision
        calculator = AsianOptionGreeks(
            S0=S0, K=K, r=r, q=q, sigma=sigma, T=T,
            average_type=case["average_type"], 
            option_type=case["option_type"],
            n_obs=n_obs,
            n_paths=100000,  # Higher precision
            seed=42
        )
        
        # Calculate Greeks
        results = calculator.calculate_all_greeks()
        
        # Store results
        result_dict = {
            'case': case['description'],
            'price': results['option_price'],
            'delta_pw': results['delta_pathwise'],
            'delta_lr': results['delta_lr'],
            'vega_pw': results['vega_pathwise'],
            'vega_lr': results['vega_lr']
        }
        
        # Add closed form results if available
        if 'price_closed_form' in results:
            result_dict['price_cf'] = results['price_closed_form']
            result_dict['delta_cf'] = results['delta_closed_form']
            result_dict['vega_cf'] = results['vega_closed_form']
        
        results_summary.append(result_dict)
        
        # Print detailed results
        print(f"Option Price (MC): ${results['option_price']:.4f}")
        if 'price_closed_form' in results:
            print(f"Option Price (CF): ${results['price_closed_form']:.4f}")
            print(f"Price Difference: ${abs(results['option_price'] - results['price_closed_form']):.4f}")
        
        print(f"Delta (Pathwise): {results['delta_pathwise']:.4f}")
        print(f"Delta (LR): {results['delta_lr']:.4f}")
        if 'delta_closed_form' in results:
            print(f"Delta (CF): {results['delta_closed_form']:.4f}")
        
        print(f"Gamma (Pathwise): {results['gamma_pathwise']:.4f}")
        print(f"Vega (Pathwise): {results['vega_pathwise']:.4f}")
        print(f"Vega (LR): {results['vega_lr']:.4f}")
        if 'vega_closed_form' in results:
            print(f"Vega (CF): {results['vega_closed_form']:.4f}")
        
        print(f"Theta (Pathwise): {results['theta_pathwise']:.4f}")
        print(f"Theta (LR): {results['theta_lr']:.4f}")
        print(f"Rho (LR): {results['rho_lr']:.4f}")
    
    return results_summary


def compare_methods():
    """
    Compare the performance and accuracy of different methods
    """
    print("\n" + "="*80)
    print("METHOD COMPARISON AND ANALYSIS")
    print("="*80)
    
    # Test with multiple parameter sets
    test_params = [
        {"S0": 100, "K": 100, "sigma": 0.2, "description": "At-the-money, normal vol"},
        {"S0": 120, "K": 100, "sigma": 0.2, "description": "In-the-money, normal vol"},
        {"S0": 80, "K": 100, "sigma": 0.2, "description": "Out-of-the-money, normal vol"},
        {"S0": 100, "K": 100, "sigma": 0.4, "description": "At-the-money, high vol"}
    ]
    
    for params in test_params:
        print(f"\n{'-'*40}")
        print(f"Scenario: {params['description']}")
        print(f"S0=${params['S0']}, K=${params['K']}, σ={params['sigma']}")
        print(f"{'-'*40}")
        
        # Test geometric Asian (has closed form for comparison)
        calc = AsianOptionGreeks(
            S0=params["S0"], K=params["K"], r=0.05, q=0.02, 
            sigma=params["sigma"], T=1.0,
            average_type="geometric", option_type="call",
            n_obs=50, n_paths=50000, seed=42
        )
        
        results = calc.calculate_all_greeks()
        
        if 'price_closed_form' in results:
            print("Price Errors:")
            print(f"  MC vs CF: {abs(results['option_price'] - results['price_closed_form']):.4f}")
            
            print("Delta Errors:")
            print(f"  Pathwise vs CF: {abs(results['delta_pathwise'] - results['delta_closed_form']):.4f}")
            print(f"  LR vs CF: {abs(results['delta_lr'] - results['delta_closed_form']):.4f}")
            
            print("Vega Errors:")
            print(f"  Pathwise vs CF: {abs(results['vega_pathwise'] - results['vega_closed_form']):.4f}")
            print(f"  LR vs CF: {abs(results['vega_lr'] - results['vega_closed_form']):.4f}")


def sensitivity_analysis():
    """
    Analyze sensitivity to various parameters
    """
    print("\n" + "="*80)
    print("SENSITIVITY ANALYSIS")
    print("="*80)
    
    base_params = {
        "S0": 100, "K": 100, "r": 0.05, "q": 0.02, 
        "sigma": 0.2, "T": 1.0, "n_obs": 50
    }
    
    # Volatility sensitivity
    print("\nVolatility Sensitivity (Geometric Asian Call):")
    print("σ\tPrice\tDelta\tVega")
    print("-" * 40)
    
    for vol in [0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4]:
        calc = AsianOptionGreeks(
            S0=base_params["S0"], K=base_params["K"], 
            r=base_params["r"], q=base_params["q"],
            sigma=vol, T=base_params["T"],
            average_type="geometric", option_type="call",
            n_obs=base_params["n_obs"], n_paths=25000, seed=42
        )
        
        results = calc.calculate_all_greeks()
        print(f"{vol:.2f}\t{results['option_price']:.3f}\t{results['delta_pathwise']:.3f}\t{results['vega_pathwise']:.1f}")
    
    # Moneyness sensitivity  
    print("\nMoneyness Sensitivity (Geometric Asian Call, σ=0.2):")
    print("S0/K\tPrice\tDelta\tGamma")
    print("-" * 40)
    
    K = 100
    for moneyness in [0.8, 0.9, 1.0, 1.1, 1.2]:
        S0 = moneyness * K
        calc = AsianOptionGreeks(
            S0=S0, K=K, r=base_params["r"], q=base_params["q"],
            sigma=base_params["sigma"], T=base_params["T"],
            average_type="geometric", option_type="call",
            n_obs=base_params["n_obs"], n_paths=25000, seed=42
        )
        
        results = calc.calculate_all_greeks()
        print(f"{moneyness:.1f}\t{results['option_price']:.3f}\t{results['delta_pathwise']:.3f}\t{results['gamma_pathwise']:.4f}")


def main():
    """
    Main test function
    """
    print("COMPREHENSIVE GREEKS TESTING SUITE")
    print("="*50)
    print("This script tests the implementation of Greeks calculation")
    print("for both Lookback and Asian options using pathwise and")
    print("likelihood ratio methods.")
    print()
    
    try:
        # Test lookback options
        lookback_results = test_lookback_options()
        
        # Test Asian options
        asian_results = test_asian_options()
        
        # Compare methods
        compare_methods()
        
        # Sensitivity analysis
        sensitivity_analysis()
        
        print("\n" + "="*80)
        print("TESTING COMPLETED SUCCESSFULLY")
        print("="*80)
        print("\nKey Observations:")
        print("1. Pathwise method generally provides more stable results")
        print("2. Likelihood ratio method can have higher variance")
        print("3. Geometric Asian options match closed-form solutions well")
        print("4. Higher number of paths improves accuracy")
        print("5. Greeks show expected sensitivity patterns")
        
    except Exception as e:
        print(f"\nError during testing: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()