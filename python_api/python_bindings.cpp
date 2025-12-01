#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <pybind11/numpy.h>
#include <pybind11/functional.h>

// Include C++ headers
#include "option_utils.hpp"
#include "barrier_options.hpp"
#include "barrier_greeks.hpp"
#include "lookback_options.hpp"
#include "lookback_greeks.hpp"
#include "lookback_fdm.hpp"
#include "asian_options.hpp"
#include "asian_greeks.hpp"

namespace py = pybind11;

// Utility function to convert C++ GreeksResult to Python dictionaries
py::dict greeks_to_dict(const OptionUtils::GreeksResult& greeks) {
    py::dict result;
    result["price"] = greeks.price;
    result["delta"] = greeks.delta;
    result["gamma"] = greeks.gamma;
    result["vega"] = greeks.vega;
    result["theta"] = greeks.theta;
    result["rho"] = greeks.rho;
    return result;
}

py::dict all_greeks_to_dict(const BarrierGreeks::BarrierGreeksCalculator::AllGreeksResult& all_greeks) {
    py::dict result;
    result["pathwise"] = greeks_to_dict(all_greeks.pathwise);
    result["likelihood_ratio"] = greeks_to_dict(all_greeks.likelihood_ratio);
    result["finite_difference"] = greeks_to_dict(all_greeks.finite_difference);
    return result;
}

// Convenience functions to wrap C++ functionality
double barrier_monte_carlo_price(double S0, double K, double T, double r, double sigma,
                                double barrier, double rebate, 
                                BarrierOptions::BarrierType barrier_type, 
                                BarrierOptions::OptionType option_type,
                                int num_paths = 100000, int num_steps = 252) {
    BarrierOptions::BarrierMonteCarlo mc(S0, K, r, 0.0, sigma, T, barrier, 
                                        barrier_type, option_type, rebate, 
                                        num_paths, num_steps);
    return mc.price().price;
}

double barrier_closed_form_price(double S0, double K, double T, double r, double sigma,
                               double barrier, double rebate,
                               BarrierOptions::BarrierType barrier_type,
                               BarrierOptions::OptionType option_type) {
    BarrierOptions::BarrierClosedForm cf(S0, K, r, 0.0, sigma, T, barrier,
                                        barrier_type, option_type, rebate);
    return cf.price();
}

double lookback_monte_carlo_price(double S0, double T, double r, double sigma,
                                 LookbackOptions::LookbackKind kind,
                                 LookbackOptions::OptionType option_type,
                                 double K = 0.0, int num_paths = 100000, int num_steps = 252) {
    LookbackOptions::LookbackMonteCarlo mc(S0, T, r, sigma, kind, option_type,
                                          K, num_steps, num_paths);
    return mc.price().price;
}

double lookback_closed_form_price(double S0, double T, double r, double sigma,
                                 LookbackOptions::LookbackKind kind,
                                 LookbackOptions::OptionType option_type,
                                 double K = 0.0) {
    LookbackOptions::LookbackClosedForm cf(S0, T, r, 0.0, sigma, kind, option_type, K);
    return cf.price();
}

