# lookback_closed_form_q.py
import math
from math import log, sqrt, exp
from typing import Literal

def N(x: float) -> float:
    # Standard normal CDF via erf
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

def _d1(S: float, H: float, b: float, sigma: float, T: float) -> float:
    return (log(S / H) + (b + 0.5 * sigma**2) * T) / (sigma * sqrt(T))

# ---------------------------
# Floating-strike (continuous, general q via b=r−q)
# ---------------------------
def floating_lookback_call(S: float, m: float, r: float, q: float, sigma: float, T: float) -> float:
    """
    Floating-strike lookback CALL (continuous monitoring, cost-of-carry b=r−q).
    Payoff: S_T − m_T ; input m is the running min observed so far (use m=S if none).
    """
    if T <= 0:
        return max(S - m, 0.0)
    b   = r - q
    srt = sigma * sqrt(T)
    d   = _d1(S, m, b, sigma, T)  ### a in Haug's book
    b_eps = 1e-12 if abs(b) < 1e-12 else b
    power = (S / m) ** (-2.0 * b / (sigma**2))

    term1 = S * exp(-q * T) * N(d)
    term2 = m * exp(-r * T) * N(d - srt)
    term3 = (sigma**2 / (2.0 * b_eps)) * S * exp(-r * T) * (power * N(-d + 2.0 * b / sigma * sqrt(T)) - exp(b*T)*N(-d))
    return term1 - term2 + term3

def floating_lookback_put(S: float, M: float, r: float, q: float, sigma: float, T: float) -> float:
    """
    Floating-strike lookback PUT (continuous monitoring, b=r−q).
    Payoff: M_T − S_T ; input M is the running max observed so far (use M=S if none).
    """
    if T <= 0:
        return max(M - S, 0.0)
    b   = r - q
    srt = sigma * sqrt(T)
    d   = _d1(S, M, b, sigma, T)
    b_eps = 1e-12 if abs(b) < 1e-12 else b
    power = (S / M) ** (-2.0 * b / (sigma**2))

    term1 = -S * exp(-q * T) * N(-d)
    term2 =  M * exp(-r * T) * N(-d + srt)
    term3 =  (sigma**2 / (2.0 * b_eps)) * S * exp(-q * T) * (N(d) - power * N(d - 2.0 * b / sigma * sqrt(T)))
    return term1 + term2 + term3

# ---------------------------
# Fixed-strike (continuous, general q via b=r−q)
# ---------------------------
def _H(S: float, K: float, r: float, q: float, sigma: float, T: float) -> float:
    """
    H(S,T;K) = e^{-rT} E[(M_T - K)^+], b=r−q generalization.
    """
    if T <= 0:
        return max(S - K, 0.0)
    b   = r - q
    srt = sigma * sqrt(T)
    d   = _d1(S, K, b, sigma, T)
    b_eps = 1e-12 if abs(b) < 1e-12 else b
    power = (S / K) ** (-2.0 * b / (sigma**2))

    term1 = S * exp(-q * T) * N(d)
    term2 = K * exp(-r * T) * N(d - srt)
    term3 = (sigma**2 / (2.0 * b_eps)) * S * exp(-q * T) * (N(d) - power * N(d - 2.0 * b / sigma * sqrt(T)))
    return term1 - term2 + term3

def _h(S: float, K: float, r: float, q: float, sigma: float, T: float) -> float:
    """
    h(S,T;K) = e^{-rT} E[(K - m_T)^+], b=r−q generalization.
    """
    if T <= 0:
        return max(K - S, 0.0)
    b   = r - q
    srt = sigma * sqrt(T)
    d   = _d1(S, K, b, sigma, T)
    b_eps = 1e-12 if abs(b) < 1e-12 else b
    power = (S / K) ** (-2.0 * b / (sigma**2))

    term1 = K * exp(-r * T) * N(-d + srt)
    term2 = S * exp(-q * T) * N(-d)
    term3 = (sigma**2 / (2.0 * b_eps)) * S * exp(-q * T) * (power * N(-d + 2.0 * b / sigma * sqrt(T)) - N(-d))
    return term1 - term2 + term3

def fixed_lookback_call(S: float, M: float, K: float, r: float, q: float, sigma: float, T: float) -> float:
    """
    Fixed-strike lookback CALL (continuous monitoring, b=r−q).
    Payoff: max(M_T − K, 0). Input M is current running max (use M=S if none).
    """
    return exp(-r * T) * max(M - K, 0.0) + _H(S, max(M, K), r, q, sigma, T)

def fixed_lookback_put(S: float, m: float, K: float, r: float, q: float, sigma: float, T: float) -> float:
    """
    Fixed-strike lookback PUT (continuous monitoring, b=r−q).
    Payoff: max(K − m_T, 0). Input m is current running min (use m=S if none).
    """
    return exp(-r * T) * max(K - m, 0.0) + _h(S, min(m, K), r, q, sigma, T)

if __name__ == "__main__":
    S, r, q, sigma, T = 120.0, 0.1, 0.06, 0.3, 0.5
    m0, M0, K = 100.0, 130.0, 100.0
    print("Floating call (CF,q):", floating_lookback_call(S, m0, r, q, sigma, T))
    print("Floating put  (CF,q):", floating_lookback_put (S, M0, r, q, sigma, T))
    print("Fixed   call (CF,q):", fixed_lookback_call(S, M0, K, r, q, sigma, T))
    print("Fixed   put  (CF,q):", fixed_lookback_put (S, m0, K, r, q, sigma, T))
