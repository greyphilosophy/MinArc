# Constructing expert banks from lagged byte histograms

Run from the root on Linux x86-64 with GCC 14.2 and Lean 4.19.

```sh
python -m research.shortest_x86.capacity.synthesis /tmp/cal/book1 --jobs 3 --output /tmp/book.run > /tmp/report.json
python -m unittest research.shortest_x86.capacity.test_synthesis
```

The serial optimizer accepts `--synthesis INPUT OUTPUT`. Keep the image local.
The experiment fixes 32 experts and the trust winner's rates 14/64 and 4/64,
steering 9/16 and 131072-miss transition. The summed predictions are averaged.
Only the loss weighting and recurrent width vary.

1. Same and pooled compare normalized histograms exactly. The experiment
   deliberately uses the coarser equivalence of common modes, ties to low byte.
2. gain represents the split versus merged empirical likelihood ratio over
   the given alphabet. exactBits compares it to powers of two. The report
   uses a cheaper separate diagnostic, counts of correct modal predictions
   with separate contexts, two groups and one pooled group. Their differences
   measure lost hits. No entropy estimate is charged as an actual stream.
3. bottleneck proves minimal discrete factorization of the mode labels by
   injectivity. The rank field counts distinct modes, also the number of
   distinct standard basis rows in the one-hot matrix. Using that count as
   recurrent width is an experimental choice.
4. For each observed context byte, set a table bit when its mode equals
   the corpus mode. Unseen contexts use zero. Allocate floor(32 times
   group-one frequency) experts to that class, clamped to 1 through 31.
   Both banks predict every bit. Matching experts get 1.5 times the update,
   others 0.5 times. The table occupies 256 bytes before compiler effects.
5. Test byte lags 1 through 4 with zero padding. latest and older describe
   the history recurrence.
6. causal proves equal prefixes give equal routes for a fixed table.
   Hindsight enters through compiled constants. No decoder sees the histogram.
7. grid constructs the original reader, each distinct new width with original
   routing, and each lag partition at width 27 and its own measured width.
   Plan fields are lag (zero for original routing), width, split and mode
   count (zero for the baseline).
8. The generated Lean proof checks grid equality from empirical counts,
   distinctness, accounting and minimum across three stripped ELF builds
   per row, in order -Oz, then adding -fno-tree-ter or -fno-inline.
   Histogram collection, compilation, lengths and exact replay are empirical.
   Each row records the hash of its smallest build, independently replayed
   with empty working directory and environment and stdin from /dev/null.
   The other compiler variants are priced only.

## book1, 768771 bytes

| Routing | Width 27 | Measured width | At measured width |
|---|---:|---:|---:|
| Original | 242487 | 21 | 242495 |
| Original | 242487 | 20 | 242517 |
| Original | 242487 | 19 | 242547 |
| Lag 1 | 243140 | 20 | 243097 |
| Lag 2 | 243071 | 21 | 243057 |
| Lag 3 | 243682 | 19 | 243537 |
| Lag 4 | 243624 | 19 | 243419 |

The original 32×27 wins all 36 prices with a 240527-byte terminated
stream and 1960 bytes for all other ELF contents including headers,
alignment, reader, initialization, routing and constants. No side data.
The best learned partition costs 282 extra stream bytes plus 288 extra
reader bytes. Width 21 with original routing misses by eight bytes while
reducing writable segment reservation from 119097475 to 93734275 bytes
(includes output, excludes stack). Search, compilation, per-row encoding
seconds, verification and proof checking are offline costs. The benchmark
ran the nine baseline and partition plans and three width controls in two
batches. Only this finite family is certified.
