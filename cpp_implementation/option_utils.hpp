#ifndef OPTION_UTILS_HPP
#define OPTION_UTILS_HPP

#include <cmath>
#include <vector>
#include <random>
#include <algorithm>
#include <numeric>

namespace OptionUtils {

// Standard normal cumulative distribution function
inline double norm_cdf(double x) {
    return 0.5 * (1.0 + std::erf(x / std::sqrt(2.0)));
}

// Standard normal probability density function
inline double norm_pdf(double x) {
    return std::exp(-0.5 * x * x) / std::sqrt(2.0 * M_PI);
}

// Black-Scholes vanilla option price
double bs_price(double S0, double K, double r, double q, double sigma, double T, bool is_call = true);

// Structure to hold option pricing results
struct OptionResult {
    double price;
    double standard_error;
    int n_paths;
    
    OptionResult(double p = 0.0, double se = 0.0, int n = 0) 
        : price(p), standard_error(se), n_paths(n) {}
};

// Structure to hold Greeks results
struct GreeksResult {
    double price;
    double delta;
    double gamma;
    double vega;
    double theta;
    double rho;
    
    GreeksResult(double p = 0.0, double d = 0.0, double g = 0.0, 
                 double v = 0.0, double t = 0.0, double r = 0.0)
        : price(p), delta(d), gamma(g), vega(v), theta(t), rho(r) {}
};

// Random number generator class
class RNG {
public:
    RNG(unsigned int seed = 42) : gen(seed), normal_dist(0.0, 1.0) {}
    
    double normal() {
        return normal_dist(gen);
    }
    
    std::vector<double> normal_vector(size_t size) {
        std::vector<double> result(size);
        for (size_t i = 0; i < size; ++i) {
            result[i] = normal();
        }
        return result;
    }
    
    void set_seed(unsigned int seed) {
        gen.seed(seed);
    }
    
private:
    std::mt19937 gen;
    std::normal_distribution<double> normal_dist;
};

// Statistics helper functions
template<typename T>
double mean(const std::vector<T>& data) {
    return std::accumulate(data.begin(), data.end(), 0.0) / data.size();
}

template<typename T>
double variance(const std::vector<T>& data) {
    double m = mean(data);
    double sum_sq = 0.0;
    for (const auto& x : data) {
        sum_sq += (x - m) * (x - m);
    }
    return sum_sq / (data.size() - 1);
}

template<typename T>
double standard_error(const std::vector<T>& data) {
    return std::sqrt(variance(data) / data.size());
}

} // namespace OptionUtils

#endif // OPTION_UTILS_HPP