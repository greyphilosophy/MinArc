# Discovering a second prediction stage on Calgary

This is a bounded architecture search in the x86-64 optimizer. The given
input is MinArc's hidden-feature checkpoint. The objective is the complete
length of a standalone Linux x86-64 executable. No probabilities, contexts,
weights or code from a competing decoder enter the search.

## Search language

1. Generate row keys from a constant, the current byte prefix, the prefix
   XOR teacher failures, or the prefix XOR decoded history. Keep eight bits.
2. Choose incoming edges independently. One edge exposes the 16 bank dot
   products before summation so a second stage can weight them separately.
   A fixed alternative routes the vector to seven additive banks indexed by
   constant, file, prefix, history, failures, order and confidence × depth.
3. The other edge makes a byte distribution available as a binary tree.
   Each step uses the signed imbalance of the two child counts with one
   pseudocount per child. Counts change after each observed bit. This is
   a shared distribution over main-stream bytes, with optional contextual
   calibration. It does not predict a separate 256-way vector for each key.
4. Emit an online residual stage for each nonempty choice. Add its dot
   product to the clamped upstream correction and clamp again before
   converting to arithmetic frequencies. Update the active rows with
   (bit − final probability) × feature × step. Try 1/1024 and 1/256.
   The upstream learner retains its own errors. Both sides start from zero.
5. Include the unchanged graph. Cross all 27 with raster units 3 and 2
   from the relational experiment. Compile, compress and measure each
   actual reader with its corresponding streams. The program structure
   carries the model choice. There is no selector or serialized training set.

The grammar supplies the operators and the seven-bank alternative. Search
selects connectivity, row expression, learning step and picture rule. The
base features, upstream training schedule, output nonlinearity, loader and
compiler are fixed. This tests independent discovery inside a particular
grammar. It cannot identify Szewczyk's internal architecture or assign
causal shares of the 10,277-byte historical difference.

## Validation

Rank on the first 262,144 cached decisions (book1) by inclusive interval
bits emitted plus pending bits before termination. First minimum in each
family goes first. This screen is deliberately only an ordering heuristic.
Then score every graph on all 18,022,496 events. Remove the label from
the cached signal before forecasting. Check the 8,064 implied obj2 bits
against the source, update on them too, and read back the arithmetic
stream against the full probability trace. The cache contains raw upstream
features and PPM levels. The generated learner runs afresh for each graph.

Compare all expanded inner images byte for byte at the loader handoff
using the rate_synthesis verifier. Only the minimum needs a complete
native replay. That separate test uses the unmodified ELF and an empty
environment, checks exit and stderr, and compares the entire output and
each of 14 files to the input bytes and pinned hashes.

Architecture.lean proves bounds for the row keys, tree accounting, acyclic
layer order, a separation result for vector inputs, state synchronization
assuming inverse steps, abstract update properties and size accounting.
Ledger.lean checks enumeration, family minima, full cross-product coverage,
membership and minimum price by reduction. The proofs take measured
lengths as inputs. C++ code generation, floating point, toolchain,
ELF execution and timing are empirical. The certificate covers this
specific grid and checkpoint only.

## Reproduce

From research/shortest_x86 with Python 3.11+, GCC/G++ 14.2, GNU ld,
Linux procfs and Lean 4.19.0, run the following checks without the corpus.

```sh
python3 frontier_cli.py architecture
cd architecture
python3 test_architecture.py
lean -DwarningAsError=true -o Architecture.olean Architecture.lean
LEAN_PATH=. lean -DwarningAsError=true Ledger.lean
```

For a rebuild, from research/shortest_x86 run

```sh
python3 frontier_cli.py architecture CONTROL CALGARY CACHE NEW_DIRECTORY
```

