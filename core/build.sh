#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
for unit in fit tree payload mix run online decode errors bank spatial; do
  dest=$unit
  if [ "$unit" = decode ]; then dest=restore; fi
  "${CXX:-g++}" -std=c++17 -O3 -fopenmp -s "$unit.cpp" -lz -o "$dest"
done
"${CXX:-g++}" -std=c++17 -O3 -fopenmp -s outcome/main.cpp -lz -o outcomes
for unit in measure propose charge replay select; do
  "${CXX:-g++}" -std=c++17 -O3 -fopenmp -s -I. "feedback/$unit.cpp" -lz -o "feedback/$unit"
done
"${CXX:-g++}" -std=c++17 -O3 -ffp-contract=off -fopenmp -s joint.cpp -lz -o joint
"${CXX:-g++}" -std=c++17 -Os -ffp-contract=off -DJX_READ -fopenmp -s joint.cpp -lz -o joint_read
"${CXX:-g++}" -std=c++17 -O3 -s -Ihurwitz -I../research/shortest_x86/hurwitz hurwitz.cpp -o hurwitz_codec

for profile in 0 1 2 3 4; do
  for mode in encode decode; do
    flags=()
    if [[ $mode == encode ]]; then flags+=(-DENCODE); fi
    "${CXX:-g++}" -std=c++17 -O3 -ffp-contract=off -DGENERAL_STREAM -DPROFILE="$profile" \
      "${flags[@]}" general_neural.cpp -o "neural_${mode}_$profile"
  done
done
