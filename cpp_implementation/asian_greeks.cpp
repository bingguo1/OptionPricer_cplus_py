#include "asian_greeks.hpp"

namespace AsianGreeks {

AsianGreeksCalculator::AsianGreeksCalculator(double S0, double K, double r, double q, double sigma, double T,
                                             AsianOptions::AverageType average_type, AsianOptions::OptionType option_type,
                                             int n_obs, int n_paths, unsigned int seed)
    : S0_(S0), K_(K), r_(r), q_(q), sigma_(sigma), T_(T),
      average_type_(average_type), option_type_(option_type),
      n_obs_(n_obs), n_paths_(n_paths), seed_(seed) {}

OptionUtils::GreeksResult AsianGreeksCalculator::pathwise_greeks() {
    OptionUtils::RNG rng(seed_);
    
    std::vector<double> payoffs;
    std::vector<double> deltas;
    
    payoffs.reserve(n_paths_);
    deltas.reserve(n_paths_);
    
    for (int path = 0; path < n_paths_; ++path) {
        std::vector<double> randoms = rng.normal_vector(n_obs_);
        std::vector<double> S_path = simulate_path(randoms);
        
        // Calculate average
        double average;
        if (average_type_ == AsianOptions::AverageType::ARITHMETIC) {
            average = calculate_arithmetic_average(S_path);
        } else {
            average = calculate_geometric_average(S_path);
        }
        
        // Calculate payoff
        double payoff;
        if (option_type_ == AsianOptions::OptionType::CALL) {
            payoff = std::max(average - K_, 0.0);
        } else {
            payoff = std::max(K_ - average, 0.0);
        }
        
        payoffs.push_back(payoff);
        
        // Pathwise delta
        double delta = calculate_pathwise_delta(S_path, average);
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

OptionUtils::GreeksResult AsianGreeksCalculator::likelihood_ratio_greeks() {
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
        std::vector<double> randoms = rng.normal_vector(n_obs_);
        std::vector<double> S_path = simulate_path(randoms);
        
        // Calculate average and payoff
        double average;
        if (average_type_ == AsianOptions::AverageType::ARITHMETIC) {
            average = calculate_arithmetic_average(S_path);
        } else {
            average = calculate_geometric_average(S_path);
        }
        
        double payoff;
        if (option_type_ == AsianOptions::OptionType::CALL) {
            payoff = std::max(average - K_, 0.0);
        } else {
            payoff = std::max(K_ - average, 0.0);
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

OptionUtils::GreeksResult AsianGreeksCalculator::finite_difference_greeks() {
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

OptionUtils::GreeksResult AsianGreeksCalculator::closed_form_greeks() {
    // Only available for geometric Asian options
    if (average_type_ != AsianOptions::AverageType::GEOMETRIC) {
        return OptionUtils::GreeksResult();
    }
    
    AsianOptions::AsianClosedForm asian_cf(S0_, K_, r_, q_, sigma_, T_, option_type_, n_obs_);
    
    double price = asian_cf.price();
    double delta = asian_cf.delta();
    double gamma = asian_cf.gamma();
    double vega = asian_cf.vega();
    double theta = asian_cf.theta();
    double rho = asian_cf.rho();
    
    return OptionUtils::GreeksResult(price, delta, gamma, vega, theta, rho);
}

AsianGreeksCalculator::AllGreeksResult AsianGreeksCalculator::calculate_all_greeks() {
    AllGreeksResult result;
    result.pathwise = pathwise_greeks();
    result.likelihood_ratio = likelihood_ratio_greeks();
    result.finite_difference = finite_difference_greeks();
    
    // Closed form only for geometric
    if (average_type_ == AsianOptions::AverageType::GEOMETRIC) {
        result.closed_form = closed_form_greeks();
    }
    
    return result;
}

// Helper methods
double AsianGreeksCalculator::price_with_parameters(double S0, double sigma, double r, double T) const {
    AsianOptions::AsianMonteCarlo asian_mc(S0, K_, r, q_, sigma, T, average_type_, option_type_,
                                          n_obs_, n_paths_ / 10, seed_);
    return asian_mc.price().price;
}

std::vector<double> AsianGreeksCalculator::simulate_path(const std::vector<double>& randoms) const {
    std::vector<double> S_path(n_obs_ + 1);
    S_path[0] = S0_;
    
    double dt = T_ / n_obs_;
    double drift = (r_ - q_ - 0.5 * sigma_ * sigma_) * dt;
    double diffusion = sigma_ * std::sqrt(dt);
    
    for (int step = 0; step < n_obs_; ++step) {
        S_path[step + 1] = S_path[step] * std::exp(drift + diffusion * randoms[step]);
    }
    
    return S_path;
}

double AsianGreeksCalculator::calculate_arithmetic_average(const std::vector<double>& path) const {
    return std::accumulate(path.begin(), path.end(), 0.0) / path.size();
}

double AsianGreeksCalculator::calculate_geometric_average(const std::vector<double>& path) const {
    double log_sum = 0.0;
    for (double price : path) {
        log_sum += std::log(price);
    }
    return std::exp(log_sum / path.size());
}

double AsianGreeksCalculator::calculate_pathwise_delta(const std::vector<double>& path, double average) const {
    // Check if option is in the money
    bool in_money = (option_type_ == AsianOptions::OptionType::CALL) ? (average > K_) : (average < K_);
    
    if (!in_money) return 0.0;
    
    // Calculate sensitivity of average to S0
    double dAvg_dS0 = 0.0;
    
    if (average_type_ == AsianOptions::AverageType::ARITHMETIC) {
        // For arithmetic average: d(Average)/dS0 = (1/(n+1)) * (1 + sum(S_i/S0))
        double path_sum = std::accumulate(path.begin() + 1, path.end(), 0.0);
        dAvg_dS0 = (1.0 + path_sum / S0_) / path.size();
    } else {
        // For geometric average: d(A)/dS0 = A / S0
        dAvg_dS0 = average / S0_;
    }
    
    // Apply chain rule for payoff
    if (option_type_ == AsianOptions::OptionType::CALL) {
        return dAvg_dS0;
    } else {
        return -dAvg_dS0;
    }
}

double AsianGreeksCalculator::calculate_lr_weight_delta(const std::vector<double>& randoms) const {
    double W_sum = std::accumulate(randoms.begin(), randoms.end(), 0.0);
    return W_sum / (S0_ * sigma_ * std::sqrt(T_));
}

double AsianGreeksCalculator::calculate_lr_weight_vega(const std::vector<double>& randoms) const {
    double W_sum = std::accumulate(randoms.begin(), randoms.end(), 0.0);
    double W_squared_sum = 0.0;
    for (double w : randoms) W_squared_sum += w * w;
    
    return (W_squared_sum - n_obs_) / sigma_ - W_sum * std::sqrt(T_) / sigma_;
}

double AsianGreeksCalculator::calculate_lr_weight_rho(const std::vector<double>& randoms) const {
    return T_;
}

double AsianGreeksCalculator::calculate_lr_weight_theta(const std::vector<double>& randoms) const {
    return 0.0; // Simplified
}

} // namespace AsianGreeks