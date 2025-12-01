# Makefile for Option Pricing C++ Implementation
# Compiles all option pricing libraries and creates test executable

CXX = g++
CXXFLAGS = -std=c++17 -Wall -Wextra -O3 -march=native -ffast-math
DEBUG_FLAGS = -std=c++17 -Wall -Wextra -g -O0 -DDEBUG
INCLUDES = -I.
LIBS = -lm

# Source files
UTIL_SOURCES = option_utils.cpp
BARRIER_SOURCES = barrier_options.cpp barrier_greeks.cpp
LOOKBACK_SOURCES = lookback_options.cpp lookback_greeks.cpp lookback_fdm.cpp
ASIAN_SOURCES = asian_options.cpp asian_greeks.cpp
MAIN_SOURCE = main.cpp

# All source files
SOURCES = $(UTIL_SOURCES) $(BARRIER_SOURCES) $(LOOKBACK_SOURCES) $(ASIAN_SOURCES) $(MAIN_SOURCE)

# Object files
OBJECTS = $(SOURCES:.cpp=.o)

# Header files
HEADERS = option_utils.hpp barrier_options.hpp barrier_greeks.hpp \
          lookback_options.hpp lookback_greeks.hpp lookback_fdm.hpp \
          asian_options.hpp asian_greeks.hpp

# Target executable
TARGET = option_pricing_test

# Default target
all: $(TARGET)

# Build target executable
$(TARGET): $(OBJECTS)
	@echo "Linking executable..."
	$(CXX) $(CXXFLAGS) $(OBJECTS) -o $(TARGET) $(LIBS)
	@echo "Build completed successfully!"
	@echo "Run './$(TARGET)' to execute the test suite"

# Compile source files to object files
%.o: %.cpp $(HEADERS)
	@echo "Compiling $<..."
	$(CXX) $(CXXFLAGS) $(INCLUDES) -c $< -o $@

# Debug build
debug: CXXFLAGS = $(DEBUG_FLAGS)
debug: clean $(TARGET)
	@echo "Debug build completed!"

# Optimized release build
release: CXXFLAGS += -DNDEBUG -flto
release: clean $(TARGET)
	@echo "Release build completed!"

# Static library build
library: $(OBJECTS)
	@echo "Building static library..."
	ar rcs liboption_pricing.a $(filter-out main.o,$(OBJECTS))
	@echo "Static library 'liboption_pricing.a' created!"

# Shared library build
shared: CXXFLAGS += -fPIC
shared: $(OBJECTS)
	@echo "Building shared library..."
	$(CXX) -shared -o liboption_pricing.so $(filter-out main.o,$(OBJECTS)) $(LIBS)
	@echo "Shared library 'liboption_pricing.so' created!"

# Performance test build
perf: CXXFLAGS += -DNDEBUG -flto -fprofile-generate
perf: clean $(TARGET)
	@echo "Performance test build completed!"
	@echo "Run './$(TARGET)' to generate profile data, then run 'make perf-opt'"

# Performance optimized build (requires running perf build first)
perf-opt: CXXFLAGS += -DNDEBUG -flto -fprofile-use
perf-opt: clean $(TARGET)
	@echo "Performance optimized build completed!"

# Clean build artifacts
clean:
	@echo "Cleaning build artifacts..."
	rm -f $(OBJECTS) $(TARGET) *.a *.so *.gcda *.gcno
	@echo "Clean completed!"

# Install headers and library (requires sudo for system-wide installation)
install: library
	@echo "Installing to /usr/local..."
	sudo mkdir -p /usr/local/include/option_pricing
	sudo cp $(HEADERS) /usr/local/include/option_pricing/
	sudo cp liboption_pricing.a /usr/local/lib/
	sudo ldconfig
	@echo "Installation completed!"

# Uninstall
uninstall:
	@echo "Uninstalling from /usr/local..."
	sudo rm -rf /usr/local/include/option_pricing
	sudo rm -f /usr/local/lib/liboption_pricing.a
	sudo ldconfig
	@echo "Uninstallation completed!"

# Run tests
test: $(TARGET)
	@echo "Running test suite..."
	./$(TARGET)

# Test lookback finite difference method
test-lookback-fdm: lookback_fdm.o option_utils.o test_lookback_fdm.cpp
	@echo "Building and running lookback FDM test..."
	$(CXX) $(CXXFLAGS) $(INCLUDES) lookback_fdm.o option_utils.o test_lookback_fdm.cpp -o test_lookback_fdm $(LIBS)
	./test_lookback_fdm
	@echo "Lookback FDM test completed!"

# Run tests with timing
test-time: $(TARGET)
	@echo "Running timed test suite..."
	time ./$(TARGET)

# Memory check (requires valgrind)
memcheck: debug
	@echo "Running memory check..."
	valgrind --leak-check=full --show-leak-kinds=all ./$(TARGET)

# Code formatting (requires clang-format)
format:
	@echo "Formatting code..."
	clang-format -i *.cpp *.hpp
	@echo "Code formatting completed!"

# Dependency generation
deps:
	@echo "Generating dependencies..."
	$(CXX) -MM $(SOURCES) > Makefile.deps

# Documentation generation (requires doxygen)
docs:
	@echo "Generating documentation..."
	doxygen Doxyfile
	@echo "Documentation generated in docs/ directory"

# Benchmark build (optimized for benchmarking)
benchmark: CXXFLAGS += -DNDEBUG -flto -fomit-frame-pointer -funroll-loops
benchmark: clean $(TARGET)
	@echo "Benchmark build completed!"

# Help target
help:
	@echo "Available targets:"
	@echo "  all         - Build default executable (optimized)"
	@echo "  debug       - Build debug version"
	@echo "  release     - Build optimized release version"
	@echo "  library     - Build static library"
	@echo "  shared      - Build shared library"
	@echo "  perf        - Build for performance profiling"
	@echo "  perf-opt    - Build with profile optimization"
	@echo "  benchmark   - Build optimized for benchmarking"
	@echo "  test        - Run test suite"
	@echo "  test-time   - Run timed test suite"
	@echo "  test-lookback-fdm - Test lookback finite difference method"
	@echo "  memcheck    - Run memory check with valgrind"
	@echo "  format      - Format code with clang-format"
	@echo "  docs        - Generate documentation"
	@echo "  install     - Install library system-wide"
	@echo "  uninstall   - Remove system-wide installation"
	@echo "  clean       - Clean build artifacts"
	@echo "  help        - Show this help message"

# Include dependencies if they exist
-include Makefile.deps

# Phony targets
.PHONY: all debug release library shared perf perf-opt clean install uninstall \
        test test-time test-lookback-fdm memcheck format docs benchmark help deps

# Print compilation info
info:
	@echo "Compiler: $(CXX)"
	@echo "Flags: $(CXXFLAGS)"
	@echo "Sources: $(SOURCES)"
	@echo "Objects: $(OBJECTS)"
	@echo "Target: $(TARGET)"