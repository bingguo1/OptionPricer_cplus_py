#ifndef LOOKBACK_OPTIONS_HPP
#define LOOKBACK_OPTIONS_HPP

#include "option_utils.hpp"
#include <string>

namespace LookbackOptions {

enum class LookbackKind {
    FLOATING,
    FIXED
};

enum class OptionType {
    CALL,
    PUT
};

// Parse lookback kind from string
LookbackKind parse_lookback_kind(const std::string& kind_str);

// Parse option type from string
OptionType parse_option_type(const std::string& type_str);

// Monte Carlo pricing for lookback options
class LookbackMonteCarlo {
public:
    LookbackMonteCarlo(double S0, double T, double r, double sigma, 
                       LookbackKind kind, OptionType option_type,
                       double K = 0.0, int steps = 252, int n_paths = 200000,
                       bool antithetic = true, unsigned int seed = 42);
    
    OptionUtils::OptionResult price();
    
private:
    double S0_, T_, r_, sigma_, K_;
    LookbackKind kind_;
    OptionType option_type_;
    int steps_, n_paths_;
    bool antithetic_;
    OptionUtils::RNG rng_;
    
    double calculate_payoff(double S_T, double S_max, double S_min) const;
};

// Closed-form pricing for lookback options
class LookbackClosedForm {
public:
    LookbackClosedForm(double S0, double T, double r, double q, double sigma,
                       LookbackKind kind, OptionType option_type, double K = 0.0);
    
    double price() const;
    
private:
    double S0_, T_, r_, q_, sigma_, K_;
    LookbackKind kind_;
    OptionType option_type_;
    
    double floating_call_price() const;
    double floating_put_price() const;
    double fixed_call_price() const;
    double fixed_put_price() const;
};

} // namespace LookbackOptions

#endif // LOOKBACK_OPTIONS_HPP