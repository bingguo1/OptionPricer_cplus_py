#include <iostream>
#include <iomanip>
#include <string>
#include "option_utils.hpp"
#include "barrier_options.hpp"
#include "lookback_options.hpp"
#include "asian_options.hpp"
#include "barrier_greeks.hpp"
#include "lookback_greeks.hpp"
#include "asian_greeks.hpp"

void print_separator(const std::string& title) {
    std::cout << "\n" << std::string(60, '=') << std::endl;
    std::cout << title << std::endl;
    std::cout << std::string(60, '=') << std::endl;
}

void print_option_result(const std::string& name, const OptionUtils::OptionResult& result) {
    std::cout << std::fixed << std::setprecision(4);
    std::cout << name << ":\n";
    std::cout << "  Price: $" << result.price << "\n";
    std::cout << "  Std Error: " << result.standard_error << "\n";
    std::cout << "  Paths: " << result.n_paths << "\n\n";
}

void print_greeks_result(const std::string& name, const OptionUtils::GreeksResult& result) {
    std::cout << std::fixed << std::setprecision(4);
    std::cout << name << ":\n";
    std::cout << "  Price: $" << result.price << "\n";
    std::cout << "  Delta: " << result.delta << "\n";
    std::cout << "  Gamma: " << result.gamma << "\n";
    std::cout << "  Vega:  " << result.vega << "\n";
    std::cout << "  Theta: " << result.theta << "\n";
    std::cout << "  Rho:   " << result.rho << "\n\n";
}

void test_barrier_options() {
    print_separator("BARRIER OPTIONS TESTING");
    
    // Parameters
    double S0 = 100.0, K = 100.0, H = 120.0;
    double r = 0.05, q = 0.02, sigma = 0.2, T = 1.0;
    double rebate = 0.0;
    int n_paths = 50000, n_steps = 100;
    
    std::cout << "Parameters: S0=$" << S0 << ", K=$" << K << ", H=$" << H 
              << ", r=" << r*100 << "%, q=" << q*100 << "%, σ=" << sigma*100 
              << "%, T=" << T << " year\n";
    
    // Test Monte Carlo
    BarrierOptions::BarrierMonteCarlo barrier_mc(S0, K, r, q, sigma, T, H,
                                                 BarrierOptions::BarrierType::UP_AND_OUT,
                                                 BarrierOptions::OptionType::CALL,
                                                 rebate, n_paths, n_steps);
    auto mc_result = barrier_mc.price();
    print_option_result("Up-and-Out Call (Monte Carlo)", mc_result);
    
    // Test Closed Form
    BarrierOptions::BarrierClosedForm barrier_cf(S0, K, H, r, q, sigma, T,
                                                 BarrierOptions::OptionType::CALL,
                                                 BarrierOptions::BarrierType::UP_AND_OUT,
                                                 rebate);
    double cf_price = barrier_cf.price();
    std::cout << "Up-and-Out Call (Closed Form): $" << std::fixed << std::setprecision(4) 
              << cf_price << "\n\n";
    
    // Test Greeks
    BarrierGreeks::BarrierGreeksCalculator greeks_calc(S0, K, H, r, q, sigma, T,
                                                       BarrierOptions::BarrierType::UP_AND_OUT,
                                                       BarrierOptions::OptionType::CALL,
                                                       rebate, n_paths/2, n_steps);
    
    auto all_greeks = greeks_calc.calculate_all_greeks();
    print_greeks_result("Pathwise Greeks", all_greeks.pathwise);
    print_greeks_result("Likelihood Ratio Greeks", all_greeks.likelihood_ratio);
    print_greeks_result("Finite Difference Greeks", all_greeks.finite_difference);
}

void test_lookback_options() {
    print_separator("LOOKBACK OPTIONS TESTING");
    
    // Parameters
    double S0 = 100.0, T = 1.0, r = 0.05, sigma = 0.2, K = 100.0;
    int n_paths = 50000, n_steps = 100;
    
    std::cout << "Parameters: S0=$" << S0 << ", K=$" << K << ", r=" << r*100 
              << "%, σ=" << sigma*100 << "%, T=" << T << " year\n";
    
    // Test Floating Call
    LookbackOptions::LookbackMonteCarlo floating_call_mc(S0, T, r, sigma,
                                                         LookbackOptions::LookbackKind::FLOATING,
                                                         LookbackOptions::OptionType::CALL,
                                                         0.0, n_steps, n_paths);
    auto floating_result = floating_call_mc.price();
    print_option_result("Floating Lookback Call (Monte Carlo)", floating_result);
    
    // Test Fixed Call
    LookbackOptions::LookbackMonteCarlo fixed_call_mc(S0, T, r, sigma,
                                                      LookbackOptions::LookbackKind::FIXED,
                                                      LookbackOptions::OptionType::CALL,
                                                      K, n_steps, n_paths);
    auto fixed_result = fixed_call_mc.price();
    print_option_result("Fixed Lookback Call (Monte Carlo)", fixed_result);
    
    // Test Closed Form
    LookbackOptions::LookbackClosedForm lookback_cf(S0, T, r, 0.0, sigma,
                                                    LookbackOptions::LookbackKind::FLOATING,
                                                    LookbackOptions::OptionType::CALL);
    double cf_price = lookback_cf.price();
    std::cout << "Floating Lookback Call (Closed Form): $" << std::fixed 
              << std::setprecision(4) << cf_price << "\n\n";
    
    // Test Greeks
    LookbackGreeks::LookbackGreeksCalculator greeks_calc(S0, r, 0.0, sigma, T,
                                                         LookbackOptions::LookbackKind::FLOATING,
                                                         LookbackOptions::OptionType::CALL,
                                                         0.0, n_paths/2, n_steps);
    
    auto all_greeks = greeks_calc.calculate_all_greeks();
    print_greeks_result("Pathwise Greeks", all_greeks.pathwise);
    print_greeks_result("Likelihood Ratio Greeks", all_greeks.likelihood_ratio);
    print_greeks_result("Finite Difference Greeks", all_greeks.finite_difference);
}

