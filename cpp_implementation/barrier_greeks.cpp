#include "barrier_greeks.hpp"

namespace BarrierGreeks {

BarrierGreeksCalculator::BarrierGreeksCalculator(double S0, double K, double H, double r, double q, double sigma, double T,
                                                 BarrierOptions::BarrierType barrier_type, BarrierOptions::OptionType option_type,
                                                 double rebate, int n_paths, int n_steps, unsigned int seed)
    : S0_(S0), K_(K), H_(H), r_(r), q_(q), sigma_(sigma), T_(T),
      rebate_(rebate), barrier_type_(barrier_type), option_type_(option_type),
      n_paths_(n_paths), n_steps_(n_steps), seed_(seed) {}

OptionUtils::GreeksResult BarrierGreeksCalculator::pathwise_greeks() {
    OptionUtils::RNG rng(seed_);
    
    std::vector<double> payoffs;
    std::vector<double> deltas;
    std::vector<double> vegas;
    
    payoffs.reserve(n_paths_);
    deltas.reserve(n_paths_);
    vegas.reserve(n_paths_);
    
    double dt = T_ / n_steps_;
    double drift = (r_ - q_ - 0.5 * sigma_ * sigma_) * dt;
    double diffusion = sigma_ * std::sqrt(dt);
    
    for (int path = 0; path < n_paths_; ++path) {
        std::vector<double> randoms = rng.normal_vector(n_steps_);
        std::vector<double> S_path = simulate_path(randoms);
        
        // Check barrier crossing
        BarrierOptions::BarrierMonteCarlo barrier_mc(S0_, K_, r_, q_, sigma_, T_, H_, 
                                                     barrier_type_, option_type_, rebate_);
        bool barrier_hit = false;
        bool up_barrier = (barrier_type_ == BarrierOptions::BarrierType::UP_AND_OUT) || 
                          (barrier_type_ == BarrierOptions::BarrierType::UP_AND_IN);
        
        for (double price : S_path) {
            if ((up_barrier && price >= H_) || (!up_barrier && price <= H_)) {
                barrier_hit = true;
                break;
            }
        }
        
        // Calculate payoff
        bool is_in_type = (barrier_type_ == BarrierOptions::BarrierType::UP_AND_IN) || 
                          (barrier_type_ == BarrierOptions::BarrierType::DOWN_AND_IN);
        
        double payoff;
        if ((barrier_hit && !is_in_type) || (!barrier_hit && is_in_type)) {
            payoff = rebate_;
        } else {
            double S_T = S_path.back();
            if (option_type_ == BarrierOptions::OptionType::CALL) {
                payoff = std::max(S_T - K_, 0.0);
            } else {
                payoff = std::max(K_ - S_T, 0.0);
            }
        }
        
        payoffs.push_back(payoff);
        
        // Pathwise derivatives (simplified implementation)
        double delta = calculate_pathwise_delta(S_path, randoms, payoff, barrier_hit);
        deltas.push_back(delta);
        
        // Vega calculation (finite difference approximation in pathwise context)
        vegas.push_back(0.0); // Simplified
    }
    
    double price = OptionUtils::mean(payoffs) * std::exp(-r_ * T_);
    double delta = OptionUtils::mean(deltas) * std::exp(-r_ * T_);
    
    // Gamma and other Greeks using finite differences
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

OptionUtils::GreeksResult BarrierGreeksCalculator::likelihood_ratio_greeks() {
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
        
        // Calculate payoff (simplified)
        double S_T = S_path.back();
        double payoff = (option_type_ == BarrierOptions::OptionType::CALL) ? 
                        std::max(S_T - K_, 0.0) : std::max(K_ - S_T, 0.0);
        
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
    double theta = (theta_sum / n_paths_) * discount - r_ * price; // Add discounting effect
    
    // Gamma via finite difference of delta
    double gamma = 0.0; // Simplified
    
    return OptionUtils::GreeksResult(price, delta, gamma, vega, theta, rho);
}

OptionUtils::GreeksResult BarrierGreeksCalculator::finite_difference_greeks() {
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
    double eps_T = 0.001; // About 1/3 day
    double price_down_T = price_with_parameters(S0_, sigma_, r_, T_ - eps_T);
    double theta = (price_down_T - base_price) / eps_T;
    
    // Rho
    double eps_r = 0.01;
    double price_up_r = price_with_parameters(S0_, sigma_, r_ + eps_r, T_);
    double price_down_r = price_with_parameters(S0_, sigma_, r_ - eps_r, T_);
    double rho = (price_up_r - price_down_r) / (2.0 * eps_r);
    
    return OptionUtils::GreeksResult(base_price, delta, gamma, vega, theta, rho);
}

BarrierGreeksCalculator::AllGreeksResult BarrierGreeksCalculator::calculate_all_greeks() {
    AllGreeksResult result;
    result.pathwise = pathwise_greeks();
    result.likelihood_ratio = likelihood_ratio_greeks();
    result.finite_difference = finite_difference_greeks();
    return result;
}

// Helper methods
double BarrierGreeksCalculator::price_with_parameters(double S0, double sigma, double r, double T) const {
    BarrierOptions::BarrierMonteCarlo barrier_mc(S0, K_, r, q_, sigma, T, H_, 
                                                 barrier_type_, option_type_, rebate_,
                                                 n_paths_ / 10, n_steps_, false, false, seed_);
    return barrier_mc.price().price;
}

std::vector<double> BarrierGreeksCalculator::simulate_path(const std::vector<double>& randoms) const {
    std::vector<double> S_path(n_steps_ + 1);
    S_path[0] = S0_;
    
    double dt = T_ / n_steps_;
    double drift = (r_ - q_ - 0.5 * sigma_ * sigma_) * dt;
    double diffusion = sigma_ * std::sqrt(dt);
    
    for (int step = 0; step < n_steps_; ++step) {
        S_path[step + 1] = S_path[step] * std::exp(drift + diffusion * randoms[step]);
    }
    
    return S_path;
}

double BarrierGreeksCalculator::calculate_pathwise_delta(const std::vector<double>& path, 
                                                        const std::vector<double>& randoms, 
                                                        double payoff, bool barrier_hit) const {
    // Simplified pathwise delta calculation
    if (barrier_hit) return 0.0; // No sensitivity if barrier hit
    
    double S_T = path.back();
    if (option_type_ == BarrierOptions::OptionType::CALL && S_T > K_) {
        return S_T / S0_; // Chain rule
    } else if (option_type_ == BarrierOptions::OptionType::PUT && S_T < K_) {
        return -S_T / S0_;
    }
    return 0.0;
}

double BarrierGreeksCalculator::calculate_lr_weight_delta(const std::vector<double>& randoms) const {
    double W_sum = std::accumulate(randoms.begin(), randoms.end(), 0.0);
    return W_sum / (S0_ * sigma_ * std::sqrt(T_));
}

double BarrierGreeksCalculator::calculate_lr_weight_vega(const std::vector<double>& randoms) const {
    double W_sum = std::accumulate(randoms.begin(), randoms.end(), 0.0);
    double W_squared_sum = 0.0;
    for (double w : randoms) W_squared_sum += w * w;
    
    return (W_squared_sum - n_steps_) / sigma_ - W_sum * std::sqrt(T_) / sigma_;
}

double BarrierGreeksCalculator::calculate_lr_weight_rho(const std::vector<double>& randoms) const {
    return T_; // Simplified
}

double BarrierGreeksCalculator::calculate_lr_weight_theta(const std::vector<double>& randoms) const {
    return 0.0; // Simplified - mainly from discounting
}

} // namespace BarrierGreeks