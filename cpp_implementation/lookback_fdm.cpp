#include "lookback_fdm.hpp"
#include <stdexcept>
#include <iostream>
#include <iomanip>

namespace LookbackFDM {

// Thomas algorithm for solving tridiagonal systems
std::vector<double> solve_tridiagonal(const std::vector<double>& lower,
                                     const std::vector<double>& diagonal,
                                     const std::vector<double>& upper,
                                     const std::vector<double>& rhs) {
    int n = diagonal.size();
    if (n == 0) return {};
    
    std::vector<double> c(n), d(n), x(n);
    
    // Forward elimination
    c[0] = upper[0] / diagonal[0];
    d[0] = rhs[0] / diagonal[0];
    
    for (int i = 1; i < n; i++) {
        double denom = diagonal[i] - lower[i-1] * c[i-1];
        if (std::abs(denom) < 1e-14) {
            throw std::runtime_error("Tridiagonal system is singular");
        }
        
        if (i < n-1) {
            c[i] = upper[i] / denom;
        }
        d[i] = (rhs[i] - lower[i-1] * d[i-1]) / denom;
    }
    
    // Back substitution
    x[n-1] = d[n-1];
    for (int i = n-2; i >= 0; i--) {
        x[i] = d[i] - c[i] * x[i+1];
    }
    
    return x;
}

// Matrix-vector multiplication for tridiagonal matrix
std::vector<double> multiply_tridiagonal(const std::vector<double>& lower,
                                        const std::vector<double>& diagonal,
                                        const std::vector<double>& upper,
                                        const std::vector<double>& vec) {
    int n = diagonal.size();
    std::vector<double> result(n, 0.0);
    
    // First row
    if (n > 0) {
        result[0] = diagonal[0] * vec[0];
        if (n > 1) result[0] += upper[0] * vec[1];
    }
    
    // Middle rows
    for (int i = 1; i < n-1; i++) {
        result[i] = lower[i-1] * vec[i-1] + diagonal[i] * vec[i] + upper[i] * vec[i+1];
    }
    
    // Last row
    if (n > 1) {
        result[n-1] = lower[n-2] * vec[n-2] + diagonal[n-1] * vec[n-1];
    }
    
    return result;
}

LookbackFDM::LookbackFDM(double S0, double T, double r, double sigma, int Nt, int Nx)
    : S0_(S0), T_(T), r_(r), sigma_(sigma), Nt_(Nt), Nx_(Nx) {
    
    dt_ = T_ / Nt_;
    
    // Set maximum values for the grids
    x_max_ = 5.0; // For put: x = ln(M/S)
    z_max_ = 5.0; // For call: z = ln(S/m)
}

double LookbackFDM::price_floating_put() {
    setup_put_grid();
    setup_coefficients_put();
    
    // Initialize solution grid
    U_ = std::vector<std::vector<double>>(Nx_, std::vector<double>(Nt_+1, 0.0));
    
    // Apply terminal condition
    apply_put_terminal_condition();
    
    // Time stepping (backward in time)
    for (int t = Nt_ - 1; t >= 0; t--) {
        solve_put_timestep(t);
        apply_put_boundary_conditions(t);
    }
    
    // Return price at S0 (x=0, i.e., M=S at t=0)
    int mid_idx = Nx_ / 2; // x=0 corresponds to middle index
    return U_[mid_idx][0];
}

double LookbackFDM::price_floating_call() {
    setup_call_grid();
    setup_coefficients_call();
    
    // Initialize solution grid
    U_ = std::vector<std::vector<double>>(Nx_, std::vector<double>(Nt_+1, 0.0));
    
    // Apply terminal condition
    apply_call_terminal_condition();
    
    // Time stepping (backward in time)
    for (int t = Nt_ - 1; t >= 0; t--) {
        solve_call_timestep(t);
        apply_call_boundary_conditions(t);
    }
    
    // Return price at S0 (z=0, i.e., m=S at t=0)
    int mid_idx = Nx_ / 2; // z=0 corresponds to middle index
    return U_[mid_idx][0];
}

void LookbackFDM::setup_put_grid() {
    dx_ = 2.0 * x_max_ / (Nx_ - 1);
    
    // Create x grid from -x_max to +x_max
    x_grid_.resize(Nx_);
    for (int i = 0; i < Nx_; i++) {
        x_grid_[i] = -x_max_ + i * dx_;
    }
    
    // Create time grid
    tau_grid_.resize(Nt_ + 1);
    for (int t = 0; t <= Nt_; t++) {
        tau_grid_[t] = t * dt_;
    }
}

void LookbackFDM::setup_call_grid() {
    dz_ = 2.0 * z_max_ / (Nx_ - 1);
    dx_ = dz_; // For consistency in algorithms
    
    // Create z grid from -z_max to +z_max
    z_grid_.resize(Nx_);
    for (int i = 0; i < Nx_; i++) {
        z_grid_[i] = -z_max_ + i * dz_;
    }
    
    // Create time grid
    tau_grid_.resize(Nt_ + 1);
    for (int t = 0; t <= Nt_; t++) {
        tau_grid_[t] = t * dt_;
    }
}

void LookbackFDM::setup_coefficients_put() {
    // For put option: PDE is ∂u/∂τ = (σ²/2)∂²u/∂x² - (r - σ²/2)∂u/∂x - ru
    double coeff1 = sigma_ * sigma_ / 2.0;
    double coeff2 = r_ - sigma_ * sigma_ / 2.0;
    
    alpha_ = dt_ * coeff1 / (dx_ * dx_);
    beta_ = dt_ * coeff2 / (2.0 * dx_);
    gamma_ = dt_ * r_;
}

void LookbackFDM::setup_coefficients_call() {
    // For call option: PDE is ∂v/∂τ = (σ²/2)∂²v/∂z² + (r - σ²/2)∂v/∂z - rv
    double coeff1 = sigma_ * sigma_ / 2.0;
    double coeff2 = r_ - sigma_ * sigma_ / 2.0;
    
    alpha_ = dt_ * coeff1 / (dx_ * dx_);
    beta_ = dt_ * coeff2 / (2.0 * dx_);
    gamma_ = dt_ * r_;
}

void LookbackFDM::apply_put_terminal_condition() {
    // Terminal condition: u(x,T) = S₀ * max(e^x - 1, 0)
    for (int i = 0; i < Nx_; i++) {
        double x = x_grid_[i];
        U_[i][Nt_] = S0_ * std::max(std::exp(x) - 1.0, 0.0);
    }
}

void LookbackFDM::apply_call_terminal_condition() {
    // Terminal condition: v(z,T) = S₀ * max(1 - e^(-z), 0)
    for (int i = 0; i < Nx_; i++) {
        double z = z_grid_[i];
        U_[i][Nt_] = S0_ * std::max(1.0 - std::exp(-z), 0.0);
    }
}

void LookbackFDM::apply_put_boundary_conditions(int t_idx) {
    // Boundary conditions for put option
    // At x = -x_max: u ≈ 0 (M << S, so payoff ≈ 0)
    U_[0][t_idx] = 0.0;
    
    // At x = +x_max: u ≈ S₀ * (e^x - e^(-r*(T-t))) (large M)
    double tau = tau_grid_[t_idx];
    double x = x_grid_[Nx_-1];
    U_[Nx_-1][t_idx] = S0_ * (std::exp(x) - std::exp(-r_ * (T_ - tau)));
}

void LookbackFDM::apply_call_boundary_conditions(int t_idx) {
    // Boundary conditions for call option
    // At z = -z_max: v ≈ S₀ * (e^(r*(T-t)) - e^(-z)) (small m)
    double tau = tau_grid_[t_idx];
    double z = z_grid_[0];
    U_[0][t_idx] = S0_ * (std::exp(r_ * (T_ - tau)) - std::exp(-z));
    
    // At z = +z_max: v ≈ 0 (large m, so payoff ≈ 0)
    U_[Nx_-1][t_idx] = 0.0;
}

void LookbackFDM::solve_put_timestep(int t_idx) {
    // Crank-Nicolson scheme for put option
    // (I + θ*A)U^{n+1} = (I - (1-θ)*A)U^n where θ = 0.5
    
    std::vector<double> lower(Nx_-1), diagonal(Nx_), upper(Nx_-1);
    std::vector<double> rhs(Nx_);
    
    // Set up coefficient matrices (θ = 0.5 for Crank-Nicolson)
    double theta = 0.5;
    
    // Left-hand side matrix: I + θ*A
    for (int i = 0; i < Nx_; i++) {
        if (i > 0) {
            lower[i-1] = -theta * (alpha_ - beta_);
        }
        diagonal[i] = 1.0 + theta * (2.0 * alpha_ + gamma_);
        if (i < Nx_-1) {
            upper[i] = -theta * (alpha_ + beta_);
        }
    }
    
    // Right-hand side: (I - (1-θ)*A)U^n
    for (int i = 0; i < Nx_; i++) {
        double prev_val = 0.0, curr_val = 0.0, next_val = 0.0;
        
        if (i > 0) prev_val = U_[i-1][t_idx+1];
        curr_val = U_[i][t_idx+1];
        if (i < Nx_-1) next_val = U_[i+1][t_idx+1];
        
        rhs[i] = curr_val + (1.0 - theta) * (
            (alpha_ - beta_) * prev_val - 
            (2.0 * alpha_ + gamma_) * curr_val + 
            (alpha_ + beta_) * next_val
        );
    }
    
    // Solve the linear system
    std::vector<double> solution = solve_tridiagonal(lower, diagonal, upper, rhs);
    
    // Update solution
    for (int i = 0; i < Nx_; i++) {
        U_[i][t_idx] = solution[i];
    }
}

void LookbackFDM::solve_call_timestep(int t_idx) {
    // Crank-Nicolson scheme for call option
    // Note: sign change in convection term compared to put
    
    std::vector<double> lower(Nx_-1), diagonal(Nx_), upper(Nx_-1);
    std::vector<double> rhs(Nx_);
    
    double theta = 0.5;
    
    // Left-hand side matrix: I + θ*A (different signs for call)
    for (int i = 0; i < Nx_; i++) {
        if (i > 0) {
            lower[i-1] = -theta * (alpha_ + beta_); // Sign change here
        }
        diagonal[i] = 1.0 + theta * (2.0 * alpha_ + gamma_);
        if (i < Nx_-1) {
            upper[i] = -theta * (alpha_ - beta_); // Sign change here
        }
    }
    
    // Right-hand side: (I - (1-θ)*A)U^n
    for (int i = 0; i < Nx_; i++) {
        double prev_val = 0.0, curr_val = 0.0, next_val = 0.0;
        
        if (i > 0) prev_val = U_[i-1][t_idx+1];
        curr_val = U_[i][t_idx+1];
        if (i < Nx_-1) next_val = U_[i+1][t_idx+1];
        
        rhs[i] = curr_val + (1.0 - theta) * (
            (alpha_ + beta_) * prev_val -  // Sign change
            (2.0 * alpha_ + gamma_) * curr_val + 
            (alpha_ - beta_) * next_val    // Sign change
        );
    }
    
    // Solve the linear system
    std::vector<double> solution = solve_tridiagonal(lower, diagonal, upper, rhs);
    
    // Update solution
    for (int i = 0; i < Nx_; i++) {
        U_[i][t_idx] = solution[i];
    }
}

} // namespace LookbackFDM