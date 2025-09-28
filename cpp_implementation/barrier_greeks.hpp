#ifndef BARRIER_GREEKS_HPP
#define BARRIER_GREEKS_HPP

#include "option_utils.hpp"
#include "barrier_options.hpp"

namespace BarrierGreeks {

// Greeks calculation for barrier options using multiple methods
class BarrierGreeksCalculator {
public:
    BarrierGreeksCalculator(double S0, double K, double H, double r, double q, double sigma, double T,
                            BarrierOptions::BarrierType barrier_type, BarrierOptions::OptionType option_type,
                            double rebate = 0.0, int n_paths = 100000, int n_steps = 252, 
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
    double S0_, K_, H_, r_, q_, sigma_, T_;
    double rebate_;
    BarrierOptions::BarrierType barrier_type_;
    BarrierOptions::OptionType option_type_;
    int n_paths_, n_steps_;
    unsigned int seed_;
    
    // Helper methods
    double price_with_parameters(double S0, double sigma, double r, double T) const;
    std::vector<double> simulate_path(const std::vector<double>& randoms) const;
    double calculate_pathwise_delta(const std::vector<double>& path, const std::vector<double>& randoms, 
                                    double payoff, bool barrier_hit) const;
    double calculate_lr_weight_delta(const std::vector<double>& randoms) const;
    double calculate_lr_weight_vega(const std::vector<double>& randoms) const;
    double calculate_lr_weight_rho(const std::vector<double>& randoms) const;
    double calculate_lr_weight_theta(const std::vector<double>& randoms) const;
};

} // namespace BarrierGreeks

#endif // BARRIER_GREEKS_HPP