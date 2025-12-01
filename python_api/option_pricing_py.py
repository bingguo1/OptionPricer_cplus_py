"""
Python API for High-Performance C++ Option Pricing Library

This module provides a Pythonic interface to the underlying C++ option pricing
implementations, offering significant performance improvements while maintaining
ease of use.

Usage:
    import option_pricing_py as op
    
    # Price a barrier option
    price = op.barrier.price(S0=100, K=100, T=1, r=0.05, sigma=0.2, 
                           barrier=120, rebate=0, barrier_type='up_and_out', 
                           option_type='call', method='monte_carlo')
    
    # Calculate Greeks
    greeks_calc = op.barrier.Greeks(S0=100, K=100, T=1, r=0.05, sigma=0.2,
                                  barrier=120, rebate=0, barrier_type='up_and_out',
                                  option_type='call')
    all_greeks = greeks_calc.calculate_all()
"""

import numpy as np
from typing import Dict, Any, Optional, Union
import warnings

try:
    from . import option_pricing_cpp as cpp
except ImportError:
    import option_pricing_cpp as cpp

__version__ = "0.1.0"
__all__ = ['barrier', 'lookback', 'asian', 'utils', 'set_seed']

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def set_seed(seed: int) -> None:
    """Set random seed for reproducible results across all pricing methods."""
    cpp.utils.set_seed(seed)

# ============================================================================
# BARRIER OPTIONS MODULE
# ============================================================================

class BarrierOptions:
    """Barrier options pricing and Greeks calculation."""
    
    # Type mappings for user convenience
    BARRIER_TYPES = {
        'up_and_out': cpp.barrier.BarrierType.UP_AND_OUT,
        'up_and_in': cpp.barrier.BarrierType.UP_AND_IN,
        'down_and_out': cpp.barrier.BarrierType.DOWN_AND_OUT,
        'down_and_in': cpp.barrier.BarrierType.DOWN_AND_IN,
    }
    
    OPTION_TYPES = {
        'call': cpp.barrier.OptionType.CALL,
        'put': cpp.barrier.OptionType.PUT,
    }
    
    @staticmethod
    def price(S0: float, K: float, T: float, r: float, sigma: float,
              barrier: float, rebate: float = 0.0,
              barrier_type: Union[str, 'cpp.barrier.BarrierType'] = 'up_and_out',
              option_type: Union[str, 'cpp.barrier.OptionType'] = 'call',
              method: str = 'monte_carlo',
              num_paths: int = 100000,
              num_steps: int = 252) -> float:
        """
        Price barrier options using Monte Carlo or closed-form methods.
        
        Parameters:
        -----------
        S0 : float
            Initial stock price
        K : float
            Strike price
        T : float
            Time to maturity
        r : float
            Risk-free rate
        sigma : float
            Volatility
        barrier : float
            Barrier level
        rebate : float, optional
            Rebate payment (default: 0.0)
        barrier_type : str or enum
            Type of barrier ('up_and_out', 'up_and_in', 'down_and_out', 'down_and_in')
        option_type : str or enum
            Option type ('call' or 'put')
        method : str
            Pricing method ('monte_carlo' or 'closed_form')
        num_paths : int
            Number of Monte Carlo paths (for MC method)
        num_steps : int
            Number of time steps (for MC method)
            
        Returns:
        --------
        float
            Option price
        """
        # Convert string types to enums
        if isinstance(barrier_type, str):
            barrier_type = BarrierOptions.BARRIER_TYPES[barrier_type.lower()]
        if isinstance(option_type, str):
            option_type = BarrierOptions.OPTION_TYPES[option_type.lower()]
        
        if method.lower() == 'monte_carlo':
            return cpp.barrier.monte_carlo_price(
                S0, K, T, r, sigma, barrier, rebate, barrier_type, option_type,
                num_paths, num_steps)
        elif method.lower() == 'closed_form':
            return cpp.barrier.closed_form_price(
                S0, K, T, r, sigma, barrier, rebate, barrier_type, option_type)
        else:
            raise ValueError(f"Unknown method: {method}")
    
    class Greeks:
        """Barrier options Greeks calculation."""
        
        def __init__(self, S0: float, K: float, T: float, r: float, sigma: float,
                     barrier: float, rebate: float = 0.0,
                     barrier_type: Union[str, 'cpp.barrier.BarrierType'] = 'up_and_out',
                     option_type: Union[str, 'cpp.barrier.OptionType'] = 'call',
                     num_paths: int = 100000):
            
            # Convert string types to enums
            if isinstance(barrier_type, str):
                barrier_type = BarrierOptions.BARRIER_TYPES[barrier_type.lower()]
            if isinstance(option_type, str):
                option_type = BarrierOptions.OPTION_TYPES[option_type.lower()]
            
            self._greeks_calc = cpp.barrier.Greeks(
                S0, K, T, r, sigma, barrier, rebate, barrier_type, option_type, num_paths)
        
        def calculate_all(self) -> Dict[str, Dict[str, float]]:
            """Calculate all Greeks using different methods."""
            return self._greeks_calc.calculate_all_greeks()
        
        def pathwise(self) -> Dict[str, float]:
            """Calculate Greeks using pathwise derivative method."""
            return self._greeks_calc.pathwise_greeks()
        
        def likelihood_ratio(self) -> Dict[str, float]:
            """Calculate Greeks using likelihood ratio method."""
            return self._greeks_calc.likelihood_ratio_greeks()
        
        def finite_difference(self) -> Dict[str, float]:
            """Calculate Greeks using finite difference method."""
            return self._greeks_calc.finite_difference_greeks()

