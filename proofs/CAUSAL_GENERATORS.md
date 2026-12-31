# Causal intermediate generators

PR 64 found that each of 18 prototypes could be computed from three
terminals, but decoding those terminals first eliminated the original
advantage. This experiment restricts shared intermediates to what the
decoder already knows or what the encoder explicitly transmits. General
compares the new member with its current winner. Use `--generators` to
enable it. Existing defaults and old archive formats remain readable.

## Search and representation

The [encoder and reader](../optimization/generators.py) divide a chunk
into 64 KiB pages. A page chooses raw, the existing segmented encoder or
G mode 4. Mode 4 has a directed acyclic graph with vertices every 8 KiB
and an additional terminal at the exact end for a partial last block.
An edge covers 1, 2, 4 or 8 blocks without crossing the page boundary.
At each start the available history is the preceding 32 KiB of decoded
data within the chunk. Even across mixed page types, every path to the
same offset supplies exactly the same bytes. All five history-dependent
modes reject unavailable input. There is no target lookahead.

| Mode | Predictor or dictionary | Charge beyond record header |
| --- | --- | --- |
| 0 | Zero, ordinary raw DEFLATE | residual |
| 1 | Repeat previous block | residual |
| 2 | XOR of preceding two blocks | residual |
| 3 | Bitwise majority of preceding three blocks | residual |
| 4 | Extrapolate twice the last block minus its predecessor modulo 256 | residual |
| 5 | Raw DEFLATE initialized with up to 32 KiB of decoded history | residual |
| 6 | Byte ramp modulo 256 | origin, step and residual |
| 7 | Repeated eight-byte motif | motif and residual |

Each record has one control byte (high nibble span minus one, low nibble
mode) and a little-endian uint16 residual length. Parameters follow the
header. Prediction repeats to fill the span. The residual is raw DEFLATE
of bytewise XOR at level 6, or zero bytes for an exact match. Mode 5 uses
zero prediction with a preset dictionary. Oversize residuals are omitted.
The decoder bounds expansion and checks exact consumption. The existing
G tag costs one byte, each page header three, and a single-member archive
has another 88 bytes for the archive header and frame. No external
training state or optimization certificates are needed to decode.

## What the certificate covers

The shortest-path table minimizes total record bytes for each endpoint.
The encoder verifies every edge inequality and replays the selected
records. The benchmark recomputes shortest paths from the other end,
uses the prior reconstruction price table as an independent check on
page fallback costs, and removes each family in turn. The minimum is over
the measured General incumbent and the generated menu with the fixed
chunking, seed rules, DEFLATE implementation and page boundaries. It
does not cover arbitrary programs, other schedules, seeds or native fits.
[Lean](CausalGenerators.lean) proves prefix causality, the majority
identity, XOR reversal, the finite path certificate and the conditions
for a saving to survive member selection. Measured edge costs and codec
execution remain external evidence.

## Optimize the selected archive

Let A be the incumbent archive price and C the candidate archive price,
including all overhead. Optimize min(A,C) for fixed input and reader.
A strict win requires max(0,C+1−A) additional bytes saved on C. When
measuring a family's contribution, remove it and reoptimize every path.
If the price then becomes D, its graph contribution is D−C and its
archive contribution is min(A,D)−min(A,C). These contributions are not
additive. Local progress remains useful for discovery when archive
contribution is zero.

The [objective audit](../research/generator_objective.py) sorts bodies
by stored size and asks how many would have to change even if they became
free. This is a lower bound on the number of changed pages under fixed
framing. The audit also reports the price if just the promoted page
bodies became free. When that price still loses, improvements confined
to those bodies cannot change the archive winner. The time budget
constrains exploration separately from stored size.

## Full-corpus results

[Measurements](../evidence/causal-generators.json) use one 8 MiB chunk.
The graph price is independent of the other members.

