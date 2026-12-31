# Causal expert search for the Calgary x86-64 reader

Run from the MinArc root with the [shared corrections prerequisites](README.md#reproduction).
Use a fresh output directory. CONTROL is the pinned 571259-byte input, not the
571239-byte control rebuilt by this search. CACHE supplies the two original
raw signals and PPM levels files. CAL holds the 14 original files.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" causal-experts bench "$OUT" "$CAL" "$CONTROL" "$CACHE"
python3 "$cli" causal-experts audit
python3 "$cli" causal-experts cached "$OUT" "$CAL"
python3 "$cli" causal-experts native "$OUT" "$CAL"
python3 -m unittest research.shortest_x86.sharing.test_experts
```

The audit checks the published receipt. Both replay commands pin the ELF
to the published winning hash. Cached replay rebuilds the inner decoder
and substitutes the verified forecasts. Native replay runs a private
copy of the untouched ELF in an empty directory with no input or cache.
Only native replay establishes standalone reconstruction. Run trusted
code on an isolated Linux x86-64 host.

## Search space

Start with plan 23 of shared corrections. Generate the same expert header
for measurement and decoding. No per-file choices, trained weights or
forecast cache travel with the executable. These are small experiments
on the transformed Calgary stream, without out-of-sample claims.

* **PPM confidence.** Split the eight correction rows by absolute PPM
  stretched log odds above four and two prior teacher misses. The control
  uses three misses. This gates the correction, retaining the PPM feature.
* **Recurrent word context.** Update a 32-bit base-33 hash of ASCII
  letters on completed bytes. At a delimiter, retain the last nonzero
  hash. Mix it with the current leading-one bit prefix to select an online
  weight vector in 8192 reserved rows. This predicts bits conditioned on
  the preceding token. Hash collisions and a zero sentinel are allowed.
  It adds 8512 × 18 × 4 = 612864 bytes of zero-initialized weight storage.
  It does not train a vocabulary softmax or reproduce an LSTM.
* **Joint pricing.** For every graph compile both original and transposed
  state-table layouts and price the complete packed Linux image. The two
  layouts represent the same logical table. Transposition is an existing
  decoder option, now crossed with each generated predictor.
* **Adaptive capacity.** After three correct teacher decisions, use 12
  roles instead of 16, including at startup. Skip the last four on both
  forward and learning passes. This varies active history computation,
  leaving storage fixed.
* **Cross-file sharing.** Pool file-specific prefix rows by text versus
  other file IDs, preserving the remaining banks and online state.

The joint graph combines all four predictor changes. Screen six plans on
262144 book1 decisions using ideal loss. Visit all in ascending loss order,
breaking ties in declaration order. Run all 18022496 events from zero in
each model. The cache is upstream of these changes. Inferred object bits
are checked by the existing arithmetic verifier. Price both layouts in
row-first order and keep the first smallest. Check each unpacked ELF
against the original inner image.

Experts.lean checks properties of the model definitions for the five
changes. ExpertLedger.lean proves attainment and minimality among the
12 recorded pairs, assuming the measurements. The Python audit binds
the ordered grammar, generated source hashes, component sums and tie
rule. The proofs do not verify the compiler, floating-point arithmetic,
cache production or machine-code execution.

## Calgary results

| Graph | Prefix bits | Main | Packed rows | Packed columns | Best ELF | Change |
|---|---:|---:|---:|---:|---:|---:|
| Control | 95721.07 | 496323 | 13233 | 13247 | 571239 | 0 |
| PPM | 95721.28 | 496319 | 13261 | 13256 | 571258 | +19 |
| Word | 95742.14 | 496379 | 13266 | 13268 | 571328 | +89 |
| Capacity | 95762.45 | 496562 | 13246 | 13236 | 571481 | +242 |
| Transfer | 95721.07 | 496332 | 13237 | 13249 | 571252 | +13 |
| Joint | 95770.13 | 496599 | 13315 | 13316 | 571597 | +358 |

Every image also pays 1080 loader and mask bytes, 37781 seismic bytes,
4573 line-break bytes and 18249 physical raster bytes. Packed cost
includes the seismic header. The PPM route saves four arithmetic bytes
but adds at least 23 packed bytes over the control. Transfer ties on
book1 and loses on the full input. The 570420 target remains 819 bytes
away. This experiment gives no evidence of an improved minimum.

The grid consumed 368.161 CPU seconds in 880.788 wall seconds, including
8.217 setup, 16.253 screening, 246.088 full forecasting and arithmetic
verification, 97.344 linking and handoff, and 0.258 other CPU seconds
(rounding applies). Peak child RSS was 91340 KiB. The independent control
rebuild used 39.107 CPU seconds in 99.165 wall seconds. Timings include
parent and waited user and system work. The existing control, cache and
corpus are inputs. Prior production costs, tool setup, editing, inspection,
proof and test runs, Git operations and remote CI are outside these meters.

## Reconstruction and failed-run accounting

The [trace-assisted replay](experts-cached.json) compared all 3141622
bytes with the concatenation of the 14 manifest-verified files. This
took 55.860 CPU seconds, 63.268 wall seconds and 234044 KiB peak child
RSS. The independently rebuilt control and grid winner were identical.

Five standalone attempts ended with signal 9 and zero output. The first
four ran the identical control ELF directly. The fifth used the released
native command on the winner. The host OOM counter increased from 114
to 115 during the [fifth attempt](experts-native.json). This is consistent
with memory pressure but does not identify a killed PID.

| Attempt | CPU seconds | Wall seconds | Peak KiB |
|---|---:|---:|---:|
| 1 | 10.594 | unmetered | 407192 |
| 2 | 6.074 | 15.692 | 483352 |
| 3 | 4.033 | 10.932 | 446744 |
| 4 | 93.028 | 137.544 | 566296 |
| 5 | 362.190 | 364.040 | 646936 |

The first four entries count child CPU only. The fifth includes 0.122
parent CPU seconds. Total measured CPU across both builds, successful
trace-assisted verification and the failed standalone attempts was
939.047 seconds. This is a measured size minimum with standalone
verification outstanding. No new default decoder is installed.
