from setuptools import setup, Extension
from pybind11.setup_helpers import Pybind11Extension, build_ext
from pybind11 import get_cmake_dir
import pybind11
import os
import glob

# Define source files
cpp_dir = "../cpp_implementation"
source_files = [
    "python_bindings_simple.cpp",  # Our binding code - simplified version
    f"{cpp_dir}/option_utils.cpp",
    f"{cpp_dir}/barrier_options.cpp",
    f"{cpp_dir}/lookback_fdm.cpp",
]

# Define the extension module
ext_modules = [
    Pybind11Extension(
        "option_pricing_cpp",
        source_files,
        include_dirs=[
            # Path to pybind11 headers
            pybind11.get_include(),
            # Path to C++ headers
            cpp_dir,
        ],
        language='c++',
        cxx_std=17,
        define_macros=[('VERSION_INFO', '"dev"')],
    ),
]

setup(
    name="option_pricing_cpp",
    version="0.1.0",
    author="Option Pricing Team",
    author_email="",
    url="",
    description="High-performance C++ option pricing with Python bindings",
    long_description="Python API for C++ option pricing library supporting barrier, lookback, and Asian options with Monte Carlo, analytical, and finite difference methods.",
    ext_modules=ext_modules,
    extras_require={"test": "pytest"},
    cmdclass={"build_ext": build_ext},
    zip_safe=False,
    python_requires=">=3.6",
    install_requires=[
        "numpy>=1.15.0",
        "pybind11>=2.6.0",
    ],
)