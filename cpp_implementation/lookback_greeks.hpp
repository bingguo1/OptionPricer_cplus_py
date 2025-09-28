#ifndef LOOKBACK_GREEKS_HPP
#define LOOKBACK_GREEKS_HPP

#include "option_utils.hpp"
#include "lookback_options.hpp"

namespace LookbackGreeks {

// Greeks calculation for lookback options using multiple methods
class LookbackGreeksCalculator {
public:
    LookbackGreeksCalculator(double S0, double r, double q, double sigma, double T,
                             LookbackOptions::LookbackKind kind, LookbackOptions::OptionType option_type,
                             double K = 0.0, int n_paths = 100000, int n_steps = 252, 
                             unsigned int seed = 42);
    
    // Calculate Greeks using pathwise derivative method
    OptionUtils::GreeksResult pathwise_greeks();
    
    // Calculate Greeks using likelihood ratio method
    OptionUtils::GreeksResult likelihood_ratio_greeks();
    
    // Calculate Greeks using finite difference method
    OptionUtils::GreeksResult finite_difference_greeks();
    
    // Calculate all Greeks using multiple methods
    struct AllGreeksResult {
        OptionUtils::GreeksResult pathwise;
        OptionUtils::GreeksResult likelihood_ratio;
        OptionUtils::GreeksResult finite_difference;
    };
    
    AllGreeksResult calculate_all_greeks();
    
private:
    double S0_, r_, q_, sigma_, T_, K_;
    LookbackOptions::LookbackKind kind_;
    LookbackOptions::OptionType option_type_;
    int n_paths_, n_steps_;
    unsigned int seed_;
    
    // Helper methods
    double price_with_parameters(double S0, double sigma, double r, double T) const;
    std::vector<double> simulate_path(const std::vector<double>& randoms) const;
    double calculate_pathwise_delta(const std::vector<double>& path, double S_T, 
                                    double S_max, double S_min) const;
    double calculate_lr_weight_delta(const std::vector<double>& randoms) const;
    double calculate_lr_weight_vega(const std::vector<double>& randoms) const;
    double calculate_lr_weight_rho(const std::vector<double>& randoms) const;
    double calculate_lr_weight_theta(const std::vector<double>& randoms) const;
};

} // namespace LookbackGreeks

#endif // LOOKBACK_GREEKS_HPP