# Causal predictors for standalone extraction

The optional v4 search appends five builds to [structured v3](STRUCTURED.md).
For Calgary the full menu has 26 entries. The builder retains the least
expensive verified ELF without adding a wrapper. The only runtime input
is the executable. It prints the original concatenation on standard output.

## Reproduction

Use Linux x86-64, the pinned Lean toolchain, the dependencies listed in the
README, and a fresh destination. Supply the original 14 files under their
manifest names. The benchmark checks their hashes before building.

```sh
bash core/build.sh
python3 research/structured_bench.py --causal /path/to/calgary restore > prices.json
python3 -m unittest -v test_sfx test_structured
bash proofs/check-v1.sh
```

For a single ordinary file, use `python3 minarc.py sfx input.bin restore --causal --lean`.
Append `--verify` to rebuild and compare an existing image. Known region
lengths can be supplied with `--regions lengths.json`. Only execute trusted
images. These readers assume an intact embedded stream.

## Experiment design

Each challenger starts with the v3 records layout, including the same
reordering, row reversal and numerical transforms. Its inverse program is
embedded. The first four alternatives share the original fitted parameters,
guidance and local switch schedule. The encoder replays the base packet and
writes four alternative arithmetic streams during that pass. Each has its
own interval and termination. The fifth build refits after normalization.

1. **Failure history.** Two eight-bit histories mark errors exceeding 1819
   and 847 on a 4096 scale. Separate correction tables condition on those
   histories, confidence bin and bit position. These augment the existing
   error model. The chosen forecast is mapped to a common logit scale and
   rounded using the adaptive precision table. This also changes the
   quantization of the guided choice, so the first delta includes both effects.
2. **Hierarchical mixing.** Activate the existing five-family grouping of
   contiguous, skip, lexical, match and one-sided votes. Feed the learned
   group combination to another adaptive correction indexed by bit position,
   context depth, match and spatial status.
3. **Dynamic Markov graph.** Start with implicit 16-bit history transitions.
   Clone a destination when an incoming edge has at least four observations
   and eight more observations are available at the destination. Transfer
   proportional counts to the clone and redirect that edge. Self-loops stay
   intact. Growth stops at 2²⁰ nodes. No graph is transmitted.
4. **Implicit records.** Repeated equal gaps between occurrences of a byte
   vote for a stride. Predict using column, left neighbor and the preceding
   two rows once available. This adds no stride metadata. The separate v3
   header/sample layout still pays for explicit lengths.
5. **Formatting channel.** Replace LF bytes by spaces across the transformed
   stream. A second arithmetic coder distinguishes each original space from
   LF using the preceding recovered byte and a line-length bucket. Restore
   formatting before the v3 inverse program. This first experiment also
   processes binary regions, which can add costly side bits.

## Proof scope

[Causal.lean](Causal.lean) checks threshold nesting and history bounds,
prefix independence of staged prediction, conservation of split counts,
causality of row access, the length and inverse of the formatting transform,
the interior probability bound and the side-channel break-even condition.
[SFX.lean](SFX.lean) checks ordered menu coverage, measured minimum and
non-regression against v3. The result assumes correct measurement and
execution. The C++ implementation, compiler and ELF behavior are tested
empirically. The menu does not cover every subset, switch schedule, model
or program. Calgary was used in development.

## Full Calgary results

Linux x86-64, GCC 14.2, GNU ld 2.44, 3,141,622 input bytes. See the
[26-row certificate and hashes](../evidence/causal-sfx.json). The payload
includes the arithmetic stream, all framing and switch information, and any
side stream. The reader includes the 332-byte inverse program, native code,
constants, ELF headers and alignment. Each row is a complete executable.

| Cumulative build | Payload | Reader | Total | Change from v3 | Decode CPU seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| v3 records | 616,519 | 11,220 | 627,739 | 0 | 189.29 |
| Failure history | 616,052 | 11,588 | **627,640** | −99 | 192.41 |
| Hierarchical | 616,135 | 12,260 | 628,395 | +656 | 193.49 |
| Markov | 615,502 | 12,612 | 628,114 | +375 | 213.01 |
| Implicit records | 615,231 | 13,204 | 628,435 | +696 | 226.70 |
| Formatting stream | 625,182 | 13,508 | 638,690 | +10,951 | 244.79 |

The winner uses 615,945 coded bytes including selectors and closure,
107 bytes of fitted values, guidance and grid ID, 332 program bytes and
11,256 other bytes. Its payload shrank by 467 bytes while the reader grew
by 368. Implicit records saved another 821 payload bytes relative to the
winner but required 1,616 additional reader bytes. Separating formatting
reduced the main arithmetic stream by 10,108 bytes and added 20,059 side
bytes plus 304 reader bytes relative to implicit records.

The stream restores all 14 files in manifest order. It does not create a
directory. The optional 143-byte MFD1 table would bring image plus table
to 627,783 bytes. The certificate and measurement log are not needed for
extraction.

This was a staged benchmark. We rebuilt the 21 prior images using cached
fits and matched their previously verified SHA-256 values. The earlier
rows retain their original execution measurements. All five new ELFs ran
with empty environment, no stdin and working directory /, with exact
comparisons over both the whole output and each file. The new work used
1,459.73 CPU seconds including layout preparation, normalized refitting,
recoding, linking, extraction and certificate checking. Adding the prior
stages gives 3,666.44 CPU seconds. Parallel runs overlapped. These component
sums exclude redundant control rebuilds, test suite and development work.
The winning replay peaked at 712,960 KiB process RSS.
