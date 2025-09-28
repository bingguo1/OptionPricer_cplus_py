#ifndef BARRIER_OPTIONS_HPP
#define BARRIER_OPTIONS_HPP

#include "option_utils.hpp"
#include <string>

namespace BarrierOptions {

enum class BarrierType {
    UP_AND_OUT,
    DOWN_AND_OUT,
    UP_AND_IN,
    DOWN_AND_IN
};

enum class OptionType {
    CALL,
    PUT
};

// Parse barrier type from string
BarrierType parse_barrier_type(const std::string& type_str);

// Parse option type from string
OptionType parse_option_type(const std::string& type_str);

// Monte Carlo pricing for barrier options
class BarrierMonteCarlo {
public:
    BarrierMonteCarlo(double S0, double K, double r, double q, double sigma, double T,
                      double barrier, BarrierType barrier_type, OptionType option_type,
                      double rebate = 0.0, int n_paths = 200000, int n_steps = 64,
                      bool antithetic = true, bool control_variate = true,
                      unsigned int seed = 42);
    
    OptionUtils::OptionResult price();
    
private:
    double S0_, K_, r_, q_, sigma_, T_;
    double barrier_, rebate_;
    BarrierType barrier_type_;
    OptionType option_type_;
    int n_paths_, n_steps_;
    bool antithetic_, control_variate_;
    OptionUtils::RNG rng_;
    
    bool is_barrier_crossed(const std::vector<double>& path) const;
    double calculate_payoff(double S_T, bool barrier_hit) const;
    double calculate_vanilla_payoff(double S_T) const;
    double brownian_bridge_crossing_prob(double S1, double S2, double dt) const;
};

// Closed-form pricing for barrier options
class BarrierClosedForm {
public:
    BarrierClosedForm(double S, double K, double H, double r, double q, double sigma, double T,
                      OptionType option_type, BarrierType barrier_type,
                      double rebate = 0.0);
    
    double price() const;
    
private:
    double S_, K_, H_, r_, q_, sigma_, T_;
    double rebate_;
    OptionType option_type_;
    BarrierType barrier_type_;
    
    double calculate_barrier_price() const;
    double calculate_rebate_value() const;
};

} // namespace BarrierOptions

#endif // BARRIER_OPTIONS_HPP