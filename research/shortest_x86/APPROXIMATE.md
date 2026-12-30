# Round 14 · reusing the Calgary match pointer

The smallest measured file remains **573,115 bytes**. Approximate matching
saved up to 16 arithmetic bytes. The combined predictor cost 166 extra
bytes in the packed inner program, for a net increase of 150 bytes.
The earlier separate-table experiment saved three arithmetic bytes at a
344-byte packed cost. Its loader differed, so these are changes from each
experiment's own control.

## Screen and full prices

The [receipt](round14.json) retains all 120 prefix and 120 full-trace
scores. The 262,144-decision screen comes first. The full pass covers
18,022,496 arithmetic decisions including that prefix. These are exploratory
scores on one corpus. The unchanged specialists handle geo and pic.

| Policy | Min match | Shift | Full gain, bits | Main | Packed | ELF | Change |
|---|---:|---:|---:|---:|---:|---:|---:|
| Control | — | — | 0 | 497,190 | 12,943 | **573,115** | 0 |
| One bit | 8 | 3 | −480.114 | 497,250 | 13,055 | 573,287 | +172 |
| Substitution | 6 | 5 | +89.203 | 497,179 | 13,088 | 573,249 | +134 |
| Insertion | 4 | 5 | +22.292 | 497,187 | 13,069 | 573,238 | +123 |
| Deletion | 8 | 3 | −0.601 | 497,190 | 13,090 | 573,262 | +147 |
| Combined | 6 | 5 | **+131.395** | 497,174 | 13,109 | 573,265 | +150 |
| One bit | 4 | 9 | +0.052 | 497,190 | 13,051 | 573,223 | +108 |
| Broken byte | 4 | 9 | +0.137 | 497,190 | 13,030 | 573,202 | +87 |
| Insertion | 6 | 3 | +49.695 | 497,184 | 13,069 | 573,235 | +120 |
| Deletion | 4 | 5 | +10.987 | 497,189 | 13,091 | 573,263 | +148 |

For each policy, test anchor lengths 2, 4, 6, 8 and shifts 3, 5, 7, 9, 11.
Keep the best prefix and best full-trace setting, preferring larger shifts
then longer anchors on ties. Deduplicate, drop the always-zero shift 11
and include the unchanged control. This leaves ten physical files.
Screening alone would have missed the best insertion and deletion settings.

## Causal matching

[The predictor](approximate.h) uses the existing exact matcher's ring
buffer, pointer, match length, byte prefix and bit position. The first
two policies resume prediction within a byte after the exact match fails.
The one-bit policy checks that the XOR of the prefixes is a power of two.
The other four save two pointer/length pairs across byte boundaries. These
are four 32-bit integers of zero-initialized state. They need no auxiliary
hash table. The guard requires the entire reference window to be in the
past. After two new symbols, a substitution consumes two old symbols, an
insertion consumes one, and a deletion consumes three. The combined policy
tries deletion, insertion, then substitution. For byte edits, the prefix
of the predicted next byte must agree with every bit decoded so far.

With base probability index p, add or subtract floor(p × (4095 − p) /
2^(12 + shift)) according to the predicted bit. The original mixer and
Expert learn exactly as before. The correction only changes the split
used by the arithmetic coder. The host extracts matchm and Buf from the
generated control, including the pointer update. Context-map and mixer
outputs are unused in the host match replay. Base forecasts are supplied
from the cached round 12 trace with its label bit masked out.

## Verification and cost

Every candidate has two independent zero-state passes. The decoder
reconstructs the match state from its own recovered bits and checks each
bit against the cached trace. The real SSE2 loader's check build must
recover the entire inner ELF exactly. All ten files include 37,783 seismic,
18,275 image and 5,702 side bytes. The loader costs 1,117 bytes including
ELF framing plus 105 mask digits. The packed section includes 4,800
seismic header bytes with the decoder. No trace is shipped.

The [loader](compact.S) and [replay receipt](boot.json) come from
MinArc commit a31585314bdbb913a38d73acd06bf0e8d9d32088. The selected file
was also compared byte-for-byte to that previously replayed ELF. The
earlier execution reproduced the exact 3,141,622-byte output in an empty
directory and environment. The benchmark verifies all 14 manifest
members, offsets and the complete output digest against the saved replay.
The losing files did not receive separate full native replays.

| Completed phase | CPU seconds |
|---|---:|
| Rebuild original inner program and check inputs | 16.624 |
| Prefix screen including compilation | 6.343 |
| Full trace score pass | 9.015 |
| Ten complete builds and stream checks | 236.526 |
| Lean | 14.733 |
| Winner identity and corpus checks | 0.141 |
| **Total using the cache** | **283.382** |

Build time includes four workers, compilation, arithmetic encoding,
decoding, packaging and loader checks. These tasks overlapped over
111.481 wall seconds. The combined policy took 6.966 CPU seconds to
recode and 7.016 to decode with cached base forecasts. These are included
in the build time. Its complete uncached native runtime is unknown.
The winner's saved replay cost 1,047.570 CPU seconds, 1,049.948 wall
seconds and 757,656 KiB peak RSS. Counting that once gives 1,330.952 CPU
seconds. Including the earlier teacher capture (1,721.868) and forecast
generation and validation (151.484) gives 3,204.304 CPU seconds. Older
searches, development and unit tests are outside these totals.

[Lean](Approximate.lean) proves the one-bit test, edit recognition, pointer
delay, causal reference bounds, probability bounds and synchronization
conditional on exact bit decoding. The generated certificate checks
microbit score maxima, summed file prices, attainment and a lower bound
over the 573,498-byte prior price, 94 measured loader rows and ten
complete match rows. Compiler behavior, trace fidelity and file lengths
are empirical inputs. The certificate excludes unbuilt screen settings
and does not assert global optimality.

## Reproduction

Run from research/shortest_x86. Supply the same inputs as round 13.
The knowledge database can restore the 36,044,992-byte cached trace.

```sh
python knowledge.py recover MinArc-Calgary-Knowledge.sqlite f6758dbdb220d3f8bc5f61f05fcbc4d8a22f15eae186afd0ee5cd4c676345628 trace.bin
python approximate.py bench trace.bin cc580.zip calgary round10.run --jobs 4 --output round14.run --receipt local.json
python approximate.py check --receipt local.json
python approximate.py check
python -m unittest test_approximate test_knowledge
python verify_frontier.py 14 round14.run calgary
```

The last command forces a fresh whole-program replay.
