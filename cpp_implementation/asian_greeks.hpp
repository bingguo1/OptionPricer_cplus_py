#ifndef ASIAN_GREEKS_HPP
#define ASIAN_GREEKS_HPP

#include "option_utils.hpp"
#include "asian_options.hpp"

namespace AsianGreeks {

// Greeks calculation for Asian options using multiple methods
class AsianGreeksCalculator {
public:
    AsianGreeksCalculator(double S0, double K, double r, double q, double sigma, double T,
                          AsianOptions::AverageType average_type, AsianOptions::OptionType option_type,
                          int n_obs = 252, int n_paths = 100000, unsigned int seed = 42);
    
    // Calculate Greeks using pathwise derivative method
    OptionUtils::GreeksResult pathwise_greeks();
    
    // Calculate Greeks using likelihood ratio method
    OptionUtils::GreeksResult likelihood_ratio_greeks();
    
    // Calculate Greeks using finite difference method
    OptionUtils::GreeksResult finite_difference_greeks();
    
    // Calculate closed-form Greeks (geometric Asian only)
    OptionUtils::GreeksResult closed_form_greeks();
    
    // Calculate all Greeks using multiple methods
    struct AllGreeksResult {
        OptionUtils::GreeksResult pathwise;
        OptionUtils::GreeksResult likelihood_ratio;
        OptionUtils::GreeksResult finite_difference;
        OptionUtils::GreeksResult closed_form; // Only for geometric
    };
    
    AllGreeksResult calculate_all_greeks();
    
private:
    double S0_, K_, r_, q_, sigma_, T_;
    AsianOptions::AverageType average_type_;
    AsianOptions::OptionType option_type_;
    int n_obs_, n_paths_;
    unsigned int seed_;
    
    // Helper methods
    double price_with_parameters(double S0, double sigma, double r, double T) const;
    std::vector<double> simulate_path(const std::vector<double>& randoms) const;
    double calculate_arithmetic_average(const std::vector<double>& path) const;
    double calculate_geometric_average(const std::vector<double>& path) const;
    double calculate_pathwise_delta(const std::vector<double>& path, double average) const;
    double calculate_lr_weight_delta(const std::vector<double>& randoms) const;
    double calculate_lr_weight_vega(const std::vector<double>& randoms) const;
    double calculate_lr_weight_rho(const std::vector<double>& randoms) const;
    double calculate_lr_weight_theta(const std::vector<double>& randoms) const;
};

} // namespace AsianGreeks

#endif // ASIAN_GREEKS_HPP