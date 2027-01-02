# Online passage matches on the single-bank Calgary reader

This is an opt-in extension of the [width-64 inheritance control](../inheritance/README.md).
All sizes are standalone Linux x86-64 ELF bytes. Tuning and measurement
use the same Calgary files. There is no held-out claim. The comparison
keeps the control's columns layout and packing key 87 fixed.

## Search

The encoder and reader maintain identical dictionaries over the 2,252,812
completed neural stream bytes, including bytes whose bits are implied.
The table stores prior endpoints, newest first. A lookup verifies the
actual bytes behind the hash, compares up to 64 suffix bytes, and prefers
the newest endpoint on a tie. A successful prediction advances the pointer
instead of restarting the search. The reader still inserts the new endpoint.
This permits overlapping repetitions. The implied bits train the predictor
but are excluded from arithmetic charges.

The output experiment crosses all four parameters:

| Parameter | Values |
|---|---|
| Minimum context length | 3 or 5 bytes |
| Confidence threshold | require 0 or 2 more matching bytes |
| Hash buckets | 65,536 or 524,288 |
| Historical candidates per bucket | 1 or 2 |

The suggested byte contributes only while its bit prefix agrees. A logistic
output correction learns a signed weight indexed by verified span, bit
depth and the champion's confidence in the suggested bit. Its gradient
uses the actual outcome after coding. It has no path back to the base
learner. This lets all sixteen builds reuse the pinned original forecasts.

The recurrent experiment directly adds a learned 64-coordinate embedding
of the suggested byte before the hidden activation and trains the same row
with the hidden gradient. This changes later retrieval, word predictions
and online learning. Each recurrent plan retrains on all 18,022,496 decisions.
One plan uses a short context and two candidates with the large table.
The other uses the lowest complete ELF price from the output grid. This is
a two-stage search. Only those two configurations were priced recurrently.

## Cost model

Each price includes its terminated arithmetic stream, a compressed region
containing the reader, constants and first 4,800 geometry bytes, plus 61,369
fixed bytes (37,467 more geometry, 4,573 side, 18,249 raster and 1,080
framing and masks). The geometry and raster paths are unchanged. The search
retains the old image as-is, with no selector. Dictionary state, learning
weights and decisions are reconstructed. The ledger reports the inner
ELF's zero-filled allocation separately from archive bytes. It includes
alignment and is not a peak resident memory measurement.

## Reproduction

Use Linux x86-64, GCC 14.2, Python 3.12 and Lean 4.19. From the root:

```sh
python3 -m unittest research.shortest_x86.match_champion.test_champion
python3 -m research.shortest_x86.match_champion.audit
(cd research/shortest_x86/match_champion && lean -o Passage.olean Passage.lean && LEAN_PATH=. lean Prices.lean)
python3 -m research.shortest_x86.match_champion.bench OUT SINGLE_KEEP CALGARY SIGNALS
```

OUT must be new. SINGLE_KEEP is the trusted local single_keep directory
from the inheritance benchmark, before repacking. The driver checks its
reader inputs, forecast digest and reconstructed baseline ELF hash. CALGARY
contains the 14 originals from research/calgary.sha256. SIGNALS is the
expanded cache checked by suffix/screen.py. Compiling the probes and readers
uses trusted local source files. Never use an untrusted build directory.
The standalone winner needs none of those inputs. Keep the binaries local.

The driver uses one CPU thread per trial. Independent trials can run in
separate work directories. The recorded search overlapped independent
jobs, so elapsed timings should not be used as a speed ranking. The driver replays
the winner and the smallest match reader independently. Every stream goes
through exact arithmetic readback and each packed reader through an
inner image equality check.

Lean proves suffix continuation, capacity, index chronology, collision-safe
selection given verified suffixes, gate monotonicity, prefix disagreement,
non-regression, and the attained minimum over the recorded prices. Tests
bind the Lean literals to the JSON ledger and native receipt. These are
conditional on measured lengths and the implementation. They do not prove
the machine code equivalent to Lean or exclude untested configurations.

## Full Calgary result

| Variant | L | Extra | Buckets | Ways | Arithmetic | Packed | ELF | Increase |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Control | | | | | 493002 | 14768 | 569139 | 0 |
| Best output correction | 5 | 2 | 65536 | 1 | 493211 | 15168 | 569748 | 609 |
| Recurrent, short | 3 | 0 | 524288 | 2 | 493246 | 15016 | 569631 | 492 |
| Recurrent, guided | 5 | 2 | 65536 | 1 | 493022 | 15004 | 569395 | 256 |

The control was rebuilt byte-for-byte. Even if the guided match reader
were free to add, it would still spend 20 more arithmetic bytes. On this
reader the match feature overlaps with existing retrieval, word and PPM
features. The measurements do not isolate the cause of the regression.
The earlier three individual files use a different model. In particular,
the specialized reader sends pic through its separate raster path.

One earlier control replay ended with signal 9 before producing any output.
Its receipt is retained in interrupted.json and excluded from successful
verification. All measurements use the same original input checksums in
research/calgary.sha256. No extra archive was charged for the experiments.

Both executable replays returned status zero and recovered all 3,141,622
bytes in manifest order with no additional inputs, environment or files.
Each used one thread. The two runs overlapped on a shared host.

| Reader | Wall seconds | User + system seconds | Peak RSS KiB |
|---|---:|---:|---:|
| Control retry | 1767.14 | 1463.18 | 798748 |
| Guided recurrent | 1666.24 | 1416.94 | 801464 |

The guided reader increased the inner ELF zero-filled allocation by
2,580,492 bytes. Build and search costs are outside the standalone totals.
The two recurrent training jobs were staged separately from packing and
no end-to-end encoder timing or encoder peak RSS was captured. The serial
reproduction driver records per-trial timings in each result.json.
