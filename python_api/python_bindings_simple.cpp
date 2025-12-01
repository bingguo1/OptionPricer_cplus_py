#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <pybind11/numpy.h>

// Include C++ headers
#include "option_utils.hpp"
#include "barrier_options.hpp"
#include "lookback_fdm.hpp"

namespace py = pybind11;

// Simple wrapper functions to make the API easier to use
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
    // Note: parameter order is (S, K, H, r, q, sigma, T, option_type, barrier_type, rebate)  
    BarrierOptions::BarrierClosedForm cf(S0, K, barrier, r, 0.0, sigma, T,
                                        option_type, barrier_type, rebate);
    return cf.price();
}

PYBIND11_MODULE(option_pricing_cpp, m) {
    m.doc() = "High-performance C++ option pricing library with Python bindings";
    
    // ============================================================================
    // UTILITY FUNCTIONS
    // ============================================================================
    
    auto utils_module = m.def_submodule("utils", "Utility functions");
    
    // Basic utility functions
    utils_module.def("norm_cdf", &OptionUtils::norm_cdf, "Standard normal CDF");
    utils_module.def("norm_pdf", &OptionUtils::norm_pdf, "Standard normal PDF");
    utils_module.def("bs_price", &OptionUtils::bs_price, "Black-Scholes price",
                    py::arg("S0"), py::arg("K"), py::arg("r"), py::arg("q"), 
                    py::arg("sigma"), py::arg("T"), py::arg("is_call") = true);
    
    // ============================================================================
    // BARRIER OPTIONS
    // ============================================================================
    
    auto barrier_module = m.def_submodule("barrier", "Barrier options pricing");
    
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
    
    // ============================================================================
    // LOOKBACK FINITE DIFFERENCE METHOD
    // ============================================================================
    
    auto lookback_module = m.def_submodule("lookback", "Lookback options finite difference method");
    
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