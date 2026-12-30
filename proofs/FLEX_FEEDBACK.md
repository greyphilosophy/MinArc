# General with a shared tree and adaptive feedback

Build with `bash core/build.sh`. The default command and decoder are unchanged.
Use `--global-tree` to compete with one whole-input Joint 2 fit, or
`--feedback` to include that fit and both adaptive replays. Both flags leave
OCM1 enabled unless the caller sets `--general-only`.

```sh
python3 minarc.py compress input result.min --feedback -j 1
python3 minarc.py decompress result.min recovered
cmp input recovered
lean -DwarningAsError=true proofs/FlexFeedback.lean
python3 test_flex_feedback.py
```

The global path uses the same fitter as the regular path. It shares a single
tree across all 64 MiB native regions, retaining the native predictor resets.
For one ordinary chunk the encoder keeps the original Joint 2 packet before
OCM1 competition and reuses it. For multiple chunks it fits the entire source
again. The whole-file fit supports 81 bytes through 1 GiB, subject to the
existing work queue limit. Very small and constant cases can skip fitting.
The mode is opt-in because fitting, measurement and replay can be expensive.
Only use trusted inputs and archives. Large files can require several GiB
of memory and temporary storage.

## How the second pass works

The five tools in `core/feedback` adapt the original MinArc FlexFeedback
experiment. They consume only locally generated packets and intermediate
files. The baseline must be an Aspen FJX2 packet using the full adaptive
mixer (mode 3) in every region. Missing eligibility is recorded in the
receipt. A literal, alternate model or mode remains eligible in the
ordinary search.

1. Decode that packet, compare the result to the source digest and charge
   the original tree. Collect terminal counts, log losses and the first two
   derivatives of log loss with respect to a frozen log-odds shift.
2. Mix the resulting effective counts with raw counts at weight 0.75.
   Refit or prune at depth 12 or deeper with penalty 0.64 per model bit.
3. Re-encode the proposed tree and payload. Compare corresponding subtrees
   using charged tree bits and observed adaptive loss. Replay the resulting
   splice from scratch because state changes can affect later forecasts.
4. Compare complete archives. A strict improvement must pass the existing
   decoder and match the source digest before replacing the current winner.
   A tie keeps the incumbent. The 48-byte MNP1 header and 40-byte frame
   include the input length and digest, span bound and packet digest.
   No new decoder or external model is needed.

The Lean file proves byte break-even conditions, nonnegative curvature,
additivity of the quadratic score and minimum size with conditional
round-trip preservation for a finite list of complete encodings. It does
not verify C++, the numerical approximation, or global optimality.

## Corpus experiment

Run `python3 -m research.bench_flex INPUT NEW_WORK_DIR` separately on the
concatenated raw bytes of each corpus. Use sorted filenames from
`research/calgary.sha256` (14 files) or the Canterbury entries in
`evidence/historical-files.csv` in CSV order (11 files). Use the recorded
input hashes to check ordering. The harness is specific to these single-region
inputs. Each is smaller than 8 MiB. The default Joint 2 candidate and the
shared-tree candidate are therefore identical. The 1 MiB controls test the
effect of changing restart boundaries. These are stream benchmarks. File
names, a directory, the installed programs and external libraries are outside
the archive score. The harness checks all candidates by byte comparison.

## Measured results

| Complete stream archive, bytes | Calgary | Canterbury |
|---|---:|---:|
| Independent 1 MiB Joint 2 | 840,347 | 449,580 |
| Independent 1 MiB General with OCM1 | 669,375 | 370,204 |
| Shared Joint 2 | 811,415 | 440,016 |
| First feedback replay | 805,681 | 437,567 |
| Selective feedback replay | 803,440 | 435,137 |
| OCM1 | 654,357 | 362,468 |

For the two default-size streams, the encoder retains OCM1 in both
cases. The smaller Joint 2 results do not reduce the final output.
Compared with the independent Joint 2 fit, changing the chunk size also
changes predictor resets and framing. The savings cannot all be assigned
to tree sharing in isolation.

| CPU seconds | Calgary | Canterbury |
|---|---:|---:|
| Whole Joint 2 pack | 283.96 | 205.24 |
| Native OCM1 encode | 139.25 | 104.80 |
| Additional feedback tools | 238.24 | 212.50 |

The full-stream numbers are stage measurements with concurrent work on a
shared host, one OpenMP thread per job. The original fit is reused. The
extra CPU includes measurement, charging, proposal, selection and both
replays. These costs exclude outer Python framing, compilation and separate
round-trip checks. The benchmark used the same 88-byte MNP1 envelope for
each native offer to verify each independently. A default CLI win retained
from MNA1 uses an equal-size envelope with different magic and span.
The two 1 MiB controls use the public CLI including framing and digest
checks. See [receipts](../evidence/flex-feedback.json) for decode CPU,
digests and additional controls.
