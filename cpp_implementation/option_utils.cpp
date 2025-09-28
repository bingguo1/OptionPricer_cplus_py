#include "option_utils.hpp"

namespace OptionUtils {

double bs_price(double S0, double K, double r, double q, double sigma, double T, bool is_call) {
    if (T <= 0 || sigma <= 0) {
        // Immediate expiry or zero volatility: intrinsic value discounted
        double forward = S0 * std::exp((r - q) * T);
        double discount = std::exp(-r * T);
        if (is_call) {
            return discount * std::max(forward - K, 0.0);
        } else {
            return discount * std::max(K - forward, 0.0);
        }
    }
    
    double vsqrt = sigma * std::sqrt(T);
    double d1 = (std::log(S0 / K) + (r - q + 0.5 * sigma * sigma) * T) / vsqrt;
    double d2 = d1 - vsqrt;
    
    double discount = std::exp(-r * T);
    double forward_discount = S0 * std::exp(-q * T);
    
    if (is_call) {
        return forward_discount * norm_cdf(d1) - discount * K * norm_cdf(d2);
    } else {
        return discount * K * norm_cdf(-d2) - forward_discount * norm_cdf(-d1);
    }
}

} // namespace OptionUtils