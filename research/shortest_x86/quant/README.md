# Quantized online correction

Run from the root on Linux x86-64 with GCC 14.2 and Python 3.12.

    python3 -m optimization.x86 quant NEW_DIR INCUMBENT FORECAST CALGARY

Use the 570198-byte suffix winner and its 72089984-byte forecast (generate
with the suffix build command). Both digests are checked. CALGARY holds
the fourteen originals. The command runs the winning executable locally.
Use trusted inputs. No change to General or its archive format.

Each plan lists table size, discarded confidence bits, weight grid in
256ths, strength reduction flag, learning divisor and error feedback flag.
The table is indexed by history XOR confidence. Quantization changes
values, with int storage and zero initialization. No weights ship.
The update retains the division remainder when enabled, losing any
overflow at weight saturation. No-feedback divisors above 32767 freeze
the zero state. Screen 162 plans on 524288 decisions and exclude unchanged
prefixes from promotion. Take the largest estimated saving per grid and
feedback setting, then replay all six across 18022496 decisions.
These are coupled choices, not controlled estimates of each factor.
For each nonunit grid also cancel the shared factor in the division and
compare complete decision digests. This is an algebraic simplification,
with no guarantee of fewer instructions after compilation.

| Best per group | Main | Packed | ELF |
|---|---:|---:|---:|
| Control |495559|13270|570198|
| Without feedback |496581|13345|571295|
| Feedback |495670|13351|570390|
| Best estimated stream |495654|13372|570395|

The eight-cell feedback plan loses 111 stream and 81 packed bytes.
Fixed costs are 37467 seismic body, 4573 side, 18249 raster and 1080
loader. The packed column already includes the 4800 seismic header.
Prices.lean proves the minimum across 22 builds, including both layouts.
Quant.lean covers grid bounds, indexing, conditional replay equivalence,
feedback arithmetic and cancellation on magnitudes. The tests check the
ledger and compare both implementations. No machine-code correctness or
optimality outside these builds is claimed. Only the winner undergoes
standalone verification. This is a residual experiment on a fixed teacher.

Final search cost was 193.224 CPU seconds (225.914 wall, maximum child
RSS 91520 KiB). The screen and build subtotals are included. Two preliminary
searches cost 43.662 and 36.919 CPU seconds. Preexisting cache generation,
development, tests, proofs and CI are excluded. Native costs are separate.

## Standalone evidence

The rebuilt winner compared byte for byte equal to the saved 570198-byte
control. Its SHA-256 and the digest of the manifest-order concatenation
of the 14 independently checked originals match [the prior successful
standalone receipt](../suffix/native.json). This verifies the identity
of the previously tested program and expected output. Fresh execution
did not complete. Two overlapping attempts ended with signal 9 without
CPU receipts. A separate attempt also received signal 9 after 1019.980
wall seconds, 819.941 CPU seconds and 685632 KiB peak child RSS. Cause
unknown. Total measured research CPU including pilots and that attempt
is at least 1093.746 seconds. The earlier successful replay is excluded.
