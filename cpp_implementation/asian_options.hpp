#ifndef ASIAN_OPTIONS_HPP
#define ASIAN_OPTIONS_HPP

#include "option_utils.hpp"
#include <string>

namespace AsianOptions {

enum class AverageType {
    ARITHMETIC,
    GEOMETRIC
};

enum class OptionType {
    CALL,
    PUT
};

// Parse average type from string
AverageType parse_average_type(const std::string& type_str);

// Parse option type from string
OptionType parse_option_type(const std::string& type_str);

// Monte Carlo pricing for Asian options
class AsianMonteCarlo {
public:
    AsianMonteCarlo(double S0, double K, double r, double q, double sigma, double T,
                    AverageType average_type, OptionType option_type,
                    int n_obs = 252, int n_paths = 100000, unsigned int seed = 42);
    
    OptionUtils::OptionResult price();
    
private:
    double S0_, K_, r_, q_, sigma_, T_;
    AverageType average_type_;
    OptionType option_type_;
    int n_obs_, n_paths_;
    OptionUtils::RNG rng_;
    
    double calculate_arithmetic_average(const std::vector<double>& path) const;
    double calculate_geometric_average(const std::vector<double>& path) const;
    double calculate_payoff(double average) const;
};

// Closed-form pricing for geometric Asian options
class AsianClosedForm {
public:
    AsianClosedForm(double S0, double K, double r, double q, double sigma, double T,
                    OptionType option_type, int n_obs = 252);
    
    double price() const;
    
    // Greeks for geometric Asian options
    double delta() const;
    double gamma() const;
    double vega() const;
    double theta() const;
    double rho() const;
    
private:
    double S0_, K_, r_, q_, sigma_, T_;
    OptionType option_type_;
    int n_obs_;
    
    double adjusted_volatility() const;
    double adjusted_drift() const;
    double calculate_d1() const;
    double calculate_d2() const;
};

} // namespace AsianOptions

#endif // ASIAN_OPTIONS_HPP