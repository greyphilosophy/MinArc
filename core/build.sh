#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
for unit in fit tree payload mix run online decode errors bank; do
  dest=$unit
  if [ "$unit" = decode ]; then dest=restore; fi
  "${CXX:-g++}" -std=c++17 -O3 -fopenmp -s "$unit.cpp" -lz -o "$dest"
done
"${CXX:-g++}" -std=c++17 -O3 -fopenmp -s outcome/main.cpp -lz -o outcomes
