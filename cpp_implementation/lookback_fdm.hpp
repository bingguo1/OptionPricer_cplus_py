#ifndef LOOKBACK_FDM_HPP
#define LOOKBACK_FDM_HPP

#include <vector>
#include <algorithm>
#include <cmath>

namespace LookbackFDM {

// Tridiagonal matrix solver using Thomas algorithm
std::vector<double> solve_tridiagonal(const std::vector<double>& lower,
                                     const std::vector<double>& diagonal,
                                     const std::vector<double>& upper,
                                     const std::vector<double>& rhs);

// Matrix-vector multiplication for tridiagonal matrix
std::vector<double> multiply_tridiagonal(const std::vector<double>& lower,
                                        const std::vector<double>& diagonal,
                                        const std::vector<double>& upper,
                                        const std::vector<double>& vec);

// Finite Difference Method for Lookback Options
class LookbackFDM {
public:
    LookbackFDM(double S0, double T, double r, double sigma,
                int Nt = 500, int Nx = 500);
    
    // Price floating-strike lookback put: max(S_t) - S_T
    double price_floating_put();
    
    // Price floating-strike lookback call: S_T - min(S_t)  
    double price_floating_call();
    
    // Get the full solution grid (for visualization/analysis)
    std::vector<std::vector<double>> get_solution_grid() const { return U_; }
    
    // Get space and time grids
    std::vector<double> get_space_grid() const { return x_grid_; }
    std::vector<double> get_time_grid() const { return tau_grid_; }
    
private:
    double S0_, T_, r_, sigma_;
    int Nt_, Nx_;
    double dt_, dx_, dz_;
    double x_max_, z_max_;
    
    // Grids
    std::vector<double> x_grid_;  // For put (x = ln(M/S))
    std::vector<double> z_grid_;  // For call (z = ln(S/m))
    std::vector<double> tau_grid_; // Time grid
    
    // Solution grid
    std::vector<std::vector<double>> U_; // U[space][time]
    
    // Coefficients for finite difference scheme
    double alpha_, beta_, gamma_;
    
    // Setup methods
    void setup_put_grid();
    void setup_call_grid(); 
    void setup_coefficients_put();
    void setup_coefficients_call();
    
    // Boundary conditions
    void apply_put_terminal_condition();
    void apply_call_terminal_condition();
    void apply_put_boundary_conditions(int t_idx);
    void apply_call_boundary_conditions(int t_idx);
    
    // Time stepping
    void solve_put_timestep(int t_idx);
    void solve_call_timestep(int t_idx);
};

} // namespace LookbackFDM

#endif // LOOKBACK_FDM_HPP