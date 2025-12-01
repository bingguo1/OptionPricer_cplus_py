# Makefile for Python API bindings
# Builds C++ extension and installs Python package

PYTHON ?= python3
PIP ?= pip3
PYBIND11_INCLUDES = $(shell $(PYTHON) -m pybind11 --includes)

# Directories
CPP_DIR = ../cpp_implementation
BUILD_DIR = build
DIST_DIR = dist

# Source files
CPP_SOURCES = $(CPP_DIR)/option_utils.cpp \
              $(CPP_DIR)/barrier_options.cpp \
              $(CPP_DIR)/barrier_greeks.cpp \
              $(CPP_DIR)/lookback_options.cpp \
              $(CPP_DIR)/lookback_greeks.cpp \
              $(CPP_DIR)/lookback_fdm.cpp \
              $(CPP_DIR)/asian_options.cpp \
              $(CPP_DIR)/asian_greeks.cpp

BINDING_SOURCE = python_bindings.cpp

# Compiler settings
CXX ?= g++
CXXFLAGS = -std=c++17 -O3 -Wall -shared -fPIC
INCLUDES = -I$(CPP_DIR) $(PYBIND11_INCLUDES)
LIBS = -lm

# Python extension suffix
EXT_SUFFIX = $(shell $(PYTHON)-config --extension-suffix)
TARGET = option_pricing_cpp$(EXT_SUFFIX)

# Default target
all: extension

# Check dependencies
check-deps:
	@echo "Checking dependencies..."
	@$(PYTHON) -c "import pybind11" || (echo "pybind11 not found. Install with: pip install pybind11" && exit 1)
	@$(PYTHON) -c "import numpy" || (echo "numpy not found. Install with: pip install numpy" && exit 1)
	@echo "✓ Dependencies satisfied"

# Build extension using setuptools (recommended)
extension: check-deps
	@echo "Building C++ extension..."
	$(PYTHON) setup.py build_ext --inplace
	@echo "✓ Extension built successfully"

# Alternative: manual build (for debugging)
manual-build: check-deps
	@echo "Building extension manually..."
	$(CXX) $(CXXFLAGS) $(INCLUDES) $(BINDING_SOURCE) $(CPP_SOURCES) -o $(TARGET) $(LIBS)
	@echo "✓ Manual build completed"

# Install in development mode
install-dev: extension
	@echo "Installing in development mode..."
	$(PIP) install -e .
	@echo "✓ Package installed in development mode"

# Install package
install: 
	@echo "Installing package..."
	$(PIP) install .
	@echo "✓ Package installed"

# Build wheel for distribution
wheel: check-deps
	@echo "Building wheel..."
	$(PYTHON) setup.py bdist_wheel
	@echo "✓ Wheel built in $(DIST_DIR)/"

# Build source distribution
sdist: check-deps
	@echo "Building source distribution..."
	$(PYTHON) setup.py sdist
	@echo "✓ Source distribution built in $(DIST_DIR)/"

# Test the Python API
test: extension
	@echo "Running Python API tests..."
	$(PYTHON) test_python_api.py
	@echo "✓ Tests completed"

# Quick test (basic functionality)
test-quick: extension
	@echo "Running quick functionality test..."
	$(PYTHON) -c "import option_pricing_py as op; op.set_seed(42); print('✓ Import successful')"
	$(PYTHON) -c "import option_pricing_py as op; price = op.barrier.price(100, 100, 1, 0.05, 0.2, 120, 0, 'up_and_out', 'call', 'closed_form'); print(f'✓ Barrier option price: {price:.6f}')"
	@echo "✓ Quick test passed"

# Performance benchmark
benchmark: extension
	@echo "Running performance benchmark..."
	@$(PYTHON) -c "\
import option_pricing_py as op; \
import time; \
print('Performance Benchmark:'); \
op.set_seed(42); \
start = time.time(); \
[op.barrier.price(100, 100, 1, 0.05, 0.2, 120, 0, 'up_and_out', 'call', 'closed_form') for _ in range(100)]; \
barrier_time = (time.time() - start) * 10; \
print(f'Barrier pricing: {barrier_time:.2f} μs per call'); \
greeks_calc = op.barrier.Greeks(100, 100, 1, 0.05, 0.2, 120, 0, 'up_and_out', 'call', 10000); \
start = time.time(); \
all_greeks = greeks_calc.calculate_all(); \
greeks_time = (time.time() - start) * 1000; \
print(f'Greeks calculation: {greeks_time:.1f} ms');"

# Clean build artifacts
clean:
	@echo "Cleaning build artifacts..."
	rm -rf $(BUILD_DIR) $(DIST_DIR) *.egg-info
	rm -f option_pricing_cpp*.so option_pricing_cpp*.pyd
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -delete
	@echo "✓ Clean completed"

# Install requirements
install-requirements:
	@echo "Installing requirements..."
	$(PIP) install -r requirements.txt
	@echo "✓ Requirements installed"

# Development setup (install requirements + dev install)
setup-dev: install-requirements install-dev
	@echo "✓ Development environment setup complete"

# Uninstall package
uninstall:
	@echo "Uninstalling package..."
	$(PIP) uninstall -y option-pricing-cpp
	@echo "✓ Package uninstalled"

# Lint Python code
lint:
	@echo "Linting Python code..."
	$(PYTHON) -m flake8 *.py --max-line-length=100 --ignore=E501,W503 || echo "flake8 not installed"
	$(PYTHON) -m pylint *.py --disable=C0301,C0103,R0903,R0913 || echo "pylint not installed"

# Help target
help:
	@echo "Available targets:"
	@echo "  all           - Build extension (default)"
	@echo "  extension     - Build C++ extension using setuptools"
	@echo "  manual-build  - Build extension manually (for debugging)"
	@echo "  install       - Install package system-wide"
	@echo "  install-dev   - Install in development mode"
	@echo "  wheel         - Build wheel for distribution"
	@echo "  sdist         - Build source distribution"
	@echo "  test          - Run comprehensive tests"
	@echo "  test-quick    - Run quick functionality test"
	@echo "  benchmark     - Run performance benchmark"
	@echo "  setup-dev     - Complete development environment setup"
	@echo "  clean         - Clean build artifacts"
	@echo "  lint          - Lint Python code"
	@echo "  uninstall     - Uninstall package"
	@echo "  help          - Show this help"

# Phony targets
.PHONY: all extension manual-build install install-dev wheel sdist test test-quick \
        benchmark clean install-requirements setup-dev uninstall lint help check-deps

# Print build information
info:
	@echo "Build Configuration:"
	@echo "  Python: $(shell $(PYTHON) --version)"
	@echo "  Compiler: $(CXX)"
	@echo "  Flags: $(CXXFLAGS)"
	@echo "  Includes: $(INCLUDES)"
	@echo "  Target: $(TARGET)"
	@echo "  Sources: $(CPP_SOURCES) $(BINDING_SOURCE)"