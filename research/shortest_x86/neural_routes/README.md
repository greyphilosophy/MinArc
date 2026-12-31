# Online probability routes on the shared-lookup neural reader

This opt-in command ports the PR 156 search to the 569,499-byte model.
It does not change archive formats, defaults or the independent reader.
The control is rebuilt from the large followers model using the original
shared word lookup, 4096 entries and gains 0.625 and 0.75. The executable
SHA-256 must match the pinned control before the price search proceeds.

## Reproduce locally

Use the [followers inputs](../followers/README.md) on Linux x86-64,
GCC 14.2, binutils 2.44 and Lean 4.19.0. Use a new private working
directory. It contains corpus-bearing data and executables.

```sh
python3 -m optimization.x86 neural-routes NEW_DIRECTORY PR99_SEED CALGARY SIGNALS
python3 -m unittest research.shortest_x86.neural_routes.test_routes
python3 -m research.shortest_x86.neural_routes.audit
lean -DwarningAsError=true research/shortest_x86/neural_routes/Routes.lean
lean -DwarningAsError=true research/shortest_x86/neural_routes/Prices.lean
```

The audit prints the finite table from the checked-in receipts. Full
Calgary replay is private. CI checks the proofs, receipt consistency,
synthetic forecasts and selection rules.

## Method

Use 128 equal bins of the 15-bit forecast, ternary votes from a four-byte
context match and a prefix-compatible previous byte, and optionally the
bit position. These are bytes in the transformed neural stream. Even
implied bits update both predictors. All fields start at zero. Each route
predicts both outcomes. The second route starts at the bin midpoint,
with 16 pseudo-observations for its conditional count estimate. Halve
both counts at 1024 observations. The gate uses the posterior from the
last visit to this cell, rounded to 4094 units with one additional unit
reserved for each route. An unseen cell starts at 1/4096. The fixed
gate uses 1/4. We ported the posterior to the actual odd likelihood
numerators 2p+1 and 65535−2p, preserving the 15-bit output grid.

The base predictor continues learning from its own errors. That makes
its full trace reusable across variants. The same route.h runs in the
offline recoder and in the standalone reader. Its only inputs are the
base forecast and previously decoded bits. The trace, teacher and
optimizer are absent from the image. There is no extra selector or
serialized learned state. The match table uses 4,194,304 bytes of
zero-filled storage, byte history 2,252,812, and cells 13,824 or 110,592
before compiler optimization and alignment. Only the winner is selected
for standalone replay. Every layout receives an inner image comparison
and every new stream passes the arithmetic inverse.

Lean checks the bounds, quantization and finite price minimum. Native
execution, compiler behavior and correspondence of emitted code to
the arithmetic model rely on the implementation and tests. All tuning
and comparison here use Calgary itself.

## Full Calgary prices

One continuous stream of 18,022,496 decisions including 8,064 implied
ones. Prices are full ELF bytes. Add 61,369 fixed bytes (42,267 geo,
18,253 raster and 849 net remaining bytes under the loader's packing
convention) to the main packet and packed region. The latter includes
compressed code, metadata and embedded data, so its delta is a net cost.

| Mode | Main | Packed columns / rows | Columns | Rows | Best excess |
|---|---:|---:|---:|---:|---:|
| 0 Control | 493731 | 14399 / 14420 | 569499 | 569520 | 0 |
| 4 Learned gate, fixed midpoint | 494181 | 14715 / 14731 | 570265 | 570281 | 766 |
| 5 Fixed gate, learned member | 493910 | 14728 / 14733 | 570007 | 570012 | 508 |
| 6 Joint | 494015 | 14735 / 14749 | 570119 | 570133 | 620 |
| 7 Joint by position | 493934 | 14758 / 14757 | 570061 | 570060 | 561 |

Position conditioning recovered 81 main bytes relative to the coarse
joint model. All four changes increased ideal log loss in both coder
groups. For mode 5 the increases were 166.28 and 12.98 ideal bytes.
The loss already appears before the reader is charged. This comparison
only tests the stated bins, priors, transformed stream and gate rules.

## Native replay and measured costs

The rebuilt 569499 control matched SHA-256
d8e513e0b3317d302e6dd2d2b5e260af733d368e2bac1629ab6ca3d86340c06b.
Running that selected ELF alone in a fresh directory with an empty
environment and closed input returned all 3,141,622 bytes in manifest
order, status zero, no stderr. The harness checked each source hash and
compared stdout byte for byte. Output SHA-256 was
3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124.
The nine other images were priced without standalone replay.

| Stage | CPU seconds | Wall seconds |
|---|---:|---:|
| Control rebuild, forecast, encode and two links | 462.357 | 568.403 |
| Four recodes, inverse checks and eight links | 48.045 | 56.321 |
| Successful native replay | 1381.742 | 1430.145 |
| Earlier concurrent control attempt, SIGKILL | 271.010 | 362.808 |
| Direct vs cached prefix comparison | 13.720 | 21.287 |

The first three stages cost 1892.144 CPU seconds. All metered stages
including the failed attempt cost 2176.875 CPU seconds. Wall intervals
overlap. The initial process died at 598,684 KiB peak for an unknown
reason. The retry after the build completed peaked at 777,856 KiB.
These are child process high-water marks, not simultaneous system memory.
The work used separate Python processes for build, pricing and verification.
The CLI runs them sequentially. Inputs, including the teacher trace and
seed, were preexisting. Timings exclude development, an exploratory
compile, test fixtures, proof checks, receipt formatting and CI.

Run `python3 -m research.shortest_x86.neural_routes.crosscheck NEW_DIRECTORY SIGNALS`
to reproduce cross.json. All four integrated forecast prefixes agreed
with cached recoding for 65,536 decisions each. The independent Python
test separately checks 21,600 synthetic decisions per variant.
