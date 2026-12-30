#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
for unit in fit tree payload mix run online decode errors bank; do
  dest=$unit
  if [ "$unit" = decode ]; then dest=restore; fi
  "${CXX:-g++}" -std=c++17 -O3 -fopenmp -s "$unit.cpp" -lz -o "$dest"
done
"${CXX:-g++}" -std=c++17 -O3 -fopenmp -s outcome/main.cpp -lz -o outcomes
for unit in measure propose charge replay select; do
  "${CXX:-g++}" -std=c++17 -O3 -fopenmp -s -I. "feedback/$unit.cpp" -lz -o "feedback/$unit"
done
