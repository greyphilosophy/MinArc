# Binary recurrence search

Run `python -m optimization.x86 finite-field` to check the recorded sizes and
regenerate the Lean witness in memory. The benchmark is opt-in and preserves
archive defaults.

## Experiment

The control is the single-bank [split reader](../split/README.md). Each file
starts cold. Both variants contain both decoder paths. The field version
adds a causal expert to the final neural probability for book1 and obj2 and
to the raster mixer's coding probability for pic. Learning in the underlying
models stays unchanged. Cached cold forecasts therefore suffice for encoding.
Both standalone readers recompute their predictions from scratch.

For each bit, score all eight GF(2) masks on the preceding three bits using
the last 32 observed transitions. Include implied object bits in history.
After 35 bits, choose the first least-error mask in numeric order, which
prefers lower degrees. At most two errors enable a 1/16 mixture with the
smoothed vote, using (33-errors)/34 for a one prediction and (1+errors)/34
for a zero prediction. The mask needs no side channel. Constants, update
code and any alignment changes are included in the linked reader. There
is no external selector because each executable implements its own policy.

## Reproduction

Use a trusted GCC 14.2 x86-64 Linux build with POPCNT. Prepare ROOT and CACHE
using the split benchmark (CACHE is its WORK, including 0, 11, 13 and cold
traces for 0 and 11). OUT must be new. Keep inputs and executable files local.

```sh
python -m optimization.x86 finite-field "$ROOT" "$CACHE" "$CAL" "$OUT"
python -m unittest research.shortest_x86.finite_field.test_field
```

The benchmark checks the Calgary manifest, executes each ELF with empty
environment and no input, compares all output bytes, and emits results.json
and Prices.lean in OUT. The control raster stream comes from the cached
split packet. The field raster stream is encoded from the original pixels.
Elapsed times reflect concurrent work and are not controlled speed estimates.

## Proof scope

Field.lean checks binary representation and inversion, exhaustive selection
and least exact degree, GF(4) embedding, Frobenius orbits, quadratic uniqueness
at three points, deterministic residual replay, sparse residual bounds and
two-way total-cost selection. The GF(4) and sparse coding results are
mathematical examples. The native experiment uses GF(2) and arithmetic coding.
Prices.lean proves the minima from measured byte counts. Native compilation,
the link between C++ and the model, and the observations themselves remain
empirical. The search fixes the window, gate and blend. It does not bound
larger recurrences, other fields or other standalone readers.