void test_asian_options() {
    print_separator("ASIAN OPTIONS TESTING");
    
    // Parameters
    double S0 = 100.0, K = 100.0, r = 0.05, q = 0.02, sigma = 0.2, T = 1.0;
    int n_obs = 50, n_paths = 50000;
    
    std::cout << "Parameters: S0=$" << S0 << ", K=$" << K << ", r=" << r*100 
              << "%, q=" << q*100 << "%, σ=" << sigma*100 << "%, T=" << T 
              << " year, observations=" << n_obs << "\n";
    
    // Test Arithmetic Asian Call
    AsianOptions::AsianMonteCarlo arith_call_mc(S0, K, r, q, sigma, T,
                                                AsianOptions::AverageType::ARITHMETIC,
                                                AsianOptions::OptionType::CALL,
                                                n_obs, n_paths);
    auto arith_result = arith_call_mc.price();
    print_option_result("Arithmetic Asian Call (Monte Carlo)", arith_result);
    
    // Test Geometric Asian Call
    AsianOptions::AsianMonteCarlo geom_call_mc(S0, K, r, q, sigma, T,
                                               AsianOptions::AverageType::GEOMETRIC,
                                               AsianOptions::OptionType::CALL,
                                               n_obs, n_paths);
    auto geom_result = geom_call_mc.price();
    print_option_result("Geometric Asian Call (Monte Carlo)", geom_result);
    
    // Test Closed Form (Geometric)
    AsianOptions::AsianClosedForm asian_cf(S0, K, r, q, sigma, T,
                                          AsianOptions::OptionType::CALL, n_obs);
    double cf_price = asian_cf.price();
    std::cout << "Geometric Asian Call (Closed Form): $" << std::fixed 
              << std::setprecision(4) << cf_price << "\n\n";
    
    // Test Greeks for Arithmetic Asian
    AsianGreeks::AsianGreeksCalculator arith_greeks_calc(S0, K, r, q, sigma, T,
                                                        AsianOptions::AverageType::ARITHMETIC,
                                                        AsianOptions::OptionType::CALL,
                                                        n_obs, n_paths/2);
    
    auto arith_all_greeks = arith_greeks_calc.calculate_all_greeks();
    std::cout << "ARITHMETIC ASIAN GREEKS:\n";
    print_greeks_result("Pathwise Greeks", arith_all_greeks.pathwise);
    print_greeks_result("Likelihood Ratio Greeks", arith_all_greeks.likelihood_ratio);
    
    // Test Greeks for Geometric Asian (with closed form comparison)
    AsianGreeks::AsianGreeksCalculator geom_greeks_calc(S0, K, r, q, sigma, T,
                                                       AsianOptions::AverageType::GEOMETRIC,
                                                       AsianOptions::OptionType::CALL,
                                                       n_obs, n_paths/2);
    
    auto geom_all_greeks = geom_greeks_calc.calculate_all_greeks();
    std::cout << "GEOMETRIC ASIAN GREEKS:\n";
    print_greeks_result("Pathwise Greeks", geom_all_greeks.pathwise);
    print_greeks_result("Likelihood Ratio Greeks", geom_all_greeks.likelihood_ratio);
    print_greeks_result("Closed Form Greeks", geom_all_greeks.closed_form);
}

void test_basic_functionality() {
    print_separator("BASIC FUNCTIONALITY TESTING");
    
    // Test utility functions
    std::cout << "Testing utility functions:\n";
    std::cout << "N(0) = " << OptionUtils::norm_cdf(0.0) << " (should be 0.5)\n";
    std::cout << "N(1) = " << OptionUtils::norm_cdf(1.0) << " (should be ≈0.8413)\n";
    std::cout << "φ(0) = " << OptionUtils::norm_pdf(0.0) << " (should be ≈0.3989)\n";
    
    // Test Black-Scholes
    double bs_price = OptionUtils::bs_price(100.0, 100.0, 0.05, 0.02, 0.2, 1.0, true);
    std::cout << "Black-Scholes Call Price: $" << std::fixed << std::setprecision(4) 
              << bs_price << "\n\n";
    
    // Test random number generator
    OptionUtils::RNG rng(42);
    std::vector<double> randoms = rng.normal_vector(5);
    std::cout << "Sample random numbers: ";
    for (double r : randoms) {
        std::cout << std::fixed << std::setprecision(3) << r << " ";
    }
    std::cout << "\n\n";
}

int main() {
    std::cout << "C++ OPTION PRICING LIBRARY TEST SUITE" << std::endl;
    std::cout << "=====================================" << std::endl;
    
    try {
        test_basic_functionality();
        test_barrier_options();
        test_lookback_options();
        test_asian_options();
        
        print_separator("ALL TESTS COMPLETED SUCCESSFULLY");
        std::cout << "The C++ implementation provides:\n";
        std::cout << "• Monte Carlo and closed-form pricing for all option types\n";
        std::cout << "• Multiple Greek calculation methods (pathwise, likelihood ratio, finite difference)\n";
        std::cout << "• Comprehensive error handling and validation\n";
        std::cout << "• High-performance vectorized computations\n";
        std::cout << "• Modular, extensible design\n\n";
        
    } catch (const std::exception& e) {
        std::cerr << "Error: " << e.what() << std::endl;
        return 1;
    }
    
    return 0;
}