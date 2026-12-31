# Sharing across three hidden units

The minimum on this six-program menu is **571,319 bytes**, one byte below
the single-unit control. The winning program uses three projections and
one oriented magnitude activation. It changes the predictions but the
coded main stream has the same length. The packed prefix saves one byte.

| Program | Main | Packed prefix | Whole ELF |
|---|---:|---:|---:|
| Single-unit control | 496391 | 13218 | 571320 |
| Original three with shared scaling loop | 496381 | 13283 | 571375 |
| Shared input, three gates | 496380 | 13235 | 571326 |
| Shared clip | 496403 | 13238 | 571352 |
| Shared oriented magnitude | 496391 | 13217 | 571319 |
| Shared softsign | 496401 | 13249 | 571361 |

The original three gates shared one output loop and reproduced the prior
496381-byte stream's entire forecast trace. Dispatch and temporary storage
in this implementation came with a 42-byte larger packed prefix than the
prior unrolled version. The other loop variants change the predictor
and are separately recoded. The shared input fans the control projection
out to three different gates. The uniform loops use each gate's three
highest-ranked projections from the earlier 1935-entry screen. They
share activation, scaling and output indexing in generated source.
Compiler transformations are unrestricted. The winner applies
abs(z) × x[15] / 4 to x[0]+x[16], x[16]+x[0]/2 and x[0]−x[7].
All three units retain separate learned connections. Relative to one unit
they add 192512 bytes of zero-initialized weights plus two feature floats.

The [original experiment](README.md) specifies the screen and seed.
The same 1001 loader, 85 mask, 4573 line-break, 37781 seismic and 18275
picture bytes and four-byte implicit suffix deduction apply to every row.
The prefix includes compiled weights initialization logic and constants.
No cache or model selector is shipped. Pricing uses the final file length
after testing both loader handoffs. All streams pass interval decoding.

[Shared.lean](Shared.lean) proves common-loop factoring, fanout and
broadcast identities, replay under equal features, the original trio's
break-even threshold and minimum among the six measured prices.
It assumes the lengths supplied by the benchmark. The compiler, trace,
floating-point behavior and executable are tested empirically. This
certificate excludes other branches, combinations and code generators.
The screen reuses training statistics and gives no generalization bound.

From research/shortest_x86 with the same inputs as the original experiment:

```sh
lean -DwarningAsError=true projections/Shared.lean
python3 -m unittest projections.test_sharing projections.test_hidden
python3 frontier_cli.py shared-hidden NEW_DIR CACHE SEED B0_IMAGE
python3 projections/standalone_check.py NEW_DIR/best.run 01954c827fae20c07a35144caa987b26a8331bddfb595c361b0f450e5967c74d SEED/raw
```

[shared.json](shared.json) records 181.701775 CPU seconds for input
validation, ranking the existing screen, rebuilding six full forecasts,
coding and packaging. Cached reconstruction took 103.998083 CPU seconds.
Including orchestration, the benchmark used 285.705910 CPU seconds,
311.946545 wall seconds and 229296 KiB peak single-process RSS. These
exclude prior cache, screen and seed generation, development, tests and
proof checking. The diagnostic replay matched the 3141622-byte reference.

The [standalone run](shared_native.json) reproduced every byte from the
winning ELF in an empty working directory with closed stdin, no trace,
no environment, zero stderr and exit status zero. It used 1516.353023
CPU seconds, 1533.411109 wall seconds and 757784 KiB peak RSS. With
the search and cached check this totals 1802.058933 CPU seconds.
The [first attempt](shared_interrupted.txt) failed a combined assertion
after its last sample at 841 wall seconds. The columns record elapsed
seconds, user and system ticks (100 Hz), and resident pages. At least
821.50 additional CPU seconds were spent, bringing the measured lower
bound to 2623.558933 CPU seconds. The exact cause and final counters
were unavailable. The retry used the same bytes with separate diagnostics.