# ============================================================================
# LOOKBACK OPTIONS MODULE  
# ============================================================================

class LookbackOptions:
    """Lookback options pricing and Greeks calculation."""
    
    LOOKBACK_TYPES = {
        'floating_call': cpp.lookback.LookbackType.FLOATING_CALL,
        'floating_put': cpp.lookback.LookbackType.FLOATING_PUT,
        'fixed_call': cpp.lookback.LookbackType.FIXED_CALL,
        'fixed_put': cpp.lookback.LookbackType.FIXED_PUT,
    }
    
    @staticmethod
    def price(S0: float, T: float, r: float, sigma: float,
              lookback_type: Union[str, 'cpp.lookback.LookbackType'] = 'floating_call',
              K: float = 0.0,
              method: str = 'monte_carlo',
              num_paths: int = 100000,
              num_steps: int = 252) -> float:
        """
        Price lookback options using Monte Carlo or closed-form methods.
        
        Parameters:
        -----------
        S0 : float
            Initial stock price
        T : float
            Time to maturity
        r : float
            Risk-free rate
        sigma : float
            Volatility
        lookback_type : str or enum
            Type of lookback option ('floating_call', 'floating_put', 'fixed_call', 'fixed_put')
        K : float
            Strike price (for fixed strike options)
        method : str
            Pricing method ('monte_carlo' or 'closed_form')
        num_paths : int
            Number of Monte Carlo paths
        num_steps : int
            Number of time steps
            
        Returns:
        --------
        float
            Option price
        """
        # Convert string types to enums
        if isinstance(lookback_type, str):
            lookback_type = LookbackOptions.LOOKBACK_TYPES[lookback_type.lower()]
        
        if method.lower() == 'monte_carlo':
            return cpp.lookback.monte_carlo_price(
                S0, T, r, sigma, lookback_type, K, num_paths, num_steps)
        elif method.lower() == 'closed_form':
            return cpp.lookback.closed_form_price(
                S0, T, r, sigma, lookback_type, K)
        else:
            raise ValueError(f"Unknown method: {method}")
    
    class Greeks:
        """Lookback options Greeks calculation."""
        
        def __init__(self, S0: float, T: float, r: float, sigma: float,
                     lookback_type: Union[str, 'cpp.lookback.LookbackType'] = 'floating_call',
                     K: float = 0.0,
                     num_paths: int = 100000):
            
            # Convert string types to enums
            if isinstance(lookback_type, str):
                lookback_type = LookbackOptions.LOOKBACK_TYPES[lookback_type.lower()]
            
            self._greeks_calc = cpp.lookback.Greeks(
                S0, T, r, sigma, lookback_type, K, num_paths)
        
        def calculate_all(self) -> Dict[str, Dict[str, float]]:
            """Calculate all Greeks using different methods."""
            return self._greeks_calc.calculate_all_greeks()
        
        def pathwise(self) -> Dict[str, float]:
            """Calculate Greeks using pathwise derivative method."""
            return self._greeks_calc.pathwise_greeks()
        
        def likelihood_ratio(self) -> Dict[str, float]:
            """Calculate Greeks using likelihood ratio method."""
            return self._greeks_calc.likelihood_ratio_greeks()
    
    class FDM:
        """Lookback options finite difference method pricing."""
        
        def __init__(self, S0: float, T: float, r: float, sigma: float,
                     Nt: int = 500, Nx: int = 500):
            self._fdm = cpp.lookback.FDM(S0, T, r, sigma, Nt, Nx)
        
        def price_floating_put(self) -> float:
            """Price floating-strike lookback put using FDM."""
            return self._fdm.price_floating_put()
        
        def price_floating_call(self) -> float:
            """Price floating-strike lookback call using FDM."""
            return self._fdm.price_floating_call()
        
        def get_solution_grid(self) -> np.ndarray:
            """Get the full solution grid."""
            return np.array(self._fdm.get_solution_grid())
        
        def get_space_grid(self) -> np.ndarray:
            """Get the space grid points."""
            return np.array(self._fdm.get_space_grid())
        
        def get_time_grid(self) -> np.ndarray:
            """Get the time grid points."""
            return np.array(self._fdm.get_time_grid())

# ============================================================================
# ASIAN OPTIONS MODULE
# ============================================================================

