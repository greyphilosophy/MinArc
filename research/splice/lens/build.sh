#!/bin/bash
set -eu
src=$(realpath "$1")
cd "$(dirname "$0")"
python3 adapt.py "$src" >probe.cpp
g++ probe.cpp -O3 -march=westmere -std=c++20 -mcmodel=medium -fopenmp -ffp-contract=off -fno-math-errno -fno-tree-pre -funroll-loops -includebits/stdc++.h -o probe
