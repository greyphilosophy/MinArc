#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export LEAN_PATH="$work"
lean -DwarningAsError=true -o "$work/Grouping.olean" Grouping.lean
lean -DwarningAsError=true -o "$work/Floor.olean" Floor.lean
lean -DwarningAsError=true CheckScan.lean
lean -DwarningAsError=true Prices.lean
