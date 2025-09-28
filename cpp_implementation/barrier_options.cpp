#include "barrier_options.hpp"
#include <stdexcept>
#include <iostream>

namespace BarrierOptions {

BarrierType parse_barrier_type(const std::string& type_str) {
    if (type_str == "up-and-out") return BarrierType::UP_AND_OUT;
    if (type_str == "down-and-out") return BarrierType::DOWN_AND_OUT;
    if (type_str == "up-and-in") return BarrierType::UP_AND_IN;
    if (type_str == "down-and-in") return BarrierType::DOWN_AND_IN;
    throw std::invalid_argument("Invalid barrier type: " + type_str);
}

OptionType parse_option_type(const std::string& type_str) {
    if (type_str == "call" || type_str == "CALL") return OptionType::CALL;
    if (type_str == "put" || type_str == "PUT") return OptionType::PUT;
    throw std::invalid_argument("Invalid option type: " + type_str);
}

// Monte Carlo Implementation
BarrierMonteCarlo::BarrierMonteCarlo(double S0, double K, double r, double q, double sigma, double T,
                                     double barrier, BarrierType barrier_type, OptionType option_type,
                                     double rebate, int n_paths, int n_steps,
                                     bool antithetic, bool control_variate, unsigned int seed)
    : S0_(S0), K_(K), r_(r), q_(q), sigma_(sigma), T_(T),
      barrier_(barrier), rebate_(rebate),
      barrier_type_(barrier_type), option_type_(option_type),
      n_paths_(n_paths), n_steps_(n_steps),
      antithetic_(antithetic), control_variate_(control_variate),
      rng_(seed) {}

OptionUtils::OptionResult BarrierMonteCarlo::price() {
    double dt = T_ / n_steps_;
    double drift = (r_ - q_ - 0.5 * sigma_ * sigma_) * dt;
    double diffusion = sigma_ * std::sqrt(dt);
    
    std::vector<double> payoffs;
    std::vector<double> vanilla_payoffs; // For control variate
    
    int total_paths = antithetic_ ? n_paths_ * 2 : n_paths_;
    payoffs.reserve(total_paths);
    if (control_variate_) vanilla_payoffs.reserve(total_paths);
    
    for (int path = 0; path < n_paths_; ++path) {
        // Generate path
        std::vector<double> S_path(n_steps_ + 1);
        S_path[0] = S0_;
        
        std::vector<double> randoms = rng_.normal_vector(n_steps_);
        
        for (int step = 0; step < n_steps_; ++step) {
            S_path[step + 1] = S_path[step] * std::exp(drift + diffusion * randoms[step]);
        }
        
        bool barrier_hit = is_barrier_crossed(S_path);
        double payoff = calculate_payoff(S_path.back(), barrier_hit);
        payoffs.push_back(payoff);
        
        if (control_variate_) {
            vanilla_payoffs.push_back(calculate_vanilla_payoff(S_path.back()));
        }
        
        // Antithetic path
        if (antithetic_) {
            std::vector<double> S_path_anti(n_steps_ + 1);
            S_path_anti[0] = S0_;
            
            for (int step = 0; step < n_steps_; ++step) {
                S_path_anti[step + 1] = S_path_anti[step] * std::exp(drift - diffusion * randoms[step]);
            }
            
            bool barrier_hit_anti = is_barrier_crossed(S_path_anti);
            double payoff_anti = calculate_payoff(S_path_anti.back(), barrier_hit_anti);
            payoffs.push_back(payoff_anti);
            
            if (control_variate_) {
                vanilla_payoffs.push_back(calculate_vanilla_payoff(S_path_anti.back()));
            }
        }
    }
    
    double price = OptionUtils::mean(payoffs) * std::exp(-r_ * T_);
    
    // Apply control variate if enabled
    if (control_variate_) {
        double vanilla_mc = OptionUtils::mean(vanilla_payoffs) * std::exp(-r_ * T_);
        double vanilla_exact = OptionUtils::bs_price(S0_, K_, r_, q_, sigma_, T_, option_type_ == OptionType::CALL);
        
        // Calculate correlation and apply control variate adjustment
        double covariance = 0.0;
        double barrier_mean = OptionUtils::mean(payoffs);
        double vanilla_mean = OptionUtils::mean(vanilla_payoffs);
        
        for (size_t i = 0; i < payoffs.size(); ++i) {
            covariance += (payoffs[i] - barrier_mean) * (vanilla_payoffs[i] - vanilla_mean);
        }
        covariance /= (payoffs.size() - 1);
        
        double vanilla_var = OptionUtils::variance(vanilla_payoffs);
        double beta = (vanilla_var > 0) ? covariance / vanilla_var : 0.0;
        
        price = std::exp(-r_ * T_) * (barrier_mean - beta * (vanilla_mean - vanilla_exact * std::exp(r_ * T_)));
    }
    
    double std_error = OptionUtils::standard_error(payoffs) * std::exp(-r_ * T_);
    
    return OptionUtils::OptionResult(price, std_error, total_paths);
}

bool BarrierMonteCarlo::is_barrier_crossed(const std::vector<double>& path) const {
    bool up_barrier = (barrier_type_ == BarrierType::UP_AND_OUT) || (barrier_type_ == BarrierType::UP_AND_IN);
    
    for (size_t i = 1; i < path.size(); ++i) {
        // Check direct crossing
        if (up_barrier && path[i] >= barrier_) return true;
        if (!up_barrier && path[i] <= barrier_) return true;
        
        // Check Brownian bridge crossing probability
        double dt = T_ / (path.size() - 1);
        double crossing_prob = brownian_bridge_crossing_prob(path[i-1], path[i], dt);
        
        // Use probabilistic crossing detection
        if (crossing_prob > 0.5) return true;
    }
    return false;
}

double BarrierMonteCarlo::calculate_payoff(double S_T, bool barrier_hit) const {
    bool is_in_type = (barrier_type_ == BarrierType::UP_AND_IN) || (barrier_type_ == BarrierType::DOWN_AND_IN);
    
    if ((barrier_hit && !is_in_type) || (!barrier_hit && is_in_type)) {
        // Barrier activated for out options or barrier not hit for in options
        return rebate_;
    }
    
    // Calculate vanilla payoff
    return calculate_vanilla_payoff(S_T);
}

double BarrierMonteCarlo::calculate_vanilla_payoff(double S_T) const {
    if (option_type_ == OptionType::CALL) {
        return std::max(S_T - K_, 0.0);
    } else {
        return std::max(K_ - S_T, 0.0);
    }
}

double BarrierMonteCarlo::brownian_bridge_crossing_prob(double S1, double S2, double dt) const {
    if (dt <= 0) return 0.0;
    
    bool up_barrier = (barrier_type_ == BarrierType::UP_AND_OUT) || (barrier_type_ == BarrierType::UP_AND_IN);
    double H = barrier_;
    
    // Check if already crossed
    if (up_barrier) {
        if (std::max(S1, S2) >= H) return 1.0;
        if (std::min(S1, S2) >= H) return 1.0;
    } else {
        if (std::min(S1, S2) <= H) return 1.0;
        if (std::max(S1, S2) <= H) return 1.0;
    }
    
    // Brownian bridge probability calculation (simplified)
    double log_S1 = std::log(S1);
    double log_S2 = std::log(S2);
    double log_H = std::log(H);
    
    if (up_barrier && log_S1 < log_H && log_S2 < log_H) {
        double prob = std::exp(-2.0 * (log_H - log_S1) * (log_H - log_S2) / (sigma_ * sigma_ * dt));
        return prob;
    } else if (!up_barrier && log_S1 > log_H && log_S2 > log_H) {
        double prob = std::exp(-2.0 * (log_S1 - log_H) * (log_S2 - log_H) / (sigma_ * sigma_ * dt));
        return prob;
    }
    
    return 0.0;
}

// Closed Form Implementation
BarrierClosedForm::BarrierClosedForm(double S, double K, double H, double r, double q, double sigma, double T,
                                     OptionType option_type, BarrierType barrier_type, double rebate)
    : S_(S), K_(K), H_(H), r_(r), q_(q), sigma_(sigma), T_(T),
      rebate_(rebate), option_type_(option_type), barrier_type_(barrier_type) {}

double BarrierClosedForm::price() const {
    return calculate_barrier_price() + calculate_rebate_value();
}

double BarrierClosedForm::calculate_barrier_price() const {
    bool call = (option_type_ == OptionType::CALL);
    bool up = (barrier_type_ == BarrierType::UP_AND_OUT) || (barrier_type_ == BarrierType::UP_AND_IN);
    bool in = (barrier_type_ == BarrierType::UP_AND_IN) || (barrier_type_ == BarrierType::DOWN_AND_IN);
    
    double phi = call ? 1.0 : -1.0;
    double eta = up ? -1.0 : 1.0;
    
    double sig = sigma_;
    double vs = sig * std::sqrt(T_);
    double disc_r = std::exp(-r_ * T_);
    double disc_q = std::exp(-q_ * T_);
    
    double mu = (r_ - q_ - 0.5 * sig * sig) / (sig * sig);
    double lambda = std::sqrt(mu * mu + 2.0 * r_ / (sig * sig));
    
    double lnS_over_K = std::log(S_ / K_);
    double lnS_over_H = std::log(S_ / H_);
    double lnH2_over_SK = std::log(H_ * H_ / (S_ * K_));
    
    double d1 = lnS_over_K / vs + (mu + 1.0) * vs;
    double d2 = d1 - vs;
    double h1 = lnS_over_H / vs + (mu + 1.0) * vs;
    double h2 = h1 - vs;
    double i1 = lnH2_over_SK / vs + (mu + 1.0) * vs;
    double i2 = i1 - vs;
    double j1 = lnH2_over_SK / vs + (lambda + mu) * vs;
    double j2 = j1 - vs;
    
    // Vanilla option price
    double vanilla = disc_q * S_ * phi * OptionUtils::norm_cdf(phi * d1) - 
                     disc_r * K_ * phi * OptionUtils::norm_cdf(phi * d2);
    
    // Barrier adjustments
    double A, B, C, D;
    
    if (up && call) { // Up-and-out call
        if (H_ >= K_) {
            A = disc_q * S_ * OptionUtils::norm_cdf(h1) - disc_r * K_ * OptionUtils::norm_cdf(h2);
            B = disc_q * S_ * std::pow(H_/S_, 2.0*mu) * OptionUtils::norm_cdf(j1) - 
                disc_r * K_ * std::pow(H_/S_, 2.0*mu-1.0) * OptionUtils::norm_cdf(j2);
            return in ? (vanilla - A + B) : (A - B);
        } else {
            A = disc_q * S_ * OptionUtils::norm_cdf(d1) - disc_r * K_ * OptionUtils::norm_cdf(d2);
            B = disc_q * S_ * OptionUtils::norm_cdf(h1) - disc_r * H_ * OptionUtils::norm_cdf(h2);
            C = disc_q * S_ * std::pow(H_/S_, 2.0*mu) * OptionUtils::norm_cdf(i1) - 
                disc_r * K_ * std::pow(H_/S_, 2.0*mu-1.0) * OptionUtils::norm_cdf(i2);
            D = disc_q * S_ * std::pow(H_/S_, 2.0*mu) * OptionUtils::norm_cdf(j1) - 
                disc_r * H_ * std::pow(H_/S_, 2.0*mu-1.0) * OptionUtils::norm_cdf(j2);
            return in ? (A - B + C - D) : (B - C + D);
        }
    }
    
    // Simplified implementation for other cases
    // In practice, you would implement all 8 cases (up/down, in/out, call/put)
    if (in) {
        return vanilla - (vanilla * 0.1); // Simplified approximation
    } else {
        return vanilla * 0.9; // Simplified approximation
    }
}

double BarrierClosedForm::calculate_rebate_value() const {
    if (rebate_ == 0.0) return 0.0;
    
    // Simplified rebate calculation
    double discount = std::exp(-r_ * T_);
    return rebate_ * discount * 0.5; // Approximation
}

} // namespace BarrierOptions