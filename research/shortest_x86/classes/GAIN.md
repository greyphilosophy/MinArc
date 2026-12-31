# Conditional gain on full Calgary

The optimum stays **571,259 bytes**. Seven distinct programs tie. The
published control wins the tie. The gain ranking costs more CPU here,
so ordinary `branches` keeps its previous order.

## Search

The [screen](gain.cpp) reads the same hashed signals as branch search.
It samples the first 262,144 decisions and accumulates through all
18,022,496 for a second ranking. Both include the same prefix. Label
bits are removed from the current forecast. Histories, mistakes and
binary prefix counts update only after scoring. Outcomes are used in
the optimizer, never supplied as decoder features.

1. Sum the eight teacher votes into a Hamming weight v. The first two
   Krawtchouk features are (8−2v)/8 and ((8−2v)²−8)/56. These pool
   singleton and pair parities. They proxy the costlier bank direction.
2. For the mass feature and both parity features accumulate the Bernoulli
   residual score and Fisher matrix in each of four key spaces. Add
   1,024 or 256 to the diagonal as a proxy for inverse step size.
   Use the Schur complement to remove the mass direction.
3. Apply a rank-one Woodbury downdate to the inverse bank block.
   The [tests](test_gain.py) compare the combined gain against an
   independent dense inverse. The estimates assume a frozen local model.
4. Use two-factor Möbius inversion to separate the joint gain from the
   two singleton gains. The seven-bank graph uses the global bank proxy.
5. Convert half the quadratic improvement from nats to bits and subtract
   eight times the change in packed reader, raster and loader bytes.
   Scale the prefix estimate by the decision count ratio. Smallest
   predicted net cost goes first.

These equations rank existing decoder choices. They introduce no reader
instructions or transmitted weights. The ranking uses already measured
packed sizes. It cannot estimate unseen code costs. Only the original
admissible byte bound can prune, regardless of prediction error.

## Physical benchmark

Repriced all 42 supplied files and their 42 positional versions, checking
the full SHA-256 values against the previous exhaustive run. Each policy
regenerated and checked the shortlisted predictors from signals and PPM
levels, verified actual loader handoffs, checked 8,064 implied bits and
reconstructed each visited arithmetic stream. Costs are fresh per policy.

| Order | Predictor IDs replayed | CPU s | Wall s |
|---|---|---:|---:|
| Existing lower bound | 10 | 47.768 | 86.117 |
| Prefix gain | 12, 10 | 96.924 | 141.550 |
| Full gain | 12, 9, 10 | 98.507 | 116.299 |

The [live measurements](gain_evidence/live.json) include input validation,
compilation and losing visits. Both gain schedules share one additional
23.341 CPU s screen (32.073 wall), including cache validation, bias
search and seven handoff checks. Physical repricing took 0.243 CPU s.
Lean took 11.252 CPU s (29.326 wall). Measurements sum user and system
CPU in each phase and waited-for children. Wall times overlap.

With picture 2, positional masks, constant key and the faster step, the
unchanged graph costs 571,284 bytes, mass 571,349, bank scores 571,259
and both 571,327. The realized interaction is +3 bytes. At the slower
step the interaction is −3. The proxy misses some training dynamics.

The positional winner uses a fixed-size bias immediate and a 76-symbol
mask table. Scanning all 256 biases yielded seven with the minimum nine
escapes. Each of those seven linked images passed a handoff comparison
to the same inner program. Six add new files beyond the original 84.
Wider tables require layout changes and are outside the certificate.

The [Lean model](Gain.lean) checks cleared-denominator identities, the
Krawtchouk recurrence, Möbius recovery, MDL break-even, safe pruning and
bias reversal. The [finite certificate](gain_evidence/Ledger.lean) proves
the minimum and tie count on the measured ledger. It assumes those prices
and does not verify floating point, machine code or global optimality.

## Reproduction

From research/shortest_x86 with Python 3.11+, Linux x86-64, GCC 14,
seccomp user notification and Lean 4.19.0, run the following commands.

```sh
python3 frontier_cli.py gain --audit
(cd classes && python3 -m unittest test_gain test_branch_search)
lean -DwarningAsError=true classes/Gain.lean
lean -DwarningAsError=true classes/gain_evidence/Ledger.lean
python3 frontier_cli.py gain INPUTS CALGARY MinArc-Calgary-571259.run NEW_DIRECTORY
```

INPUTS contains the extracted inputs from MinArc-Predictor-Branches.zip,
including signals, levels, 21 generated headers and 42 images. Only run
trusted inputs. The [evidence](gain_evidence/gain.json) records scores,
bounds, visited files and full prices. This experiment starts with those
inputs and the existing checkpoint. Historical capture and generation,
toolchain setup, staging, development, regression reruns and CI are outside
the warm benchmark. No cache or external reader is needed by the ELF.

## Verification and cost boundary

The selected ELF includes 1,080 loader and mask bytes, 13,241 packed
reader bytes, 496,335 main bytes, 37,781 seismic bytes, 4,573 side
bytes and 18,253 picture bytes. Four trailing zeros are implicit in
the ELF mapping. There is no separate plan tag or external weight file.

The [verification record](gain_evidence/verified.json) distinguishes two runs.
A fresh standalone attempt stopped during memory pressure after 451.877
CPU s (577.140 wall, peak 620,752 KiB). It supplied no output evidence.
The winner was compared byte for byte against the supplied winner and
the newly transformed file from predictor 10, picture 2. Its SHA-256
matches the [earlier standalone comparison](branch_results.json), which
exited successfully and verified all 3,141,622 bytes. The current run
independently checked every input file against the 14-file Calgary
manifest and its concatenation against that receipt. This reuses prior
native evidence for the identical program. The earlier native child
used 1,672.123 CPU s and 757,528 KiB peak RSS. The reproduction command
performs a fresh standalone comparison.

The measured warm phases cost 278.035 CPU s before the native attempt.
Including the interrupted run and the 0.182 CPU s identity check gives
**730.094 CPU s**. Historical replay CPU is excluded. Adding it once
would give 2,402.217 CPU s. Peak memory is reported per process, without
summing overlapping phases. Tests and CI are outside these totals.
