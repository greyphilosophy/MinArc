# General with causal residual prediction

General tries OCX1 by default on nonconstant chunks of at least 4096 bytes.
The OCM1 predictor is the common first pass. Both arithmetic streams receive
the same labels, with separate intervals and termination. The teacher updates
its mixer with its own prediction error regardless of the stream chosen.
The encoder retains the earlier packet on ties. If dual encoding fails it
retries OCM1 alone. The original Joint 2 and raw alternatives remain available.

## Transfer from the Calgary experiments

The standalone program had an embedded manifest, preselected regions, a
word list and specialized picture and seismic streams. OCX1 does not consume
those data, the old trace, a trained checkpoint, filenames or file boundaries.
This is a new integer adaptation of the following ideas.

- Residual mixing adjusts a clipped OCM1 logit. Sixteen features feed five
  independent weight banks, indexed by bit position, byte prefix, recent
  teacher misses with context depth, recent bits, and confidence with match,
  row support and previous byte class. The correction learns from the final
  prediction error while OCM1 continues to use its original error.
- A short-to-long backoff estimate combines supported suffix context odds,
  weighted three parts new to one part previous. It uses existing bit-prefix
  counts rather than a full byte PPM trie.
- Repeating three-byte contexts vote for distances from 3 through 4096.
  Votes decay every 4096 bytes. Once the strongest distance has four votes
  and enough prior bytes exist, row features use north, northwest, northeast,
  a second previous row, a gradient and a partial-byte neighborhood.
  Misdetected row lengths cost prediction accuracy but cannot break causality.
- Word, byte-class, spaced-byte and long-history features use a bounded shared
  table. The extra state resets at each member and is regenerated on decode.

This transfers predictor ideas from the expert, backoff and raster experiments.
It does not transplant the standalone reader, its prefix compression or the
fixed seismic transform. The benchmark measures the combination. Individual
feature contributions have not been isolated.

## Wire and proof scope

The four-byte OCX1 identifier replaces OCM1. The next two little-endian
32-bit words give uncompressed size and CRC. The rest is one terminated
arithmetic stream. The existing MNA1 container adds a 48-byte file header
and 40 bytes per frame, including SHA-256 digests. No extra selector or
model file is transmitted. A new reader is needed when OCX1 wins.

[Lean](GeneralExperts.lean) checks integer bounds for indexing, support for
causal row references, bounded backoff, teacher independence, agreement
of forecast sequences given the same decoded labels, and the finite
archive and installation cost comparisons. The measured sizes are theorem
inputs. Native code, CRC behavior, arithmetic inversion and predictor
implementation are checked empirically, outside that proof.

## Reproduction

Use the two streams and input hashes described in [the shared-tree
benchmark](FLEX_FEEDBACK.md). Each input is a sorted concatenation without
a directory. The target is the exact byte stream. No per-file paths,
permissions, timestamps, or standalone executable are included.

```sh
bash core/build.sh
lean -DwarningAsError=true proofs/GeneralExperts.lean
python3 test_general_experts.py
python3 test_online.py
for name in Calgary Canterbury; do
  python3 research/bench_general_experts.py "$name" "$name-control" --control
  python3 research/bench_general_experts.py "$name" "$name-default"
done
```

Each process uses the public CLI with its default 8 MiB chunk size and
one OpenMP thread. The control uses the same build with `--no-experts`.
Whole-process CPU includes interpreter startup, model fitting, competing
packets, final framing, checksums, disk I/O and all children. Input preparation,
the final external comparison and compilation are separate. RSS is the
highest individual process peak. Multiple jobs ran concurrently on a shared
machine. These single observations are sensitive to load.

## Byte accounting

| Bytes | Calgary | Canterbury |
|---|---:|---:|
| Input | 3,141,622 | 2,810,784 |
| Previous OCM1 archive | 654,357 | 362,468 |
| OCX1 arithmetic stream including termination | 635,148 | 336,780 |
| Native header including CRC | 12 | 12 |
| MNA1 header and frame | 88 | 88 |
| New archive | 635,248 | 336,880 |
| Archive reduction | 19,109 | 25,588 |
| Previous archive plus matching online reader | 720,797 | 428,908 |
| New archive plus matching online reader | 719,280 | 420,912 |
| Net reduction if charged separately | 1,517 | 7,996 |

The matching online reader contains the stripped core/online binary,
minarc.py and its bank_codec.py import. It grows from 66,440 to 84,032
bytes. The binary adds 16,416 bytes and the CLI adds 1,176. Adding the
unchanged 76,512-byte core/restore also supports the default Joint 2
packets. The default encoder and decoder together grow from 400,119 to
417,711 bytes. These sizes exclude optional modes, Python itself, system
libraries, the OS and filesystem allocation. These are installed files,
not freestanding executables. Charging one upgrade across both archives
leaves 27,105 bytes saved. The standalone Calgary champion remains smaller.

The [receipts](../evidence/general-experts.json) include both sets of
member prices, archive and restored digests, measured CPU, elapsed time,
peak process RSS, file sizes and separate build and proof costs. No
optional feedback, bank, switching, or standalone search was run. The
controls use the rebuilt program with expert prediction disabled. For
the reader cost comparison, the prior installation is measured at
cba6ec9 with the same compiler settings. Both native OCM1 packets also
matched their archived pre-upgrade controls byte for byte.

| Stream and mode | Encode CPU s | Decode CPU s | Encode elapsed s | Decode elapsed s | Encode / decode peak KiB |
|---|---:|---:|---:|---:|---:|
| Calgary control | 372.02 | 67.56 | 376.62 | 67.84 | 274688 / 144640 |
| Calgary default | 426.44 | 78.65 | 432.51 | 78.81 | 274560 / 162048 |
| Canterbury control | 271.68 | 80.31 | 276.73 | 80.66 | 274304 / 144000 |
| Canterbury default | 312.68 | 100.40 | 318.51 | 100.52 | 274176 / 161536 |

All four restores passed external byte comparisons. The full native build
including optional tools used 293.26 CPU seconds. The Lean check used
10.27 CPU seconds. These one-time costs are outside the four rows.