PYBIND11_MODULE(option_pricing_cpp, m) {
    m.doc() = "High-performance C++ option pricing library with Python bindings";
    
    // ============================================================================
    // OPTION UTILS
    // ============================================================================
    
    auto utils_module = m.def_submodule("utils", "Utility functions");
    
    // Bind OptionResult structure
    py::class_<OptionUtils::OptionResult>(utils_module, "OptionResult")
        .def(py::init<double, double, int>())
        .def_readwrite("price", &OptionUtils::OptionResult::price)
        .def_readwrite("standard_error", &OptionUtils::OptionResult::standard_error)
        .def_readwrite("n_paths", &OptionUtils::OptionResult::n_paths);
    
    // Bind GreeksResult structure
    py::class_<OptionUtils::GreeksResult>(utils_module, "GreeksResult")
        .def(py::init<double, double, double, double, double, double>())
        .def_readwrite("price", &OptionUtils::GreeksResult::price)
        .def_readwrite("delta", &OptionUtils::GreeksResult::delta)
        .def_readwrite("gamma", &OptionUtils::GreeksResult::gamma)
        .def_readwrite("vega", &OptionUtils::GreeksResult::vega)
        .def_readwrite("theta", &OptionUtils::GreeksResult::theta)
        .def_readwrite("rho", &OptionUtils::GreeksResult::rho);
    
    // Utility functions
    utils_module.def("norm_cdf", &OptionUtils::norm_cdf, "Standard normal CDF");
    utils_module.def("norm_pdf", &OptionUtils::norm_pdf, "Standard normal PDF");
    utils_module.def("bs_price", &OptionUtils::bs_price, "Black-Scholes price",
                    py::arg("S0"), py::arg("K"), py::arg("r"), py::arg("q"), 
                    py::arg("sigma"), py::arg("T"), py::arg("is_call") = true);
    
    // ============================================================================
    // BARRIER OPTIONS
    // ============================================================================
    
    auto barrier_module = m.def_submodule("barrier", "Barrier options pricing and Greeks");
    
    // Barrier option enums
    py::enum_<BarrierOptions::BarrierType>(barrier_module, "BarrierType")
        .value("UP_AND_OUT", BarrierOptions::BarrierType::UP_AND_OUT)
        .value("UP_AND_IN", BarrierOptions::BarrierType::UP_AND_IN)
        .value("DOWN_AND_OUT", BarrierOptions::BarrierType::DOWN_AND_OUT)
        .value("DOWN_AND_IN", BarrierOptions::BarrierType::DOWN_AND_IN);
    
    py::enum_<BarrierOptions::OptionType>(barrier_module, "OptionType")
        .value("CALL", BarrierOptions::OptionType::CALL)
        .value("PUT", BarrierOptions::OptionType::PUT);
    
    // Barrier pricing functions
    barrier_module.def("monte_carlo_price", &barrier_monte_carlo_price,
        "Monte Carlo pricing for barrier options",
        py::arg("S0"), py::arg("K"), py::arg("T"), py::arg("r"), py::arg("sigma"),
        py::arg("barrier"), py::arg("rebate"), py::arg("barrier_type"), py::arg("option_type"),
        py::arg("num_paths") = 100000, py::arg("num_steps") = 252);
    
    barrier_module.def("closed_form_price", &barrier_closed_form_price,
        "Closed-form pricing for barrier options",
        py::arg("S0"), py::arg("K"), py::arg("T"), py::arg("r"), py::arg("sigma"),
        py::arg("barrier"), py::arg("rebate"), py::arg("barrier_type"), py::arg("option_type"));
    
    // Barrier Greeks Calculator
    py::class_<BarrierGreeks::BarrierGreeksCalculator>(barrier_module, "Greeks")
        .def(py::init<double, double, double, double, double, double, double, 
                      BarrierOptions::BarrierType, BarrierOptions::OptionType, double, int, int, unsigned int>(),
             py::arg("S0"), py::arg("K"), py::arg("H"), py::arg("r"), py::arg("q"), py::arg("sigma"), py::arg("T"),
             py::arg("barrier_type"), py::arg("option_type"), py::arg("rebate") = 0.0,
             py::arg("n_paths") = 100000, py::arg("n_steps") = 252, py::arg("seed") = 42)
        .def("pathwise_greeks", &BarrierGreeks::BarrierGreeksCalculator::pathwise_greeks,
             "Calculate Greeks using pathwise derivative method")
        .def("likelihood_ratio_greeks", &BarrierGreeks::BarrierGreeksCalculator::likelihood_ratio_greeks,
             "Calculate Greeks using likelihood ratio method")
        .def("finite_difference_greeks", &BarrierGreeks::BarrierGreeksCalculator::finite_difference_greeks,
             "Calculate Greeks using finite difference method");
    
    // ============================================================================
    // LOOKBACK OPTIONS
    // ============================================================================
    
    auto lookback_module = m.def_submodule("lookback", "Lookback options pricing and Greeks");
    
    // Lookback option enums
    py::enum_<LookbackOptions::LookbackKind>(lookback_module, "LookbackKind")
        .value("FLOATING", LookbackOptions::LookbackKind::FLOATING)
        .value("FIXED", LookbackOptions::LookbackKind::FIXED);
    
    py::enum_<LookbackOptions::OptionType>(lookback_module, "OptionType")
        .value("CALL", LookbackOptions::OptionType::CALL)
        .value("PUT", LookbackOptions::OptionType::PUT);
    
    // Lookback pricing functions
    lookback_module.def("monte_carlo_price", &lookback_monte_carlo_price,
        "Monte Carlo pricing for lookback options",
        py::arg("S0"), py::arg("T"), py::arg("r"), py::arg("sigma"),
        py::arg("kind"), py::arg("option_type"), py::arg("K") = 0.0,
        py::arg("num_paths") = 100000, py::arg("num_steps") = 252);
    
    lookback_module.def("closed_form_price", &lookback_closed_form_price,
        "Closed-form pricing for lookback options",
        py::arg("S0"), py::arg("T"), py::arg("r"), py::arg("sigma"),
        py::arg("kind"), py::arg("option_type"), py::arg("K") = 0.0);
    
    // Lookback Finite Difference Method
    py::class_<LookbackFDM::LookbackFDM>(lookback_module, "FDM")
        .def(py::init<double, double, double, double, int, int>(),
             py::arg("S0"), py::arg("T"), py::arg("r"), py::arg("sigma"),
             py::arg("Nt") = 500, py::arg("Nx") = 500)
        .def("price_floating_put", &LookbackFDM::LookbackFDM::price_floating_put,
             "Price floating-strike lookback put using finite difference method")
        .def("price_floating_call", &LookbackFDM::LookbackFDM::price_floating_call,
             "Price floating-strike lookback call using finite difference method")
        .def("get_solution_grid", &LookbackFDM::LookbackFDM::get_solution_grid,
             "Get the full solution grid for analysis")
        .def("get_space_grid", &LookbackFDM::LookbackFDM::get_space_grid,
             "Get the space grid points")
        .def("get_time_grid", &LookbackFDM::LookbackFDM::get_time_grid,
             "Get the time grid points");
    
    // Version information
    m.attr("__version__") = "0.1.0";
}