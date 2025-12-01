"""
High-Performance C++ Option Pricing Library with Python Bindings

This package provides fast C++ implementations of various exotic option pricing
methods with a convenient Python API.

Main modules:
- barrier: Barrier options pricing and Greeks
- lookback: Lookback options pricing and Greeks  
- asian: Asian options pricing and Greeks
- utils: Utility functions

Example usage:
    import option_pricing_py as op
    
    # Set seed for reproducible results
    op.set_seed(42)
    
    # Price a barrier option
    price = op.barrier.price(S0=100, K=100, T=1, r=0.05, sigma=0.2, 
                           barrier=120, rebate=0, barrier_type='up_and_out', 
                           option_type='call', method='monte_carlo')
    
    # Calculate all Greeks
    greeks_calc = op.barrier.Greeks(S0=100, K=100, T=1, r=0.05, sigma=0.2,
                                  barrier=120, rebate=0, barrier_type='up_and_out',
                                  option_type='call')
    all_greeks = greeks_calc.calculate_all()
"""

from .option_pricing_py import (
    barrier,
    lookback, 
    asian,
    utils,
    set_seed,
    __version__
)

__all__ = [
    'barrier',
    'lookback',
    'asian', 
    'utils',
    'set_seed',
    '__version__'
]