| Input | Edges | Improved pages | Segmented | Mixed graph | Mode 64 | Mode 65 minimum | Still needed to win |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Calgary | 8031 | 46/48 | 1065552 | 1022574 | 622250 | 621806 | 400769 |
| Canterbury | 7192 | 25/43 | 600087 | 576684 | 328784 | 328243 | 248442 |

The mode-64 experiment reused the native finalist from weight-geometry.json.
The new search, automatic routing, record and G member decodes, reverse
audit, outer recovery and byte comparisons ran on both full inputs.
Identical winning native packets used the cached native reconstruction
with a checked reader hash. The later [mode-65 results](LEARNING_DYNAMICS.md)
arrived separately. We repriced the identical graph against those archives,
checked both archive hashes and compared both saved full native outputs
byte for byte again. Neither native fit nor native entropy decode was
rerun. Updated totals combine measurements rather than timing a cold run.

| CPU seconds | Generator including replay | Mode 65 staged encode plus generator | Native decode | Total including audits |
| --- | ---: | ---: | ---: | ---: |
| Calgary | 77.406 | 1366.809 | 285.955 | 1685.595 |
| Canterbury | 61.375 | 1115.280 | 90.434 | 1209.683 |

Totals include native verification, graph price audit and cached output
comparison. The earlier mode-64 totals replace the prior frame time with
the full measured selection time. Do not add both scenarios. Separate
research costs include the initial generator-only pilot (about 22 CPU
seconds combined) and trace probe (30.903 CPU seconds). Per-stage wall
times and process peaks are in the ledger where available. There is no
single cold wall time. The measured component inventory charges 982200
installed bytes, including a 205756-byte conventional reader subset or
230834 with the generated graph modules. Python, system libraries and
the OS are assumed present. Source growth for the three production files
is 6784 bytes. Neither winner sends any new bytes. These are General
archives with an installed reader, not self-extracting executables.

## Direction for search

Removing the dictionary costs 42867 and 23315 graph bytes. Removing
any single generator costs zero selected bytes. Even perfect replacements
for the largest 14 Calgary or 9 Canterbury page bodies cannot win under
this framing. Prefer changes that can reach the incumbent arithmetic
stream. For scheduling, estimate the expected positive reduction in
complete selected bytes per CPU second, subject to the search budget.
Keep byte size as the final criterion. Only a valid lower bound warrants
excluding a branch from a certificate.

The [trace probe](../research/dictionary_direction.py) checks all
20202864 labels of the Calgary ordinary-group mode-8 calibration trace.
Use the most recent matching four-byte context within 32 KiB and retire
its prediction after the first incorrect bit. Fit the mixture weight on
the first half by byte position, then freeze it. The chosen 1/256 saves
27.26 estimated bytes on the second half, or 26.26 after a hypothetical
one-byte selector. A 1/16 weight loses 203.53 gross bytes there. A positive
derivative at zero gives direction but does not set a safe step size.
This proxy omits arithmetic termination, any new reader and interactions
with mode 65. It contributes zero certified savings. Next test the hint
against the actual mode-65 probabilities and price the complete packet.

## Reproduction

Use the PR 63 reader and evidence for the cached replay. Put the two
concatenations and Calgary.events under cache, next to a work directory
containing weight.json (weight-geometry.json) and each corpus's .min
and .back files (archive and native reconstruction). Use a clean work
directory for each run. The pilot rows are historical inputs named
Calgary-pre.json and Canterbury-pre.json, optional for the report.
The dynamics directory contains each corpus's -dynamics subdirectory
with selected.mna and restored from the mode-65 experiment.

```sh
lean -DwarningAsError=true proofs/CausalGenerators.lean
python3 -m unittest optimization.test_generators
python3 -m research.bench_generators work
python3 -m research.generator_objective work/Calgary.json work/Canterbury.json
python3 -m research.dictionary_direction cache > work/direction.json
python3 -m research.generator_report work dynamics
# Cold check with the current native tools
python3 minarc.py compress cache/Calgary cal.mna --generators
python3 minarc.py decompress cal.mna cal.out
cmp cache/Calgary cal.out
```