Supply MinArc-Calgary-571320-Hidden.run (SHA-256 in pack.py), lowercase
Calgary files in manifest order and the #65 signals and levels cache.
The external MinArc-Rate-Synthesis.zip contains the probe image for
rate_synthesis/recapture.py if the cache must be rebuilt. The cache and
checkpoint are external prerequisites. The optimizer checks their hashes
and regenerates the seed sources and packet. It refuses a changed control.
Use only trusted inputs. The command executes generated native code.
The output directory must be new. It contains the generated sources,
each ID/unit/winner ELF, report.json, native.json and Ledger.lean.
The report's winner specifies the subdirectory. The verifier copies the
ELF and sets executable permission on the temporary copy. To check a new
ledger, invoke Lean on its path with LEAN_PATH pointing to this directory
after building Architecture.olean.

## Measurements

The shortlist was 0, 3, 10, 18 and 26. It found the eventual minimum
after ten links. Exhausting the remaining 44 changed two family winners
but left the global choice within this grid unchanged. The lowest prefix
cost alone (95,707 bits for graph 26) would have picked a larger reader.
The runner-up, 9/2 at 571,273 bytes, changes only the rate to 1/1024.

| Best in family | ID/unit | Main | Raster | Packed reader and header | Complete ELF |
|---|---|---:|---:|---:|---:|
| Starting checkpoint | 0/3 | 496391 | 18275 | 13218 | 571320 |
| Unchanged predictor | 0/2 | 496391 | 18253 | 13210 | 571290 |
| Prefix distribution | 5/2 | 496386 | 18253 | 13264 | 571339 |
| Score vector | 10/2 | 496335 | 18253 | 13241 | **571265** |
| Both inputs | 17/2 | 496344 | 18253 | 13289 | 571322 |
| Seven banks | 26/2 | 496255 | 18253 | 13348 | 571292 |

Each includes 37,781 seismic and 4,573 side bytes. The physical loader
is 1,086 bytes. Four final zero bytes of the logical raster stream are
supplied by the mapped segment, so add 1,082 when using the table. The
packed region already includes the 4,800 raw seismic header bytes,
compiled code, constants, masks and alignment. Working memory is separate.
The new learner uses one row of 16 online weights, no routing table and
a 1/256 step. Holding the raster rule fixed saves 56 main bytes for
31 extra packed bytes, a net 25. Changing the raster rule on the original
predictor saves 30 more. The seven-bank model buys another 80 main bytes
at a cost of 107 packed bytes relative to the winner.

Costs in report.json are [wall, user, system] seconds for the process
and reaped children. Per-build costs are included in the aggregate.
The measured run screened 25 plans then two more, linked the first ten
and then exhausted the other 44. The CLI performs the same operations
in a single pass, removing each large trace after pricing both variants.

| Stage | CPU seconds |
|---|---:|
| Bootstrap and input checks | 1.065 |
| Compile and screen | 73.364 |
| All full forecasts and interval checks | 1177.700 |
| Raster regeneration | 38.452 |
| First ten links | 35.078 |
| First ten handoffs | 3.384 |
| Other 44 links, handoffs and orchestration | 460.924 |
| Warm search | **1789.967** |

Summed stage wall time was 1850.950 s. Running both Lean files took
22.361 CPU s (25.379 wall). The reused cache has a separate historical
recapture cost of 3565.372 CPU s (4768.701 wall). This is a warm
benchmark from a supplied executable, excluding prior checkpoint search,
environment setup, CI and development. Four exploratory links outside
the grid used 42.622 CPU s. An interrupted pilot and a SIGKILL during
an initial native run have no complete CPU receipts. These numbers do
not represent all development CPU time.

The successful native replay matched 3,141,622 bytes and all 14 files
(native.json). The child used 1470.911 CPU s and peaked at 757,696 KiB.
With verification it cost 1471.126 CPU s and 1490.177 wall s. Search plus
verified replay cost 3261.093 CPU s. Final local regression and CLI audit
used 1.059 CPU s. A second killed replay consumed another 837.292 CPU s,
excluded from the successful run. The winning executable SHA-256 is
`c5f33fe172bc865ff6cf925c3897791903b96aa89ead0b5996e52cf278d64c5e`.

See [Plan 26 expression sharing](SHARING.md) for linked cost extraction and a cutoff during packing.
