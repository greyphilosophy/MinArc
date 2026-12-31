# Independent predictive synthesis

`python3 -m optimization.x86 output-predict TARGET OUT` runs the finite
competition. Pass a nonempty file shorter than 2^24 bytes or a directory
with the 14 Calgary files. OUT must be new. Use Linux x86-64, GNU C and
C++17, GNU as and ld, and Python 3.11+. The benchmark used GCC 14.2 and
binutils 2.44. The command runs generated native code. Use trusted tools
and inputs. The returned winner.run contains its own reader, learned
model initialization and data. Set its execute bit before running it.
It writes raw bytes to stdout.

## Grammar and prices

Each program chooses an input to the probability model.

* Direct mode predicts the target bytes.
* Token mode first solves the previous literal/affine/copy parse with
  literal boundary 96, copy boundary 192 and compact distances. It then
  predicts those instruction bytes and invokes the existing assembly
  grammar reader after decoding. The parse minimizes raw token price
  inside its match graph. It need not minimize arithmetic price.

Both paths use an inclusive 32-bit range with a 12-bit probability.
The encoder emits common leading bytes and terminates with four bytes
of the low endpoint. The encoder includes all termination costs in
the measured packet. The reader reconstructs the model using decoded
bits, with no trace or weight file. The two program lengths are compiled
into the reader where needed. The linker emits separate executable and
writable segments and a non-executable stack.

| ID | History orders beyond zero | Learned weights | Extra features | Shift | Table bits |
|---|---|---|---|---:|---:|
| 0 | None | None | No | 16 | 12 |
| 1 | 1–4 | None | No | 16 | 22 |
| 2 | Extended | Global | No | 16 | 24 |
| 3 | Extended | Global and partial byte | No | 16 | 24 |
| 4 | Extended | Also previous byte | No | 16 | 24 |
| 5 | Extended | All three | Yes | 16 | 24 |
| 6 | Extended | All three | Yes | 17 | 25 |
| 7 | Extended | All three | Yes | 15 | 25 |
| 8–12 | Extended, direct only | All three | Yes | 14 through 10 | 25 |

The first sweep compared IDs 0–7 on both paths. ID 7 won at the edge
of that grid, so the second sweep held the winning path and table size
fixed and tested five larger update steps. The final command runs the
union of these two grids.

Extended orders are 1, 2, 3, 4, 6, 8, 12 and 16. All models include
the partial-byte prefix in the hashed count address. The first two
use the longest nonempty addressed counts with half-count smoothing.
The other models reuse learned integer dot products. They add scores
in approximate log-odds space, apply a deterministic sigmoid table
and learn after every bit from the error times each input, divided
by two raised to the shift, truncated toward zero and clipped. The
shift has no effect without learning. Extra features combine word and
previous-word history, high-nibble classes, sparse byte history and a
candidate inferred from the most recent four-byte hash slot. Hash
collisions are intentional and deterministic. IDs 1 to 2 and 5 to 6
change multiple parameters. Their differences are not single-feature
ablations.

## Reproduction and proof boundaries

From this directory, run the following checks.

```sh
python3 test_output.py
python3 test_prediction.py
python3 prediction_check.py --image /path/to/OUT/winner.run
lean -DwarningAsError=true Prediction.lean
lean -DwarningAsError=true PredictionMinimum.lean
```

The checker reads the committed report. On another toolchain the exact
ELF layout may differ. For a new measured Calgary table, use a scratch
checkout, copy OUT/prediction.json here, and run the checker with
--write before checking the resulting Lean file. The published theorem
also requires an improvement over the previous 1,473,840-byte baseline.

Prediction.lean proves interval separation, branch recovery, scaled
interval containment, bounded counters, indexed function reuse,
clipping, causal model updates, decoding from valid interval transcripts
and composition of exact readers. It does not prove that the C program
produces such transcripts. The complete native replays test that link.
The separate price comparison checks packet plus overhead for the 21
measured images. The configuration list is fixed, with no pruning.
The claim excludes untried model topologies, other token parses, the
incumbent loader family and unrestricted machine code.

## Full Calgary results

| Path | ID | Packet | Overhead | ELF bytes | Native CPU s | All CPU s |
|---|---:|---:|---:|---:|---:|---:|
| Direct | 0 | 1843435 | 1013 | 1844448 | 0.565 | 1.873 |
| Direct | 1 | 1267710 | 1154 | 1268864 | 9.724 | 23.883 |
| Direct | 2 | 977806 | 1490 | 979296 | 67.679 | 94.395 |
| Direct | 3 | 972012 | 1524 | 973536 | 37.457 | 59.393 |
| Direct | 4 | 961470 | 1594 | 963064 | 67.359 | 80.603 |
| Direct | 5 | 848928 | 2080 | 851008 | 52.834 | 67.331 |
| Direct | 6 | 1034274 | 2086 | 1036360 | 98.816 | 155.609 |
| Direct | 7 | 746959 | 2081 | 749040 | 44.297 | 137.399 |
| Direct | 8 | 709980 | 2084 | 712064 | 19.16 | 38.893 |
| Direct | 9 | 700403 | 2085 | 702488 | 77.001 | 106.743 |
| Direct | 10 | 709310 | 2082 | 711392 | 105.034 | 122.084 |
| Direct | 11 | 744000 | 2080 | 746080 | 84.131 | 156.296 |
| Direct | 12 | 840196 | 2084 | 842280 | 27.093 | 45.631 |
| Tokens | 0 | 1333389 | 1099 | 1334488 | 0.468 | 2.332 |
| Tokens | 1 | 1594831 | 1241 | 1596072 | 8.434 | 23.889 |
| Tokens | 2 | 1234245 | 1571 | 1235816 | 15.855 | 24.288 |
| Tokens | 3 | 1216944 | 1608 | 1218552 | 48.859 | 58.789 |
| Tokens | 4 | 1212300 | 1684 | 1213984 | 25.749 | 37.482 |
| Tokens | 5 | 1162182 | 2170 | 1164352 | 33.405 | 55.874 |
| Tokens | 6 | 1233904 | 2168 | 1236072 | 66.687 | 80.337 |
| Tokens | 7 | 1118218 | 2166 | 1120384 | 30.457 | 78.538 |

All 21 processes returned success and reproduced the full 3,141,622-byte
manifest in order. The best measured size was 702,488 bytes. This saves
771,352 bytes (52.34%) over the prior independent 1,473,840-byte result.
The existing specialized Calgary reader remains smaller. These programs
were synthesized without the prior executable or its predictor.

The two sweeps cost 1,457.043 CPU seconds, including 921.063 seconds
of native decoding. The remainder covers input validation, parsing,
compilers, encoding, linking, selection and verification. The shared
token parse and compiler took 3.855 CPU seconds outside the row totals.
Winner decode took 77.001 CPU seconds. Peak child RSS was 88,664 KiB
and peak parent RSS was 28,316 KiB. The two elapsed stage times sum to
1,829.546 seconds and overlap. Timings varied substantially under load.
They are single measurements, unsuitable for ranking similar speeds.
The benchmark excludes postprocessing of the two reports, final ledger
writes, Lean checks, development tests and CI. All emitted file bytes
are charged, including the ELF headers, code, packet and alignment.
