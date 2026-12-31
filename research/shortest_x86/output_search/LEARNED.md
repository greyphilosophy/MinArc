# Learning the route and its members

This opt-in extension of [overlap](OVERLAP.md) compares two explanations
of the next bit. The first uses the original predictor. The second uses
earlier bit decisions in a similar context. Both support both outcomes.
Membership is probabilistic even when a copy candidate is available.

A cell identifies the 32-unit bin of the original forecast on the
4096-unit scale, and two ternary observations (unavailable, predicts zero,
predicts one). These come from the active match and the prefix-compatible
previous byte. The fine variant also distinguishes the eight bit positions.
All choices use only the already decoded history and current prefix.

| Mode | Route probability | Conditional probability in second route |
|---|---|---|
| 0 | Original reader only | None |
| 4 | Online posterior | Fixed bin midpoint |
| 5 | Fixed 1/4 | Updated counts |
| 6 | Online posterior | Updated counts |
| 7 | Online posterior by position | Updated counts by position |

The conditional estimate uses 16 pseudo-observations at the bin midpoint.
Halve both counters at a combined count of 1024. For a base prediction
p, cell prediction q and cell weight w, round the one mass
((4096-w)p + wq)/4096 once. Encode zero with its complement. After the
actual bit arrives, let H and O be the cell and original joint masses
for that outcome. The next cell weight is 1 + round(4094 H / (H+O)).
A zero-filled prior field means an initial weight of 1/4096. This
reserves one unit per route even after rounding. Update the counts
after coding, and use the original predictor's own error for its training.
No route decisions or learned tables travel in the packet.

## Reproduce

Use Linux x86-64, GCC 14.2, binutils 2.44 and Lean 4.19.0. Use a new
private output directory because each image contains the input. The
same compact grammar resource-fork restriction applies as in PR 152.

```sh
python3 -m optimization.x86 output-learned /path/to/calgary /tmp/learned
cd research/shortest_x86/output_search
python3 overlap_check.py /tmp/learned --learned | diff - LearnedPrice.lean
lean -DwarningAsError=true Learned.lean
lean -DwarningAsError=true LearnedPrice.lean
python3 -m unittest test_overlap test_learned
```

Learned.lean proves normalization, valid forecasts and posteriors, bounds
on arithmetic and indices, and retention of the original price. The
price proof covers the five measured ELF lengths. Compilation, execution,
and the relationship between the C implementation and mathematical model
are checked by inspection and testing. No global lower bound is claimed.

## Full Calgary results

One continuous 3,141,622-byte stream in SHA-256 manifest order, in sample.
Each image reproduced all 14 files concatenated byte for byte in a fresh
directory with empty environment, null stdin, zero exit and no stderr.
The control matched the prior compact reader by SHA-256.

| Mode | Packet | ELF overhead | Bytes | Setup CPU s | Replay CPU s | Trial CPU s |
|---|---:|---:|---:|---:|---:|---:|
| Control | 695682 | 2790 | 698472 | 51.076 | 63.756 | 115.314 |
| Route | 695991 | 3095 | 699086 | 54.530 | 62.678 | 117.817 |
| Member | 694164 | 3089 | 697253 | 49.245 | 68.310 | 117.915 |
| Joint | 692798 | 3134 | 695932 | 51.921 | 67.838 | 120.342 |
| Joint by position | 691819 | 3144 | 694963 | 46.067 | 65.400 | 112.078 |

The position split saved another 979 packet bytes at a cost of 10 reader
bytes relative to joint learning. Against the control the 3863-byte
packet reduction paid for 354 additional reader bytes, saving **3509**.
The route-only comparison uses a fixed midpoint, so its loss does not
establish that route learning generally hurts. No default changes.

Overhead includes the full reader with embedded parameters, 232 ELF
header bytes and zero trailer. Packet includes termination. BSS grew from
76,974,224 bytes to 76,988,048 for the coarse variants and 77,084,816
for the fine variant. Peak child RSS reached 75,520 KiB. Setup includes
encoder compilation, encoding, tracing and assembly. Trial totals include
reader compilation, linking and replay. Four workers ran five single-threaded
trials. Total search through selection including process overhead took
583.926 CPU s and 442.362 wall s. See learned.json for hashes, per-stage
times and peak memory. Development, tests, proof checking, receipt audit
and CI are outside these search timings. Shared host contention precludes
a speed ranking.
