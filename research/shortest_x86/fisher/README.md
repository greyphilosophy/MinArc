# Neural calibration on Calgary

This opt-in x86-64 search regenerates the 569,117-byte four-rate reader
from the depth-32 generator. It uses 256 recurrent lanes with carry factors
12/16, 14/16, 10/16 and 15/16 in groups of 64. The word projection reads
the first group. The base executable matches the earlier architecture
search SHA-256. No production archive dispatch changes.

This adapts the ideas behind OCA1 to the neural reader's floating point
logits. It does not implement the OCA1 wire format.

* APM interpolates adjacent residuals in 33 log-odds bins in each of
  three tables (prefix, hashed prefix/order and recent bits). Add their
  sum, clipped to ±4, using the existing approximate exponential. Update
  each endpoint by its interpolation weight times (bit − calibrated
  probability)/64. Zero state needs no transmitted initialization.
* Fisher tracks a decaying diagonal curvature estimate per correction
  bank and channel. Multiply the existing correction step by a binary32
  approximation to 1/sqrt(1 + curvature/16). Decay is 255/256 per active
  update. The original teacher and recurrence continue learning.
* Both uses the uncalibrated probability for the Fisher update, keeping
  calibration downstream of the neural learner.

## Full corpus results

All 14 manifest files, 3,141,622 bytes, in sample. The neural stream
covers 12 files with 18,022,496 bit decisions including 8,064 implied
bits. The arithmetic reader checks every coded decision. The table uses
the cheapest of two orientations and keys 0 and 87 per mode.

| Mode | Main | Packed reader including geo prefix | Fixed | ELF | Change |
|---|---:|---:|---:|---:|---:|
| base | 492931 | 14817 | 61369 | 569117 | 0 |
| apm | 493424 | 15020 | 61369 | 569813 | +696 |
| fisher | 492932 | 14882 | 61369 | 569183 | +66 |
| both | 493425 | 15102 | 61369 | 569896 | +779 |

Fixed bytes include 37,467 remaining geo bytes after the packed 4,800,
4,573 side bytes, 18,249 raster bytes and 1,080 framing bytes. The mode
and constants compile into the reader. No model, selector or dictionary
is supplied separately. Fisher lost one main byte and 65 packed bytes.
APM increased ideal loss in both coding groups by about 451 and 43 bytes.
The four searches including setup and repacking cost 1,726.02 CPU seconds.
The four standalone replays cost another 4,674.34 CPU seconds. All four reproduced the manifest exactly. The JSON records times for each phase and standalone peak RSS in KiB.
Setup is included in forecast cost. Shared seed and signal preparation,
proofs, CI and development are excluded.

## Reproduce

Run from the repository root on Linux x86-64 with GCC 14.2 and Lean
4.19. Use a fresh output directory, the pinned recall-depth 571,239-byte
seed, originals matching research/calgary.sha256 and the expanded causal
cache pinned in suffix/screen.py.

```sh
for mode in base apm fisher both; do
  python3 -m optimization.x86 apm-fisher "$OUT" "$SEED" "$CAL" "$SIGNALS" "$mode"
done
python3 -m optimization.x86 apm-fisher verify "$OUT" "$CAL"
lean -DwarningAsError=true "$OUT/FisherPrices.lean"
```

Verify runs the cheapest executable per mode with closed input, empty
environment and empty working directory, comparing all output bytes.
Keep executable artifacts local. For a corpus-free check of committed
receipts and the generated table run:

```sh
python3 -m optimization.x86 apm-fisher audit
python3 -m unittest research.shortest_x86.fisher.test_model
lean -DwarningAsError=true research/shortest_x86/fisher/Calibration.lean
lean -DwarningAsError=true research/shortest_x86/fisher/FisherPrices.lean
```

Lean proves context separation, conditional index and gain bounds, a
credit identity, deterministic replay given identical transitions, and
the attained minimum over the 16 recorded charges. The conformance test
compares binary32 outputs of generated C++ and Lean on 64 steps. These
checks do not prove compiler equivalence, the measured costs themselves,
or optimality outside the measured grid.
