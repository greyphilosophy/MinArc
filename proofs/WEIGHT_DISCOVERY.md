# Weight program discovery for General

The [fixed weight bank](GENERAL_WEIGHTS.md) stays eligible. For the same
untransformed ordinary JX01 groups of at least 32 KiB, General also builds
programs from the current input. This is a bounded deterministic search.
It does not try arbitrary code or exhaust the grammar.

## Search

The encoder captures the first 32,768 ordinary bit observations (4 KiB)
from the shared OCX1 trajectory. The initial population contains two
anchors (the mode-8 equivalent and a prefix-only variant) and 30 generated
programs. Expressions containing only hash and rotate operations are
excluded because they cannot use the current observation. Three generations each
mutate the four best programs along six axes. They change the 16-bit
seed, matrix shape, recurrence count, update rule and speed, an operation
or the expression length. Two candidates with identical descriptors are
priced once. The upper bound is 104 distinct descriptor trials.

Each trial trains from zero on that prefix and pays for the complete
descriptor and a terminated arithmetic stream. Deterministic ties use
lexicographic descriptor order. The best candidate and the highest-ranked
candidate with a different
operation sequence replay the same observations
from zero, then continue their own arithmetic intervals and weights
through the rest of the group. The screen's termination is discarded.
The real group comparison charges the winning interval's termination once.
The old fixed modes precede the finalists and win equal-price comparisons
against them. The prefix is training data, not an independent test.

## Format

Mode 15 uses the existing ten-byte group record. The following descriptor
is counted in the record's payload length, immediately before the coded
bytes. It costs five to eight bytes. Older readers need a rebuild if it wins.

| Offset | Meaning |
|---|---|
| 0–1 | Unsigned little-endian generator seed |
| 2 | Four two-bit fields, low to high, for rows minus one, log2(columns) minus eight, speed, rule |
| 3 | Two low bits for repetitions minus one, next two for operation count minus one, high nibble zero |
| 4 onward | One to four operation bytes, each in 0–7 |

Each program starts with its seed. Operations add the combined context
and prefix key, append the prefix, mix with hash32, append the context,
append the confidence bucket, XOR a disagreement feature, append depth
with match and sign, or rotate left seven bits. Arithmetic wraps modulo
2^32. Each recurrence reuses the expression on its last output and the
parent prefix. A final hash feeds a signed sparse projection with one
active coefficient per row. The learned matrix has one to four rows
and 256, 512, 1024 or 2048 columns. Two existing calibration features
remain in the model. Speed selects an error divisor of 16384, 8192, 4096
or 2048. Rules select ordinary learning, error clipping, normalization
of the projected update by row count or decay on active coefficients.
All coefficients start at zero and update after each decoded label.

Only the chosen program ships. The reader parses bounded fields and
reconstructs the projection without the population or the search log.
[Lean](WeightDiscovery.lean) checks field unpacking, price and address
bounds, composition of repeated expressions, prefix replay and the
minimum including the old candidate. The proof assumes a shared operation
evaluator and externally measured lengths. Native parsing and coding
are tested separately.

## Reproduction

From the repository root with the raw concatenations used for PR #51,
use an empty directory for results.

```sh
bash core/build.sh
lean -DwarningAsError=true proofs/WeightDiscovery.lean
python3 -m unittest -v test_general_weights
mkdir ../discovery-run
for n in Calgary Canterbury; do
    head -c 32768 "../$n" > "../discovery-run/$n"
    python3 -m research.bench_joint "../discovery-run/$n" "../discovery-run/$n-result"
done
python3 -m research.check_discovery ../discovery-run ../discovery-run
```

The log records the event and distinct candidate counts on the discover
line. The two program lines give finalist index, prefix price and decimal
descriptor bytes. Their full prices follow the fixed modes as two mode-15
rows in the same order. The winning route, mode and complete stream size
are reported separately.

## Recorded smoke tests

The [receipts](../evidence/weight-discovery.json) describe the first
32,768 bytes of each corpus. The timings cover regional encoding including
search, and public CLI decoding of the framed regional packet. They exclude
the unrelated outer candidate searches. These are capability tests, not
new full-corpus results.

| Measurement | Calgary prefix | Canterbury prefix |
|---|---:|---:|
| Distinct programs screened | 92 | 93 |
| Prior best group bytes | 7,949 | 9,494 |
| Best generated arithmetic bytes | 7,947 | 9,490 |
| Generated descriptor bytes | 5 | 5 |
| Best generated complete group bytes | 7,952 | 9,495 |
| Winning mode | 12 | 0 |
| Archive with 119 fixed bytes | 8,068 | 9,613 |
| Encode CPU s | 24.41 | 24.87 |
| Decode CPU s | 4.01 | 5.26 |

Both outputs matched the source byte for byte and by SHA-256. In both
samples the five descriptor bytes cost more than the arithmetic savings.
The final native encoder grew from 199,312 to 232,096 bytes and the
native reader from 55,928 to 60,024 bytes. The build took 110.65 CPU s.
Separate forced-packet tests cover all ten prior weight modes and both
new finalists on a synthetic stream, including continuation beyond the
screened prefix, plus malformed descriptors and CRC failure.
