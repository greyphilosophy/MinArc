# Predictor and transform pruning on full Calgary

The `branches` command visits a tree of hidden predictor families, routing
choices, update variants, picture transforms and initial mask encodings.
The menu has 21 predictor plans, two picture encodings per plan and two mask
loops per linked reader. Indices start at zero in manifest order. The first
picture has 18,253 logical bytes, the second 18,275. Each stores four fewer
bytes by using zero-initialized memory.

## What can be skipped

This is a warm search over pinned checkpoints. Each root has a measured
main length and a packed reader price for each picture transform. For a
subtree we add the lowest remaining main, reader, picture and loader costs
plus 37,781 seismic and 4,573 side bytes, subtracting four implicit zeros.
The minima may come from incompatible paths. The sum is a lower bound
and can never become the incumbent. A cut requires a complete checked
image whose (length, index) precedes or equals (bound, first index).

The optimizer never substitutes one partial predictor state for another.
It compares complete alternatives for one target. Within a predictor the
same forecast trace serves both raster alternatives. The extra mask loop
uses unsigned digit shifts and a bias of 185. It recovers exactly the same
inner program as the original loop for every pair in the exhaustive run.
The independent enumeration checks both handoffs byte for byte.

Pruning takes place before compiling and running discarded predictors
and before constructing discarded mask variants. It needs measured cost
metadata from an earlier build. It does not eliminate the cost of obtaining
prices for previously unseen models. With stale or unknown prices, rebuild
the manifest and exhaustive evidence before applying these bounds.

## Evidence

The live runs check all 14 corpus hashes and both upstream caches. For each
visited plan they compile the pinned model and regenerate all 18,022,496
forecasts, file numbers and outcomes. Each visited leaf must hand off its
expected inner ELF, decode the main stream against the regenerated trace,
infer 8,064 object decisions and re-encode exactly. Only the winning ELF
is required to reproduce the full corpus in this benchmark. No traces or
external selectors ship.

[BranchSearch.lean](BranchSearch.lean) proves componentwise admissibility,
the cut rule with first-index ties, digit properties and the finite minimum
by kernel reduction. Price measurements and native execution are empirical.
The proof concerns these 84 linked alternatives. The offline checker binds
the Lean price list to the manifest, replays the traversal and checks each
cut against every skipped reference price, with disjoint coverage.

| Search | Plans replayed | Image checks | CPU s | Elapsed s | Peak process KiB |
|---|---:|---:|---:|---:|---:|
| Exhaustive | 21 | 84 | 1564.225 | 1589.799 | 73344 |
| Pruned | 1 | 1 | 73.270 | 73.105 | 73280 |

Both selected index 41, plan 10 with picture 2 and the unsigned mask loop.
Ten cuts exclude 83 alternatives. The 571,259-byte result contains 1,080
loader and mask bytes, 13,241 packed reader bytes, 496,335 main bytes
including objects, 4,573 side bytes, 37,781 seismic bytes and 18,249 stored
picture bytes. The shortest main stream, plan 26 at 496,255 bytes, loses
because its reader costs more. The original mask loop on plan 10 costs
six extra bytes. All savings in size come from the available combinations.
Pruning changes the work required to select one.

Search timings cover corpus and cache validation, compilation, predictor
replay, arithmetic checks, executable handoffs and winner writes. They
include parent and child CPU. Runs overlapped on a shared machine. The
95.3% CPU reduction is an observation for these inputs. Earlier cache and
checkpoint production, development, packaging, CI and offline audit are
outside the search timings.

## Reproduction

Use Linux x86-64 with procfs, Python 3.11+, g++ with C++17 and Lean 4.19.
From research/shortest_x86 use the following commands.

```sh
python3 frontier_cli.py branches --audit
python3 frontier_cli.py branches --compare INPUT CALGARY NEW_DIRECTORY
chmod +x NEW_DIRECTORY/winner.run
python3 classes/verify_native.py NEW_DIRECTORY/winner.run CALGARY NEW_DIRECTORY/native.json
```

Omit `--compare` to use the frozen reference. INPUT contains signals, levels,
ID.h and ID-2.run and ID-3.run for each ID in branches.json. CALGARY holds
the files in research/calgary.sha256. The live mode compiles checkpoint code
and executes generated images. Use trusted inputs. The audit uses recorded
evidence only. Run proofs/check-v1.sh from the repository root for CI checks.

## Standalone replay and total CPU

The winning ELF exited zero and its stdout matched all 3,141,622 bytes.
The decoder used 1,672.123 CPU seconds (1,647.667 user and 24.456 system),
1,683.538 elapsed and 757,528 KiB peak RSS. Pruned selection plus this
decode used 1,745.393 CPU seconds. Two interrupted standalone attempts
on the 571,314-byte control and 571,259-byte candidate consumed another
122.697 and 139.127 CPU seconds respectively. Both received signal 9
before writing any output. Including those attempts and the exhaustive
reference, measured search and native CPU totaled 3,571.441 seconds.
An initial forecast probe separately reported 22.463 CPU seconds inside
the model. Native timing excludes the verifier's own input and output
checks. See branch_results.json for the individual receipts.
