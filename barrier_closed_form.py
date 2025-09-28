import numpy as np
from math import erf, sqrt, exp
from scipy.stats import norm

def N(x: float) -> float:
    return 0.5 * (1.0 + erf(x / sqrt(2.0)))

def vanilla_bs(S, K, r, q, sigma, T, call=True):
    vs = sigma * (T ** 0.5)
    d1 = (np.log(S / K) + (r - q + 0.5 * sigma * sigma) * T) / vs
    d2 = d1 - vs
    disc_r = exp(-r * T)
    disc_q = exp(-q * T)
    if call:
        return disc_q * S * N(d1) - disc_r * K * N(d2)
    else:
        return disc_r * K * N(-d2) - disc_q * S * N(-d1)

def barrier_closed_form(
    S: float, K: float, H: float,
    r: float, q: float, sigma: float, T: float,
    option_type: str = "call",
    barrier_type: str = "down-and-out",
    rebate: float = 0.0,
    rebate_timing: str = "at_hit",
) -> float:
    call = option_type.lower().startswith("c")
    up = barrier_type.lower().startswith("up")
    inn = barrier_type.lower().endswith("in")

    phi = 1.0 if call else -1.0
    eta = -1.0 if up else 1.0

    sig = sigma
    vs = sig * (T ** 0.5)
    disc_r = exp(-r * T)
    disc_q = exp(-q * T)

    mu = (r - q - 0.5 * sig * sig) / (sig * sig)
    lam = (mu * mu + 2.0 * r / (sig * sig)) ** 0.5

    lnS_over_K = np.log(S / K)
    lnS_over_H = np.log(S / H)
    lnH_over_S = -lnS_over_H
    lnH2_over_SK = np.log(H * H / (S * K))

    d1 = lnS_over_K / vs + (mu + 1.0) * vs
    d2 = d1 - vs
    h1 = lnS_over_H / vs + (mu + 1.0) * vs
    h2 = h1 - vs
    y1 = lnH2_over_SK / vs + (mu + 1.0) * vs
    y2 = y1 - vs
    y3 = lnH_over_S / vs + (mu + 1.0) * vs
    y4 = y3 - vs
    z  = lnH_over_S / vs + lam * vs

    A = phi * disc_q * S * N(phi * d1) - phi * disc_r * K * N(phi * d2)
    B = phi * disc_q * S * N(phi * h1) - phi * disc_r * K * N(phi * h2)

    pow1 = (H / S) ** (2.0 * (mu + 1.0))
    pow2 = (H / S) ** (2.0 * mu)

    C = phi * disc_q * S * pow1 * N(eta * y1) - phi * disc_r * K * pow2 * N(eta * y2)
    D = phi * disc_q * S * pow1 * N(eta * y3) - phi * disc_r * K * pow2 * N(eta * y4)

    E = rebate * disc_r * (N(eta * h2) - pow2 * N(eta * y4))
    F = rebate * ((H / S) ** (mu + lam) * N(eta * z) + (H / S) ** (mu - lam) * N(eta * z - 2.0 * eta * lam * vs))

    R = F if rebate_timing == "at_hit" else E

    if inn:
        if not up:  # down-and-in
            if call:
                val = (C if K >= H else (A - B + D)) + R
            else:  # put
                val = ((B - C + D) if K >= H else A) + R
        else:  # up-and-in
            if call:
                val = (A if K >= H else (B - C + D)) + R
            else:  # put
                val = ((A - B + D) if K >= H else C) + R
    else:
        if not up:  # down-and-out
            if call:
                val = ((A - C) if K >= H else (B - D)) + R
            else:  # put
                val = ((A - B + C - D) if K >= H else 0.0) + R
        else:  # up-and-out
            if call:
                val = (0.0 if K >= H else (A - B + C - D)) + R
            else:  # put
                val = ((B - D) if K >= H else (A - C)) + R

    return float(val)

if __name__ == "__main__":
    for option_type in ["call", "put"]:
        for sigma in [0.25, 0.3]:
            for barrier in [80, 90, 95]:
                for K in [90, 100, 110]:
                    # q= 0.04
                    q=0
                    price = barrier_closed_form(100, K, barrier, 0.08, q, sigma, 0.5,
                                                option_type=option_type,
                                                barrier_type="down-and-out",
                                                # rebate=3.0,
                                                rebate=0.0,
                                                rebate_timing="at_expiry")
                    print(f"option type: {option_type}, sigma: {sigma}, K:{K}, barrier: {barrier},  Barrier option price: {price:.5f}")
