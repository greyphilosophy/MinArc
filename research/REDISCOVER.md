# Can a losing predictor suggest a winning layout?

This opt-in experiment leaves MinArc archives, default routing and x86-64
executables unchanged. Run from the root with Python 3.12, NumPy and Lean 4.19.

```sh
python -m unittest optimization.test_rediscover
python -m research.rediscover /path/to/calgary /tmp/learned.json > /tmp/ledger.json
lean -DwarningAsError=true proofs/Rediscover.lean
```

The encoder sees bytes alone. It samples up to 512 first-half positions,
ranks delayed multiples by residual collisions and tests whether a second
term explains the first term's errors on up to 40 positions. Coefficients
are ±1, ±2, ±3 modulo 256, at delays 1 through 255 where enough input
exists. Up to 64 pair finalists are reranked. Four single and four paired
proposals can reach full pricing. A winning rule gets one more search on
its residual. The cheapest single predictor also supplies a candidate
column width regardless of whether that predictor won. Try regrouping
alone and after prediction. This last operation was added after observing
the first Calgary pass. It is a supplied primitive. Widths are inferred.
The full input determines promotion. Proposal scores are heuristic.

## Calgary

All 14 SHA-256 checks and byte comparisons passed, including separate
Python -I reader processes. Each file is one externally delimited packet.
Tag 0 stores raw bytes, tag 1 stores zlib level 6, higher tags store tag
minus one layers before a zlib stream. Each layer starts with a term count
then lag and multiplier octets. A lone zero multiplier means concatenate
columns. Decode layers in reverse. No model file, names or directory
included. Only use the experimental reader on trusted packets.

| Whole packets | Bytes |
|---|---:|
| Raw or zlib | 1,025,197 |
| Including prediction and recursion | 1,024,897 |
| Including discovered layouts | 996,992 |
| Plus one copy of Python reader source | 998,133 |

The Python interpreter and zlib are shared. No claim of a standalone
ELF or improvement over MinArc General. A fixed width 4 layout offered
alongside the control costs 1,009,203 bytes. Only geo and pic changed.
The pic lag 216 predictor cost 59,811 against 56,466. Its layout cost
44,255. The geo lag 4 predictor cost 68,134 against 68,434. Layout cost
52,440. All widths and selectors are charged. Lean checks the recorded
finite price minimum, attainment and retention. It trusts the supplied
prices and does not prove the implementation or exhaust unpriced rules.

One process, no worker pool or compilation. CPU/wall seconds on the
14 files were 0.332/0.359 control encode, 8.379/9.363 search including
control, 0.023/0.039 control decode and 0.041/0.046 selected decode.
The full benchmark including synthetic cases used 24.475/28.101 seconds,
peak RSS 50,324 KiB. Timings exclude interpreter startup, separate checks,
exploration and corpus preparation. See evidence/rediscover.json for
versions, hashes, all scored packet sizes and individual timings.

## What transferred

Seed 1 supplies a saved menu, reloaded for seed 903. Every program pays
its header again. The frozen column uses the matching family for evaluation
only. The memory search sees the entire menu without labels. The eight
second-seed packets cost 162,506 control, 83,617 cold and 83,392 with
memory. All 225 additional bytes saved came from a quadratic-derived lag
32 rule applied to a switched sequence. These are new draws from designed
families, not independent validation of general compression. The switch
point was not learned. XOR was approximated by arithmetic. Quadratic
data yielded a lag shortcut rather than a symbolic polynomial.

Additional layout tests with widths 7, 19, 41, 89, 137 and 223 selected
21, 76, 41, 89, 137 and 223. Multiples can work without identifying
the fundamental period. The strongest next control is to compare direct
layout search under the same CPU budget using MinArc's own payload coder.
