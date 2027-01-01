#!/usr/bin/env bash
set -eu

echo "== Check recursive mass and unresolved Calgary families =="
python3 -m unittest research.shortest_x86.recipe_proof.test_mass
python3 -m optimization.x86 universe-mass --cuts 122
python3 -m optimization.x86 universe-mass

echo "== Check future profiles and recursive quotient synthesis =="
lean -DwarningAsError=true research/shortest_x86/futures/Futures.lean
python3 -m unittest research.shortest_x86.futures.test_profile
python3 -c 'open("/tmp/long-future","wb").write(bytes(65536)+b"Z")'
python3 -m optimization.x86 proof-search /tmp/long-future /tmp/future-proof --grammar state

echo "== Check standalone predictor synthesis =="
lean -DwarningAsError=true research/shortest_x86/generator/Generator.lean
lean -DwarningAsError=true research/shortest_x86/generator/Prices.lean
python3 -m unittest research.shortest_x86.generator.test_search

echo "== Check shared distribution rules =="
lean -DwarningAsError=true research/shortest_x86/generator/Rules.lean
lean -DwarningAsError=true research/shortest_x86/generator/SharedPrices.lean
python3 -m unittest research.shortest_x86.generator.test_rules

echo "== Check relabeling and standalone residuals =="
lean -DwarningAsError=true research/shortest_x86/generator/Relabel.lean
lean -DwarningAsError=true research/shortest_x86/generator/GeneratorMinimum.lean
lean -DwarningAsError=true research/shortest_x86/generator/ArchiveMinimum.lean
python3 -m unittest research.shortest_x86.generator.test_relabel
