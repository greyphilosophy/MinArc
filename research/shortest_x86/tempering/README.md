# Annealing Calgary's record boundaries and post-mixer

This opt-in x86-64 optimizer starts from the PR 99 seed and reconstructs
PR 116's compact schedule 7. Its primary objective is the length of the
standalone ELF. All training and selection here are on Calgary. These
results say nothing about held-out compression.

## Where the savings came from

| Physical component | PR 116 | First minimum | Change |
|---|---:|---:|---:|
| Main arithmetic stream | 496323 | 496323 | 0 |
| Seismic samples | 37693 | 37467 | −226 |
| Breaks | 4573 | 4573 | 0 |
| Picture | 18249 | 18249 | 0 |
| Packed reader, tables, constants and seismic headers | 13254 | 13307 | +53 |
| Loader and masks | 1080 | 1080 | 0 |
| **Total** | **571172** | **570999** | **−173** |

The 4800 header bytes already appear in the packed region. The loader
supplies four implicit picture zeros. Counting either twice would distort
the comparison. Each link extracts and checks the inner ELF. Every new
seismic stream also passes a separate 102400-byte encode/decode comparison.

The [champion inventory](../champions/README.md) motivated two experiments.
Keep the record structure from the Mills-style reader. Borrow the idea of
annealing parameters from Szewczyk's forum description. Our implementation
uses recursive least squares with a covariance matrix. It does not reproduce
the private Gauss-Seidel predictor, the final contest entry, or its settings.
Several different hypotheses can explain the same compressed size.

* A header resets the error width and the following segment starts a
  fresh predictor. Score sample probabilities between resets while keeping
  the 25 header positions and record lengths intact. Anneal up to four
  segments per record with moves for order, forgetting, splitting, merging
  and shifting boundaries. Recombine these candidates with estimated
  penalties for extra or hard-to-describe parameters. Shared decoder costs
  and final ANS rounding still require a whole-image measurement.
* Refit the prior, residual scale, memory, cap and starting width once the
  segmentation changes. The final shared settings use a diagonal of
  2⁻²⁴, scale parameter 2.8, memory 8, cap 14 and initial width 2048.
  Allow up to 64 taps. A per-header alternative stored two parameters in
  otherwise unused fields, but its packed decoder was more expensive.
* Rescore 24 schedules under the shared settings. Apply local penalties for
  irregular lengths, odd orders and memory values. Finally price a single
  record change at a time using actual executable bytes. Accept only strict
  improvements. This last pass tried 31 substitutions and took the first
  schedule from 571002 to 570999.
* Separately anneal a ten-coordinate post-mixer on the pinned teacher
  traces. Vary the history mask, miss routing, correction width, four
  learning rates, two rate masks and projection gain. The search moves
  the number of active correction terms. Hidden storage stays fixed.
  This is a bounded extension of the existing mixer.
* Screen 240 proposals on 262144 outcomes, rescore 31 parameter sets on
  2097152 outcomes, then compile nine finalists and compare their prefix
  losses with the dynamic probe. Recode all 18022496 decisions with the
  existing implied-bit rules and check the arithmetic round trip. The
  two joint proposals lost 175 and 176 bytes in the transposed layout
  despite gaining about 115 bits each on the short prefix. The best
  single-coordinate alternatives saved one byte on the original schedule.
  On the final schedule each saved one main byte and cost one packed byte.

## Measured universe

| Ledger | Builds | Smallest ELF |
|---|---:|---:|
| [Narrow orders](grid.json) | 12 | 571081 |
| [Wider orders and pooled choices](large.json) | 12 | 571046 |
| [Narrow refinement](rf28.json) | 12 | 571056 |
| [Wide refinement](rf64.json) | 12 | 571032 |
| [Reset parameters](headers.json) | 12 | 571038 |
| [Shared settings and array capacities](global.json) | 18 | 571025 |
| [Rescored records](pool.json) | 16 | 571014 |
| [Regularized refinement](retune.json) | 12 | 571001 |
| [Post-mixer](results.json) | 18 | 571171 |
| [Joint builds](cross.json) | 24 | 571015 |
| [Single-record descent](descent.json) | 31 | 570999 |
| [Final joint builds](finish.json) | 4 | 570999 |

[Tempering.lean](Tempering.lean) covers index bounds, update order,
boundary conservation, additive cost comparisons and physical accounting.
[Minimum.lean](Minimum.lean) proves the minimum over the 183 measured
triples. Four distinct ELF hashes tie. Select the first by ledger order.
Lean treats the measurements as inputs. It neither verifies the C++
compiler nor proves that the heuristic search exhausted the grammar.
The [audit](audit.py) reconstructs the choices and checks the generated
Lean ledger and receipts. Native verification applies to the selected
binary. Other builds have component checks only unless explicitly replayed.

## Reproduction

Use Linux x86-64, GCC 14.2, Python 3.12 and Lean 4.19. Run from the repo
root with a fresh directory for each build. SEED is the PR 99 571239-byte
ELF with SHA-256
`0fd507cecf2ec2902b5c21814238b046a96fe334e8a1005fc216c463cfdded6c`.
CALGARY holds the 14 originals in [the manifest](../../calgary.sha256).
Only bench needs the signals and levels files with the digests in
[branch_search.py](../classes/branch_search.py). The optimizer checks
these digests before running the main search. Keep work directories
private because they contain the corpus and executable payloads.

```sh
tool=research/shortest_x86/frontier_cli.py
python3 "$tool" tempering audit
python3 "$tool" tempering build NEW_DIR SEED CALGARY
python3 "$tool" tempering native ANOTHER_DIR SEED CALGARY
python3 "$tool" tempering bench EXPERIMENT_DIR SEED CALGARY CACHE
python3 -m unittest research.shortest_x86.tempering.test_tempering
```

Build reconstructs the selected ELF and checks its hash. Native adds an
independent run in an empty temporary directory with a cleared environment,
closed input and byte comparison against the concatenated originals.
Bench regenerates the bounded search and compares linked hashes. Digest
mismatches indicate a different toolchain, input or experiment and fail
the comparison. No binaries or teacher traces are distributed here.

## Independent verification and cost

[The selected image](native.json) reproduced all 3141622 bytes in 971.384
wall seconds with 942.417 CPU seconds and 757712 KiB peak child RSS. Its
SHA-256 is `fa6bf07b5f97f706296aab99e812a50f8498e3a0baaa9866bc9d5300f188b118`.
[The new build](build.json) matches that digest. The [PR 116 control](control.json),
[571032-byte build](wide_native.json), and [571001-byte build](refit_native.json)
also passed unmodified. All four output hashes equal
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
A separate regression pass reproduced 24 linked hashes after factoring
the pricing code.

Run `python3 -m research.shortest_x86.tempering.cost` to sum the ledger.
The measured work used 6249.632 CPU seconds including reference and final
builds, the 183-image search, four native executions and the regression pass.
The sum includes parent CPU and waited children's user and system time.
Nested screen and pair timings are already included. Wall intervals overlap.
This is a lower bound on research CPU. It excludes existing seed and shared
cache production, a duplicate pilot prefix screen, exploratory compilation
and failed development probes without receipts, routine tests, Lean and CI.
No search traces, fitted tables or executables are needed at run time
apart from the single selected ELF.
