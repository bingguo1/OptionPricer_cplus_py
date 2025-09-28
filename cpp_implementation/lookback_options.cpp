#include "lookback_options.hpp"
#include <stdexcept>
#include <algorithm>

namespace LookbackOptions {

LookbackKind parse_lookback_kind(const std::string& kind_str) {
    if (kind_str == "floating") return LookbackKind::FLOATING;
    if (kind_str == "fixed") return LookbackKind::FIXED;
    throw std::invalid_argument("Invalid lookback kind: " + kind_str);
}

OptionType parse_option_type(const std::string& type_str) {
    if (type_str == "call" || type_str == "CALL") return OptionType::CALL;
    if (type_str == "put" || type_str == "PUT") return OptionType::PUT;
    throw std::invalid_argument("Invalid option type: " + type_str);
}

// Monte Carlo Implementation
LookbackMonteCarlo::LookbackMonteCarlo(double S0, double T, double r, double sigma,
                                       LookbackKind kind, OptionType option_type,
                                       double K, int steps, int n_paths,
                                       bool antithetic, unsigned int seed)
    : S0_(S0), T_(T), r_(r), sigma_(sigma), K_(K),
      kind_(kind), option_type_(option_type),
      steps_(steps), n_paths_(n_paths), antithetic_(antithetic),
      rng_(seed) {
    
    if (kind == LookbackKind::FIXED && K <= 0.0) {
        throw std::invalid_argument("Strike price K is required for fixed lookback options");
    }
}

OptionUtils::OptionResult LookbackMonteCarlo::price() {
    double dt = T_ / steps_;
    double drift = (r_ - 0.5 * sigma_ * sigma_) * dt;
    double diffusion = sigma_ * std::sqrt(dt);
    
    std::vector<double> payoffs;
    int total_paths = antithetic_ ? n_paths_ * 2 : n_paths_;
    payoffs.reserve(total_paths);
    
    for (int path = 0; path < n_paths_; ++path) {
        // Generate path
        std::vector<double> S_path(steps_ + 1);
        S_path[0] = S0_;
        
        std::vector<double> randoms = rng_.normal_vector(steps_);
        
        for (int step = 0; step < steps_; ++step) {
            S_path[step + 1] = S_path[step] * std::exp(drift + diffusion * randoms[step]);
        }
        
        // Calculate extrema
        double S_max = *std::max_element(S_path.begin(), S_path.end());
        double S_min = *std::min_element(S_path.begin(), S_path.end());
        double S_T = S_path.back();
        
        double payoff = calculate_payoff(S_T, S_max, S_min);
        payoffs.push_back(payoff);
        
        // Antithetic path
        if (antithetic_) {
            std::vector<double> S_path_anti(steps_ + 1);
            S_path_anti[0] = S0_;
            
            for (int step = 0; step < steps_; ++step) {
                S_path_anti[step + 1] = S_path_anti[step] * std::exp(drift - diffusion * randoms[step]);
            }
            
            double S_max_anti = *std::max_element(S_path_anti.begin(), S_path_anti.end());
            double S_min_anti = *std::min_element(S_path_anti.begin(), S_path_anti.end());
            double S_T_anti = S_path_anti.back();
            
            double payoff_anti = calculate_payoff(S_T_anti, S_max_anti, S_min_anti);
            payoffs.push_back(payoff_anti);
        }
    }
    
    double price = OptionUtils::mean(payoffs) * std::exp(-r_ * T_);
    double std_error = OptionUtils::standard_error(payoffs) * std::exp(-r_ * T_);
    
    return OptionUtils::OptionResult(price, std_error, total_paths);
}

double LookbackMonteCarlo::calculate_payoff(double S_T, double S_max, double S_min) const {
    if (kind_ == LookbackKind::FLOATING) {
        if (option_type_ == OptionType::CALL) {
            return S_T - S_min; // Floating call: S_T - min(S_t)
        } else {
            return S_max - S_T; // Floating put: max(S_t) - S_T
        }
    } else { // FIXED
        if (option_type_ == OptionType::CALL) {
            return std::max(S_max - K_, 0.0); // Fixed call: max(max(S_t) - K, 0)
        } else {
            return std::max(K_ - S_min, 0.0); // Fixed put: max(K - min(S_t), 0)
        }
    }
}

// Closed Form Implementation
LookbackClosedForm::LookbackClosedForm(double S0, double T, double r, double q, double sigma,
                                       LookbackKind kind, OptionType option_type, double K)
    : S0_(S0), T_(T), r_(r), q_(q), sigma_(sigma), K_(K),
      kind_(kind), option_type_(option_type) {}

double LookbackClosedForm::price() const {
    if (kind_ == LookbackKind::FLOATING) {
        if (option_type_ == OptionType::CALL) {
            return floating_call_price();
        } else {
            return floating_put_price();
        }
    } else { // FIXED
        if (option_type_ == OptionType::CALL) {
            return fixed_call_price();
        } else {
            return fixed_put_price();
        }
    }
}

double LookbackClosedForm::floating_call_price() const {
    double sigma2 = sigma_ * sigma_;
    double b = r_ - q_;
    double discount = std::exp(-r_ * T_);
    
    if (std::abs(b) < 1e-10) { // b ≈ 0
        double d1 = -0.5 * sigma_ * std::sqrt(T_);
        double term1 = S0_ * std::exp(-q_ * T_) * OptionUtils::norm_cdf(d1);
        double term2 = S0_ * std::exp(-q_ * T_) * sigma2 * T_ / (2.0 * b) * 
                       (OptionUtils::norm_cdf(d1) - OptionUtils::norm_pdf(d1) / (sigma_ * std::sqrt(T_)));
        return term1 + term2;
    }
    
    double d1 = (b + 0.5 * sigma2) * T_ / (sigma_ * std::sqrt(T_));
    double d2 = d1 - sigma_ * std::sqrt(T_);
    
    double term1 = S0_ * std::exp((b - r_) * T_) * OptionUtils::norm_cdf(d1);
    double term2 = S0_ * std::exp(-r_ * T_) * sigma2 / (2.0 * b) * 
                   (-std::exp(b * T_) * OptionUtils::norm_cdf(d1) + 
                    std::exp(b * T_) * OptionUtils::norm_pdf(d1) / (sigma_ * std::sqrt(T_)));
    
    return term1 + term2;
}

double LookbackClosedForm::floating_put_price() const {
    double sigma2 = sigma_ * sigma_;
    double b = r_ - q_;
    double discount = std::exp(-r_ * T_);
    
    if (std::abs(b) < 1e-10) { // b ≈ 0
        double d1 = 0.5 * sigma_ * std::sqrt(T_);
        double term1 = S0_ * std::exp(-q_ * T_) * OptionUtils::norm_cdf(-d1);
        double term2 = S0_ * std::exp(-q_ * T_) * sigma2 * T_ / (2.0 * b) * 
                       (OptionUtils::norm_cdf(-d1) + OptionUtils::norm_pdf(d1) / (sigma_ * std::sqrt(T_)));
        return term1 + term2;
    }
    
    double d1 = (b + 0.5 * sigma2) * T_ / (sigma_ * std::sqrt(T_));
    double d2 = d1 - sigma_ * std::sqrt(T_);
    
    double term1 = S0_ * std::exp((b - r_) * T_) * OptionUtils::norm_cdf(-d1);
    double term2 = S0_ * std::exp(-r_ * T_) * sigma2 / (2.0 * b) * 
                   (std::exp(b * T_) * OptionUtils::norm_cdf(-d1) + 
                    std::exp(b * T_) * OptionUtils::norm_pdf(d1) / (sigma_ * std::sqrt(T_)));
    
    return term1 + term2;
}

double LookbackClosedForm::fixed_call_price() const {
    double sigma2 = sigma_ * sigma_;
    double b = r_ - q_;
    
    double d1 = (std::log(S0_ / K_) + (b + 0.5 * sigma2) * T_) / (sigma_ * std::sqrt(T_));
    double d2 = d1 - sigma_ * std::sqrt(T_);
    
    double term1 = S0_ * std::exp((b - r_) * T_) * OptionUtils::norm_cdf(d1) - 
                   K_ * std::exp(-r_ * T_) * OptionUtils::norm_cdf(d2);
    
    if (b == 0) {
        double term2 = S0_ * std::exp(-r_ * T_) * sigma2 / (2.0 * b) * 
                       (-std::pow(S0_ / K_, -2.0 * b / sigma2) * OptionUtils::norm_cdf(-d1 + 2.0 * b * std::sqrt(T_) / sigma_) + 
                        OptionUtils::norm_cdf(-d1));
        return term1 + term2;
    }
    
    // Simplified for b != 0 case
    return std::max(term1, 0.0);
}

double LookbackClosedForm::fixed_put_price() const {
    double sigma2 = sigma_ * sigma_;
    double b = r_ - q_;
    
    double d1 = (std::log(S0_ / K_) + (b + 0.5 * sigma2) * T_) / (sigma_ * std::sqrt(T_));
    double d2 = d1 - sigma_ * std::sqrt(T_);
    
    double term1 = K_ * std::exp(-r_ * T_) * OptionUtils::norm_cdf(-d2) - 
                   S0_ * std::exp((b - r_) * T_) * OptionUtils::norm_cdf(-d1);
    
    if (b == 0) {
        double term2 = S0_ * std::exp(-r_ * T_) * sigma2 / (2.0 * b) * 
                       (std::pow(S0_ / K_, -2.0 * b / sigma2) * OptionUtils::norm_cdf(d1 - 2.0 * b * std::sqrt(T_) / sigma_) - 
                        OptionUtils::norm_cdf(d1));
        return term1 + term2;
    }
    
    // Simplified for b != 0 case
    return std::max(term1, 0.0);
}

} // namespace LookbackOptions