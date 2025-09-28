#include "asian_options.hpp"
#include <stdexcept>
#include <numeric>
#include <cmath>

namespace AsianOptions {

AverageType parse_average_type(const std::string& type_str) {
    if (type_str == "arithmetic") return AverageType::ARITHMETIC;
    if (type_str == "geometric") return AverageType::GEOMETRIC;
    throw std::invalid_argument("Invalid average type: " + type_str);
}

OptionType parse_option_type(const std::string& type_str) {
    if (type_str == "call" || type_str == "CALL") return OptionType::CALL;
    if (type_str == "put" || type_str == "PUT") return OptionType::PUT;
    throw std::invalid_argument("Invalid option type: " + type_str);
}

// Monte Carlo Implementation
AsianMonteCarlo::AsianMonteCarlo(double S0, double K, double r, double q, double sigma, double T,
                                 AverageType average_type, OptionType option_type,
                                 int n_obs, int n_paths, unsigned int seed)
    : S0_(S0), K_(K), r_(r), q_(q), sigma_(sigma), T_(T),
      average_type_(average_type), option_type_(option_type),
      n_obs_(n_obs), n_paths_(n_paths), rng_(seed) {}

OptionUtils::OptionResult AsianMonteCarlo::price() {
    double dt = T_ / n_obs_;
    double drift = (r_ - q_ - 0.5 * sigma_ * sigma_) * dt;
    double diffusion = sigma_ * std::sqrt(dt);
    
    std::vector<double> payoffs;
    payoffs.reserve(n_paths_);
    
    for (int path = 0; path < n_paths_; ++path) {
        // Generate path including initial price
        std::vector<double> S_path(n_obs_ + 1);
        S_path[0] = S0_;
        
        std::vector<double> randoms = rng_.normal_vector(n_obs_);
        
        for (int step = 0; step < n_obs_; ++step) {
            S_path[step + 1] = S_path[step] * std::exp(drift + diffusion * randoms[step]);
        }
        
        // Calculate average
        double average;
        if (average_type_ == AverageType::ARITHMETIC) {
            average = calculate_arithmetic_average(S_path);
        } else {
            average = calculate_geometric_average(S_path);
        }
        
        double payoff = calculate_payoff(average);
        payoffs.push_back(payoff);
    }
    
    double price = OptionUtils::mean(payoffs) * std::exp(-r_ * T_);
    double std_error = OptionUtils::standard_error(payoffs) * std::exp(-r_ * T_);
    
    return OptionUtils::OptionResult(price, std_error, n_paths_);
}

double AsianMonteCarlo::calculate_arithmetic_average(const std::vector<double>& path) const {
    return std::accumulate(path.begin(), path.end(), 0.0) / path.size();
}

double AsianMonteCarlo::calculate_geometric_average(const std::vector<double>& path) const {
    double log_sum = 0.0;
    for (double price : path) {
        log_sum += std::log(price);
    }
    return std::exp(log_sum / path.size());
}

double AsianMonteCarlo::calculate_payoff(double average) const {
    if (option_type_ == OptionType::CALL) {
        return std::max(average - K_, 0.0);
    } else {
        return std::max(K_ - average, 0.0);
    }
}

// Closed Form Implementation
AsianClosedForm::AsianClosedForm(double S0, double K, double r, double q, double sigma, double T,
                                 OptionType option_type, int n_obs)
    : S0_(S0), K_(K), r_(r), q_(q), sigma_(sigma), T_(T),
      option_type_(option_type), n_obs_(n_obs) {}

double AsianClosedForm::price() const {
    double sigma_adj = adjusted_volatility();
    double mu_adj = adjusted_drift();
    
    double d1 = calculate_d1();
    double d2 = calculate_d2();
    
    double discount = std::exp(-r_ * T_);
    double forward = S0_ * std::exp((mu_adj - 0.5 * sigma_adj * sigma_adj) * T_);
    
    if (option_type_ == OptionType::CALL) {
        return discount * (forward * OptionUtils::norm_cdf(d1) - K_ * OptionUtils::norm_cdf(d2));
    } else {
        return discount * (K_ * OptionUtils::norm_cdf(-d2) - forward * OptionUtils::norm_cdf(-d1));
    }
}

double AsianClosedForm::delta() const {
    double sigma_adj = adjusted_volatility();
    double mu_adj = adjusted_drift();
    double d1 = calculate_d1();
    
    double discount = std::exp(-r_ * T_);
    double exp_term = std::exp((mu_adj - 0.5 * sigma_adj * sigma_adj) * T_);
    
    if (option_type_ == OptionType::CALL) {
        return discount * exp_term * OptionUtils::norm_cdf(d1);
    } else {
        return -discount * exp_term * OptionUtils::norm_cdf(-d1);
    }
}

double AsianClosedForm::gamma() const {
    double sigma_adj = adjusted_volatility();
    double mu_adj = adjusted_drift();
    double d1 = calculate_d1();
    
    double discount = std::exp(-r_ * T_);
    double exp_term = std::exp((mu_adj - 0.5 * sigma_adj * sigma_adj) * T_);
    
    return discount * exp_term * OptionUtils::norm_pdf(d1) / (S0_ * sigma_adj * std::sqrt(T_));
}

double AsianClosedForm::vega() const {
    double sigma_adj = adjusted_volatility();
    double mu_adj = adjusted_drift();
    double d1 = calculate_d1();
    
    double discount = std::exp(-r_ * T_);
    double forward = S0_ * std::exp((mu_adj - 0.5 * sigma_adj * sigma_adj) * T_);
    
    // Vega with respect to the original volatility (chain rule applied)
    double vega_sigma_adj = discount * forward * OptionUtils::norm_pdf(d1) * std::sqrt(T_);
    double d_sigma_adj_d_sigma = sigma_adj / sigma_; // Derivative of adjusted vol w.r.t. original vol
    
    return vega_sigma_adj * d_sigma_adj_d_sigma;
}

double AsianClosedForm::theta() const {
    double sigma_adj = adjusted_volatility();
    double mu_adj = adjusted_drift();
    double d1 = calculate_d1();
    double d2 = calculate_d2();
    
    double discount = std::exp(-r_ * T_);
    double forward = S0_ * std::exp((mu_adj - 0.5 * sigma_adj * sigma_adj) * T_);
    
    double term1 = -discount * forward * OptionUtils::norm_pdf(d1) * sigma_adj / (2.0 * std::sqrt(T_));
    double term2 = -r_ * price(); // From discounting
    
    if (option_type_ == OptionType::CALL) {
        double term3 = (mu_adj - 0.5 * sigma_adj * sigma_adj) * discount * forward * OptionUtils::norm_cdf(d1);
        return term1 + term2 + term3;
    } else {
        double term3 = (mu_adj - 0.5 * sigma_adj * sigma_adj) * discount * forward * OptionUtils::norm_cdf(-d1);
        return term1 + term2 + term3;
    }
}

double AsianClosedForm::rho() const {
    double sigma_adj = adjusted_volatility();
    double mu_adj = adjusted_drift();
    double d1 = calculate_d1();
    double d2 = calculate_d2();
    
    double discount = std::exp(-r_ * T_);
    double forward = S0_ * std::exp((mu_adj - 0.5 * sigma_adj * sigma_adj) * T_);
    
    if (option_type_ == OptionType::CALL) {
        return discount * T_ * (K_ * OptionUtils::norm_cdf(d2) + forward * OptionUtils::norm_cdf(d1));
    } else {
        return discount * T_ * (K_ * OptionUtils::norm_cdf(-d2) + forward * OptionUtils::norm_cdf(-d1));
    }
}

double AsianClosedForm::adjusted_volatility() const {
    // For discrete geometric Asian with n+1 observations (including initial)
    int n = n_obs_ + 1;
    return sigma_ * std::sqrt((2.0 * n - 1.0) / (6.0 * n));
}

double AsianClosedForm::adjusted_drift() const {
    double sigma_adj = adjusted_volatility();
    return (r_ - q_ - 0.5 * sigma_ * sigma_) + 0.5 * sigma_adj * sigma_adj;
}

double AsianClosedForm::calculate_d1() const {
    double sigma_adj = adjusted_volatility();
    double mu_adj = adjusted_drift();
    return (std::log(S0_ / K_) + mu_adj * T_) / (sigma_adj * std::sqrt(T_));
}

double AsianClosedForm::calculate_d2() const {
    double sigma_adj = adjusted_volatility();
    return calculate_d1() - sigma_adj * std::sqrt(T_);
}

} // namespace AsianOptions