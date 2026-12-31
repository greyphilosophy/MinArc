# Sparse hidden units on the Calgary predictor

See the [shared hidden-unit comparison](Sharing.md) for the follow-up six-program benchmark.

The minimum among the five linked programs is **571,320 bytes**. Each produces
a candidate for the same 14-file Calgary concatenation. Only the winner was
selected for complete output verification. Calgary was also the training set.

| Added unit | Main stream | Packed prefix | Whole ELF | Change vs control |
|---|---:|---:|---:|---:|
| None | 496,410 | 13,208 | 571,329 | 0 |
| Clip | 496,404 | 13,231 | 571,346 | +17 |
| Oriented magnitude | 496,391 | 13,218 | 571,320 | −9 |
| Softsign | 496,405 | 13,216 | 571,332 | +3 |
| All three | 496,381 | 13,241 | 571,333 | +4 |

The control uses the conditional learning rates from PR #83. Its original
571,332-byte packaging reproduces the same inner ELF digest. The PR #76
loader rewrite removes three bytes from every build. Both handoffs per
build were compared to the inner program. The additional nine bytes saved
by the winner are 19 saved on coding less ten paid for the reader.

Each price includes the 1,001-byte loader, 85 mask bytes, packed code,
constants and seismic headers, main stream, 4,573 line-break bytes,
37,781 seismic bytes and 18,275 picture bytes, less four implicit zero
bytes. The winner's total overhead outside its main stream is 74,929 bytes.
There is no shipped trace, training table, model selector or external
dictionary. Each new feature adds 24,064 zero-initialized float weights
(96,256 bytes of working storage) plus a float in the feature vector.

## How the screen works

Use features 0 through 13 and 16 of the adaptive mixer. For each input take
one singleton, and for each ordered pair of distinct inputs take the first
plus or minus half the second. For unordered pairs take sum and difference
in canonical order. This gives 645 projections. For each z try clipping to
[−2,2], absolute value times the base guess sign, and z/(1+|z|).

On roughly 1/32 of the 18,022,496 cached decisions, skipping the 8,064
inferred object bits, accumulate g = Σ h(y−p) and H = Σ h²p(1−p) using
unscaled activations h. Rank by g²/(H+4). This score approximates the
effect of one fitted coefficient. It does not bound the final size. Take
the best for each activation and test them individually and together.
The reader scales each activation by 1/4 and learns connections online
to the same 16 active rows as the other features. The label is used after
forecasting, including for inferred bits. The encoder and reader share
the generated header. All five main streams passed interval decoding.

The selected input is x[0]+x[16]. In exact arithmetic this is the stretched
PPM score because x[16] is its difference from the base. Its magnitude
is useful even when the base and PPM disagree. The base prediction sets
the sign. Keep both operations in the generated floating-point program.

## Certificate and reproduction

Hidden.lean proves algebraic properties in an exact scaled model, including
the selected projection identity, gate bounds, connection sign symmetry,
synchronization under equal inputs, price comparison and the minimum of
the five supplied prices. The tests check the menu, rankings, prices and
receipt. The proofs assume measured lengths. They do not verify compilation,
floating-point behavior or execution. No bound was established for the
other screened projections, alternate mixtures or all x86-64 programs.

From research/shortest_x86 on Linux x86-64 with GNU C++, Python 3.11+
and Lean 4.19, run the following commands.

```sh
lean -DwarningAsError=true projections/Hidden.lean
python3 -m unittest projections.test_hidden
python3 frontier_cli.py projections NEW_DIR CACHE SEED B0_IMAGE
python3 projections/standalone_check.py NEW_DIR/best.run 3c884a51b8c2975df7ae4877b38f8524ca3b1f0bfc3652eac42f5a650d7ee393 SEED/raw
```

Use the [neural benchmark](../neural/README.md) output directory as SEED
and its CACHE and B0_IMAGE. inputs.json pins the required files. The
recorded run checked the input digests separately. The CLI now checks
them before building. screen.txt holds the sampled statistics, result.json
the measurements. The cached verification substitutes the forecast trace
in a diagnostic build, checks the decoded labels and compares the full
output to the manifest-verified reference. The standalone command runs
the trusted executable from a fresh directory with empty environment and
closed input.

## Measurements

Search took 378.629804 CPU seconds including 71.816378 for the control
setup and screen. The five subsequent stages cost 21.822312, 90.433299,
56.382902, 68.194774 and 69.874831 CPU seconds in table order. The first
stage only packages the already encoded control. Cached replay took
94.511832 CPU seconds. With orchestration, the benchmark used 473.189882
CPU seconds, 528.023324 wall seconds and 228,664 KiB peak single-process
RSS. Historical cache and seed production, separate digest checks, tests,
Lean and development probes (including an abandoned misaligned input
probe) are outside the benchmark. No end-to-end cold training time is
inferred from these measurements.

The [standalone receipt](standalone.json) records a successful independent
run of the selected ELF. It exited zero with empty stderr, created no
extra files and reproduced all 3,141,622 bytes exactly. The raw reference
also matched the concatenation of all 14 individually verified manifest
files. The decoder used 1,282.162372 user and 11.200974 system seconds
(1,293.363346 CPU seconds), 1,306.789458 wall seconds and 757,952 KiB
peak RSS. Search, cached validation and successful standalone decoding
sum to 1,766.553228 measured CPU seconds. An earlier standalone process
received SIGKILL after about 14 minutes of wall time. Its CPU usage was
not recovered and is excluded. The retry used the same executable digest
after removing temporary forecasts from the in-memory filesystem.