class AsianOptions:
    """Asian options pricing and Greeks calculation."""
    
    OPTION_TYPES = {
        'call': cpp.asian.OptionType.CALL,
        'put': cpp.asian.OptionType.PUT,
    }
    
    AVERAGE_TYPES = {
        'arithmetic': cpp.asian.AverageType.ARITHMETIC,
        'geometric': cpp.asian.AverageType.GEOMETRIC,
    }
    
    @staticmethod
    def price(S0: float, K: float, T: float, r: float, sigma: float,
              option_type: Union[str, 'cpp.asian.OptionType'] = 'call',
              average_type: Union[str, 'cpp.asian.AverageType'] = 'arithmetic',
              num_observations: int = 252,
              method: str = 'monte_carlo',
              num_paths: int = 100000) -> float:
        """
        Price Asian options using Monte Carlo or closed-form methods.
        
        Parameters:
        -----------
        S0 : float
            Initial stock price
        K : float
            Strike price
        T : float
            Time to maturity
        r : float
            Risk-free rate
        sigma : float
            Volatility
        option_type : str or enum
            Option type ('call' or 'put')
        average_type : str or enum
            Average type ('arithmetic' or 'geometric')
        num_observations : int
            Number of averaging observations
        method : str
            Pricing method ('monte_carlo' or 'closed_form')
        num_paths : int
            Number of Monte Carlo paths
            
        Returns:
        --------
        float
            Option price
        """
        # Convert string types to enums
        if isinstance(option_type, str):
            option_type = AsianOptions.OPTION_TYPES[option_type.lower()]
        if isinstance(average_type, str):
            average_type = AsianOptions.AVERAGE_TYPES[average_type.lower()]
        
        if method.lower() == 'monte_carlo':
            return cpp.asian.monte_carlo_price(
                S0, K, T, r, sigma, option_type, average_type, num_observations, num_paths)
        elif method.lower() == 'closed_form' and average_type == cpp.asian.AverageType.GEOMETRIC:
            return cpp.asian.closed_form_geometric(
                S0, K, T, r, sigma, option_type, num_observations)
        elif method.lower() == 'closed_form':
            raise ValueError("Closed-form solution only available for geometric average Asian options")
        else:
            raise ValueError(f"Unknown method: {method}")
    
    class Greeks:
        """Asian options Greeks calculation."""
        
        def __init__(self, S0: float, K: float, T: float, r: float, sigma: float,
                     option_type: Union[str, 'cpp.asian.OptionType'] = 'call',
                     average_type: Union[str, 'cpp.asian.AverageType'] = 'arithmetic',
                     num_observations: int = 252,
                     num_paths: int = 100000):
            
            # Convert string types to enums
            if isinstance(option_type, str):
                option_type = AsianOptions.OPTION_TYPES[option_type.lower()]
            if isinstance(average_type, str):
                average_type = AsianOptions.AVERAGE_TYPES[average_type.lower()]
            
            self._greeks_calc = cpp.asian.Greeks(
                S0, K, T, r, sigma, option_type, average_type, num_observations, num_paths)
        
        def calculate_all(self) -> Dict[str, Dict[str, float]]:
            """Calculate all Greeks using different methods."""
            return self._greeks_calc.calculate_all_greeks()
        
        def pathwise(self) -> Dict[str, float]:
            """Calculate Greeks using pathwise derivative method."""
            return self._greeks_calc.pathwise_greeks()
        
        def likelihood_ratio(self) -> Dict[str, float]:
            """Calculate Greeks using likelihood ratio method."""
            return self._greeks_calc.likelihood_ratio_greeks()
        
        def closed_form(self) -> Dict[str, float]:
            """Calculate Greeks using closed-form method (geometric only)."""
            return self._greeks_calc.closed_form_greeks()

# ============================================================================
# UTILITIES MODULE
# ============================================================================

class Utils:
    """Utility functions for option pricing."""
    
    @staticmethod
    def black_scholes_call(S: float, K: float, T: float, r: float, sigma: float) -> float:
        """Black-Scholes call option price."""
        return cpp.utils.black_scholes_call(S, K, T, r, sigma)
    
    @staticmethod
    def black_scholes_put(S: float, K: float, T: float, r: float, sigma: float) -> float:
        """Black-Scholes put option price."""
        return cpp.utils.black_scholes_put(S, K, T, r, sigma)
    
    @staticmethod
    def normal_cdf(x: float) -> float:
        """Cumulative distribution function of standard normal distribution."""
        return cpp.utils.normal_cdf(x)
    
    @staticmethod
    def normal_pdf(x: float) -> float:
        """Probability density function of standard normal distribution."""
        return cpp.utils.normal_pdf(x)

# ============================================================================
# MODULE EXPORTS
# ============================================================================

# Create module instances for easy access
barrier = BarrierOptions()
lookback = LookbackOptions()
asian = AsianOptions()
utils = Utils()