#!/bin/bash

# Build script for Python API bindings
# This script checks dependencies and builds the C++ extension

set -e  # Exit on any error

echo "============================================================"
echo "C++ OPTION PRICING LIBRARY - PYTHON API BUILD SCRIPT"
echo "============================================================"

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

# Check if Python is available
echo "Checking Python installation..."
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 not found. Please install Python 3.6 or later."
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
print_status "Python found: $PYTHON_VERSION"

# Check Python version
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 6 ]); then
    print_error "Python 3.6+ required. Found: $PYTHON_VERSION"
    exit 1
fi

print_status "Python version is compatible"

# Check if pip is available
echo "Checking pip installation..."
if ! command -v pip3 &> /dev/null; then
    print_error "pip3 not found. Please install pip."
    exit 1
fi

print_status "pip3 found"

# Function to check if Python package is installed
check_python_package() {
    if python3 -c "import $1" 2>/dev/null; then
        print_status "$1 is installed"
        return 0
    else
        print_warning "$1 is not installed"
        return 1
    fi
}

# Check required Python packages
echo "Checking Python dependencies..."
MISSING_PACKAGES=""

if ! check_python_package "numpy"; then
    MISSING_PACKAGES="$MISSING_PACKAGES numpy"
fi

if ! check_python_package "pybind11"; then
    MISSING_PACKAGES="$MISSING_PACKAGES pybind11"
fi

if ! check_python_package "setuptools"; then
    MISSING_PACKAGES="$MISSING_PACKAGES setuptools"
fi

# Install missing packages
if [ ! -z "$MISSING_PACKAGES" ]; then
    echo "Installing missing packages: $MISSING_PACKAGES"
    pip3 install $MISSING_PACKAGES
    
    if [ $? -eq 0 ]; then
        print_status "Dependencies installed successfully"
    else
        print_error "Failed to install dependencies"
        exit 1
    fi
fi

# Check C++ compiler
echo "Checking C++ compiler..."
if ! command -v g++ &> /dev/null; then
    if ! command -v clang++ &> /dev/null; then
        print_error "No C++ compiler found. Please install g++ or clang++."
        exit 1
    else
        print_status "clang++ found"
        export CXX=clang++
    fi
else
    print_status "g++ found"
    export CXX=g++
fi

# Check C++ compiler version
CXX_VERSION=$($CXX --version | head -n1)
print_status "Compiler: $CXX_VERSION"

# Check if C++ source files exist
echo "Checking C++ source files..."
CPP_DIR="../cpp_implementation"

if [ ! -d "$CPP_DIR" ]; then
    print_error "C++ implementation directory not found: $CPP_DIR"
    exit 1
fi

REQUIRED_FILES=(
    "$CPP_DIR/option_utils.hpp"
    "$CPP_DIR/option_utils.cpp"
    "$CPP_DIR/barrier_options.hpp"
    "$CPP_DIR/barrier_options.cpp"
    "$CPP_DIR/lookback_options.hpp"
    "$CPP_DIR/lookback_options.cpp"
    "$CPP_DIR/asian_options.hpp"
    "$CPP_DIR/asian_options.cpp"
)

for file in "${REQUIRED_FILES[@]}"; do
    if [ ! -f "$file" ]; then
        print_error "Required C++ file not found: $file"
        exit 1
    fi
done

print_status "All required C++ files found"

# Check if binding source exists
if [ ! -f "python_bindings.cpp" ]; then
    print_error "Python bindings source not found: python_bindings.cpp"
    exit 1
fi

print_status "Python bindings source found"

# Clean previous builds
echo "Cleaning previous builds..."
rm -rf build/
rm -rf dist/
rm -rf *.egg-info/
rm -f option_pricing_cpp*.so
rm -f option_pricing_cpp*.pyd
print_status "Clean completed"

# Build the extension
echo "Building C++ extension..."
python3 setup.py build_ext --inplace

if [ $? -eq 0 ]; then
    print_status "Extension built successfully"
else
    print_error "Extension build failed"
    exit 1
fi

# Verify the extension was created
EXTENSION_FILE=$(find . -name "option_pricing_cpp*.so" -o -name "option_pricing_cpp*.pyd" | head -n1)
if [ -z "$EXTENSION_FILE" ]; then
    print_error "Extension file not found after build"
    exit 1
fi

print_status "Extension file created: $EXTENSION_FILE"

# Test the extension
echo "Testing the extension..."
python3 -c "
try:
    import option_pricing_cpp as cpp
    print('✓ C++ extension imports successfully')
    
    # Test basic functionality
    import option_pricing_py as op
    op.set_seed(42)
    price = op.utils.black_scholes_call(100, 100, 1, 0.05, 0.2)
    print(f'✓ Basic functionality test passed: BS call = {price:.6f}')
    
    print('✓ Python API ready for use')
    
except ImportError as e:
    print(f'✗ Import failed: {e}')
    exit(1)
except Exception as e:
    print(f'✗ Test failed: {e}')
    exit(1)
"

if [ $? -eq 0 ]; then
    print_status "Extension test passed"
else
    print_error "Extension test failed"
    exit 1
fi

# Success message
echo ""
echo "============================================================"
print_status "BUILD COMPLETED SUCCESSFULLY!"
echo "============================================================"
echo ""
echo "The Python API is now ready to use. Try these commands:"
echo ""
echo "  # Run quick examples:"
echo "  python3 examples.py"
echo ""
echo "  # Run comprehensive tests:"
echo "  python3 test_python_api.py"
echo ""
echo "  # Install in development mode:"
echo "  make install-dev"
echo ""
echo "  # Quick functionality check:"
echo "  python3 -c \"import option_pricing_py as op; print('API ready!')\""
echo ""
echo "For more information, see README.md"
echo ""

exit 0