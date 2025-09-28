#include "lookback_greeks.hpp"

namespace LookbackGreeks {

LookbackGreeksCalculator::LookbackGreeksCalculator(double S0, double r, double q, double sigma, double T,
                                                   LookbackOptions::LookbackKind kind, LookbackOptions::OptionType option_type,
                                                   double K, int n_paths, int n_steps, unsigned int seed)
    : S0_(S0), r_(r), q_(q), sigma_(sigma), T_(T), K_(K),
      kind_(kind), option_type_(option_type),
      n_paths_(n_paths), n_steps_(n_steps), seed_(seed) {}

OptionUtils::GreeksResult LookbackGreeksCalculator::pathwise_greeks() {
    OptionUtils::RNG rng(seed_);
    
    std::vector<double> payoffs;
    std::vector<double> deltas;
    
    payoffs.reserve(n_paths_);
    deltas.reserve(n_paths_);
    
    for (int path = 0; path < n_paths_; ++path) {
        std::vector<double> randoms = rng.normal_vector(n_steps_);
        std::vector<double> S_path = simulate_path(randoms);
        
        // Calculate extrema
        double S_max = *std::max_element(S_path.begin(), S_path.end());
        double S_min = *std::min_element(S_path.begin(), S_path.end());
        double S_T = S_path.back();
        
        // Calculate payoff
        double payoff = 0.0;
        if (kind_ == LookbackOptions::LookbackKind::FLOATING) {
            if (option_type_ == LookbackOptions::OptionType::CALL) {
                payoff = S_T - S_min;
            } else {
                payoff = S_max - S_T;
            }
        } else { // FIXED
            if (option_type_ == LookbackOptions::OptionType::CALL) {
                payoff = std::max(S_max - K_, 0.0);
            } else {
                payoff = std::max(K_ - S_min, 0.0);
            }
        }
        
        payoffs.push_back(payoff);
        
        // Pathwise delta
        double delta = calculate_pathwise_delta(S_path, S_T, S_max, S_min);
        deltas.push_back(delta);
    }
    
    double discount = std::exp(-r_ * T_);
    double price = OptionUtils::mean(payoffs) * discount;
    double delta = OptionUtils::mean(deltas) * discount;
    
    // Other Greeks using finite differences
    double eps = 0.01;
    double price_up = price_with_parameters(S0_ + eps, sigma_, r_, T_);
    double price_down = price_with_parameters(S0_ - eps, sigma_, r_, T_);
    double gamma = (price_up - 2 * price + price_down) / (eps * eps);
    
    double vega = (price_with_parameters(S0_, sigma_ + 0.01, r_, T_) - 
                   price_with_parameters(S0_, sigma_ - 0.01, r_, T_)) / 0.02;
    
    double theta = (price_with_parameters(S0_, sigma_, r_, T_ - 0.001) - price) / 0.001;
    
    double rho = (price_with_parameters(S0_, sigma_, r_ + 0.01, T_) - 
                  price_with_parameters(S0_, sigma_, r_ - 0.01, T_)) / 0.02;
    
    return OptionUtils::GreeksResult(price, delta, gamma, vega, theta, rho);
}

OptionUtils::GreeksResult LookbackGreeksCalculator::likelihood_ratio_greeks() {
    OptionUtils::RNG rng(seed_);
    
    std::vector<double> payoffs;
    std::vector<double> delta_weights;
    std::vector<double> vega_weights;
    std::vector<double> rho_weights;
    std::vector<double> theta_weights;
    
    payoffs.reserve(n_paths_);
    delta_weights.reserve(n_paths_);
    vega_weights.reserve(n_paths_);
    rho_weights.reserve(n_paths_);
    theta_weights.reserve(n_paths_);
    
    for (int path = 0; path < n_paths_; ++path) {
        std::vector<double> randoms = rng.normal_vector(n_steps_);
        std::vector<double> S_path = simulate_path(randoms);
        
        // Calculate extrema and payoff
        double S_max = *std::max_element(S_path.begin(), S_path.end());
        double S_min = *std::min_element(S_path.begin(), S_path.end());
        double S_T = S_path.back();
        
        double payoff = 0.0;
        if (kind_ == LookbackOptions::LookbackKind::FLOATING) {
            if (option_type_ == LookbackOptions::OptionType::CALL) {
                payoff = S_T - S_min;
            } else {
                payoff = S_max - S_T;
            }
        } else { // FIXED
            if (option_type_ == LookbackOptions::OptionType::CALL) {
                payoff = std::max(S_max - K_, 0.0);
            } else {
                payoff = std::max(K_ - S_min, 0.0);
            }
        }
        
        payoffs.push_back(payoff);
        
        // Likelihood ratio weights
        delta_weights.push_back(calculate_lr_weight_delta(randoms));
        vega_weights.push_back(calculate_lr_weight_vega(randoms));
        rho_weights.push_back(calculate_lr_weight_rho(randoms));
        theta_weights.push_back(calculate_lr_weight_theta(randoms));
    }
    
    double discount = std::exp(-r_ * T_);
    double price = OptionUtils::mean(payoffs) * discount;
    
    // Calculate weighted averages
    double delta_sum = 0.0, vega_sum = 0.0, rho_sum = 0.0, theta_sum = 0.0;
    for (size_t i = 0; i < payoffs.size(); ++i) {
        delta_sum += payoffs[i] * delta_weights[i];
        vega_sum += payoffs[i] * vega_weights[i];
        rho_sum += payoffs[i] * rho_weights[i];
        theta_sum += payoffs[i] * theta_weights[i];
    }
    
    double delta = (delta_sum / n_paths_) * discount;
    double vega = (vega_sum / n_paths_) * discount;
    double rho = (rho_sum / n_paths_) * discount;
    double theta = (theta_sum / n_paths_) * discount - r_ * price;
    
    double gamma = 0.0; // Simplified
    
    return OptionUtils::GreeksResult(price, delta, gamma, vega, theta, rho);
}

OptionUtils::GreeksResult LookbackGreeksCalculator::finite_difference_greeks() {
    double base_price = price_with_parameters(S0_, sigma_, r_, T_);
    
    // Delta
    double eps_S = 0.01 * S0_;
    double price_up_S = price_with_parameters(S0_ + eps_S, sigma_, r_, T_);
    double price_down_S = price_with_parameters(S0_ - eps_S, sigma_, r_, T_);
    double delta = (price_up_S - price_down_S) / (2.0 * eps_S);
    
    // Gamma
    double gamma = (price_up_S - 2.0 * base_price + price_down_S) / (eps_S * eps_S);
    
    // Vega
    double eps_sigma = 0.01;
    double price_up_sigma = price_with_parameters(S0_, sigma_ + eps_sigma, r_, T_);
    double price_down_sigma = price_with_parameters(S0_, sigma_ - eps_sigma, r_, T_);
    double vega = (price_up_sigma - price_down_sigma) / (2.0 * eps_sigma);
    
    // Theta
    double eps_T = 0.001;
    double price_down_T = price_with_parameters(S0_, sigma_, r_, T_ - eps_T);
    double theta = (price_down_T - base_price) / eps_T;
    
    // Rho
    double eps_r = 0.01;
    double price_up_r = price_with_parameters(S0_, sigma_, r_ + eps_r, T_);
    double price_down_r = price_with_parameters(S0_, sigma_, r_ - eps_r, T_);
    double rho = (price_up_r - price_down_r) / (2.0 * eps_r);
    
    return OptionUtils::GreeksResult(base_price, delta, gamma, vega, theta, rho);
}

LookbackGreeksCalculator::AllGreeksResult LookbackGreeksCalculator::calculate_all_greeks() {
    AllGreeksResult result;
    result.pathwise = pathwise_greeks();
    result.likelihood_ratio = likelihood_ratio_greeks();
    result.finite_difference = finite_difference_greeks();
    return result;
}

// Helper methods
double LookbackGreeksCalculator::price_with_parameters(double S0, double sigma, double r, double T) const {
    LookbackOptions::LookbackMonteCarlo lookback_mc(S0, T, r, sigma, kind_, option_type_,
                                                    K_, n_steps_, n_paths_ / 10, false, seed_);
    return lookback_mc.price().price;
}

std::vector<double> LookbackGreeksCalculator::simulate_path(const std::vector<double>& randoms) const {
    std::vector<double> S_path(n_steps_ + 1);
    S_path[0] = S0_;
    
    double dt = T_ / n_steps_;
    double drift = (r_ - 0.5 * sigma_ * sigma_) * dt;
    double diffusion = sigma_ * std::sqrt(dt);
    
    for (int step = 0; step < n_steps_; ++step) {
        S_path[step + 1] = S_path[step] * std::exp(drift + diffusion * randoms[step]);
    }
    
    return S_path;
}

double LookbackGreeksCalculator::calculate_pathwise_delta(const std::vector<double>& path, double S_T, 
                                                         double S_max, double S_min) const {
    // Simplified pathwise delta calculation
    if (kind_ == LookbackOptions::LookbackKind::FLOATING) {
        if (option_type_ == LookbackOptions::OptionType::CALL) {
            // payoff = S_T - S_min
            // Find which element is the minimum
            auto min_it = std::min_element(path.begin(), path.end());
            if (min_it == path.begin()) { // S0 is minimum
                return (S_T / S0_) - 1.0;
            } else {
                return (S_T / S0_) - (S_min / S0_);
            }
        } else { // put
            // payoff = S_max - S_T
            auto max_it = std::max_element(path.begin(), path.end());
            if (max_it == path.begin()) { // S0 is maximum
                return 1.0 - (S_T / S0_);
            } else {
                return (S_max / S0_) - (S_T / S0_);
            }
        }
    } else { // FIXED
        if (option_type_ == LookbackOptions::OptionType::CALL) {
            if (S_max > K_) {
                auto max_it = std::max_element(path.begin(), path.end());
                if (max_it == path.begin()) {
                    return 1.0;
                } else {
                    return S_max / S0_;
                }
            }
        } else { // put
            if (S_min < K_) {
                auto min_it = std::min_element(path.begin(), path.end());
                if (min_it == path.begin()) {
                    return -1.0;
                } else {
                    return -S_min / S0_;
                }
            }
        }
    }
    return 0.0;
}

double LookbackGreeksCalculator::calculate_lr_weight_delta(const std::vector<double>& randoms) const {
    double W_sum = std::accumulate(randoms.begin(), randoms.end(), 0.0);
    return W_sum / (S0_ * sigma_ * std::sqrt(T_));
}

double LookbackGreeksCalculator::calculate_lr_weight_vega(const std::vector<double>& randoms) const {
    double W_sum = std::accumulate(randoms.begin(), randoms.end(), 0.0);
    double W_squared_sum = 0.0;
    for (double w : randoms) W_squared_sum += w * w;
    
    return (W_squared_sum - n_steps_) / sigma_ - W_sum * std::sqrt(T_) / sigma_;
}

double LookbackGreeksCalculator::calculate_lr_weight_rho(const std::vector<double>& randoms) const {
    return T_;
}

double LookbackGreeksCalculator::calculate_lr_weight_theta(const std::vector<double>& randoms) const {
    return 0.0; // Simplified
}

} // namespace LookbackGreeks