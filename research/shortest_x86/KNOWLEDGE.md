# Round 13 · predictor discovery

**573,498 bytes** remains the smallest verified Calgary executable in this
finite search. The best prediction and the best deployment differ.
[round13.json](round13.json) contains the complete prices and gain ledger.

| Candidate | Gain in bits | Main bytes | ELF bytes |
|---|---:|---:|---:|
| Control | 0 | 497,190 | 573,498 |
| Approximate matches | +26.32 | 497,187 | 573,839 |
| Numeric templates | −730.95 | 497,281 | 573,851 |
| Translated byte alphabets | −576.47 | 497,262 | 573,858 |
| Error of error | −272.01 | 497,224 | 573,668 |
| Joint representation | −41.63 | 497,195 | 573,822 |
| Prefix leader, mask 30 | −2,974.91 | 497,562 | 574,603 |
| All five | −2,961.20 | 497,560 | 574,596 |
| Distilled 64-entry table | −21.44 | 497,193 | 573,607 |

## What survives

* The screen used the first 262,144 decisions. Mask 30 (all except
  approximate matching) gained 4.64 bits there. The prefix is part of
  the benchmark. This is an exploratory result on one corpus.
* Mask bits in ascending order select the five individual rows above.
  Each selected expert updates from its own probability. Add its signed
  correction to the base and clip the combined result once to 0 through 4095.
  Reordering the terms preserves the forecast. Numerical equality is tested
  at every observed decision, independently of SHA-256 signatures. No two
  individual correction sequences were identical.
* The screen selected the teacher. Fit eight students to its clipped
  corrections on the first half of the prefix. The candidates bucket the
  probability into 4, 16, 64 or 256 bins with optional XOR of previous
  prediction errors. Rounded means fit each bin. Choose the nonzero table
  with smallest squared error on the second half, breaking ties by size
  then enumeration order. This is validation data because the teacher
  was chosen using the whole prefix. Squared error fell from 21,012,600
  to 18,125,266. The 64-entry student saved 996 whole-file bytes relative
  to the teacher, yet cost 109 extra bytes relative to the control.
* All 80 one-expert removal comparisons are retained. The matching
  contribution was positive in all 16 contexts, ranging from 13.71 to
  26.32 bits. Every other contribution was negative in all 16. Matches
  helped in 174 of 276 blocks. This is evidence for studying cheaper match
  reuse. It does not establish generalization to another corpus.
* For each permitted mask, search every contained subset to choose a
  predictive winner and separately the cheapest file. Deployment drops
  all five. The archive retains losing predictors and interactions.

## Evidence and exactness

At each decision the cached unsigned value is twice the round 12 base
forecast plus the true bit. Only the forecast enters prediction. For a
one the nominal probability is (2p+1)/8192. For a zero use its complement.
Gain sums the base log loss minus the trial log loss. Finite arithmetic
intervals and termination make the physical size a separate measurement.

The SQLite file contains both runs. Each 65,536-decision chunk stores
six little-endian signed 16-bit columns compressed together with zlib.
They are the base value and five signed corrections. This suffices to
recompute every subset's gain at every decision. A digest protects each
uncompressed chunk. Saving the run rereads and compares all event bytes.
The database includes labels and is research data. The decoder never
reads it. The full base trace was recovered from the saved database and
compared byte-for-byte with the original.

All 33 streams were encoded and decoded against the 18,022,496 labels.
The subset checks consume stored forecasts. The student rebuilds its
state during decoding. Each reader CHECK build restores the complete
inner ELF. The control and five singleton payloads and ELF hashes must
match round 12. The winner rebuilt to the previously executed SHA-256
a4190bb874ee30d3dea15e45913ae72f226a5773058a73b960b9c0aeaa3b4e28.
All 14 input file offsets, lengths and hashes and the concatenated
3,141,622 bytes were verified against that replay. Losing ELFs have
no separate end-to-end execution measurement.

[Knowledge.lean](Knowledge.lean) proves gain additivity, append-only
retention, substitution on the observed domain, canonical addition,
the per-bin squared-error identity and cost-aware pruning. The generated
proof checks measured prices, microbit scores and the finite minimum.
The extension theorem takes the earlier minimum as a premise. Exact
lengths, floating point measurements and runtime behavior are empirical
inputs. The history option rebuilds the preceding chain as well.

## Cost and reuse

The winner contains 497,190 arithmetic bytes, 5,702 side bytes, 37,783
seismic bytes, 18,275 picture bytes, 12,968 packed reader/header bytes
and 1,580 loader bytes, including ELF framing. No discovery data is shipped.

| Completed round 13 phase | CPU seconds |
|---|---:|
| Screen, including evidence compiler | 1.954 |
| Screen persistence | 0.203 |
| Student fitting and selection | 0.337 |
| Full evidence scan | 12.405 |
| Full evidence compression and readback | 12.860 |
| All 33 payload round trips, builds and reader checks | 585.708 |
| Lean checks | 6.228 |
| Winner verification and database publication | 0.032 |
| Total from cached trace | **619.726** |

Build CPU includes five worker processes and their children. The timed
build took 127.417 wall seconds. Timings are host measurements. The
55,824,384-byte database is an optional research cost. Published CPU
sums completed benchmark stages. Development, tests, package copying
and failed build attempts are excluded. Two early worker launches lacked
reference files, so the completed run repeated their work. Their exact
CPU was not recovered.

The trace capture, trace validation and forecast generation previously
cost 1,721.868, 1.619 and 149.865 CPU seconds respectively. The identical
winner's prior replay cost 3,278.022 CPU seconds (3,552.722 wall seconds,
757,532 KiB peak). Including those once gives 5,771.100 CPU seconds.
This excludes previous rounds of model exploration.

Run from research/shortest_x86 using round 12 dependencies plus NumPy.
The database includes decoded labels. Treat it as corpus data. The
recover command writes a new file and refuses to overwrite an existing one.

```sh
db=MinArc-Calgary-Knowledge.sqlite
key=f6758dbdb220d3f8bc5f61f05fcbc4d8a22f15eae186afd0ee5cd4c676345628
python knowledge.py inherit "$db"
python knowledge.py event "$db" "$key" 500000
python knowledge.py recover "$db" "$key" trace.bin
python knowledge.py bench trace.bin cc580.zip calgary round10.run next.sqlite --jobs 5 --output round13.run --receipt local.json
python knowledge.py check
python knowledge.py check --history
python verify_frontier.py 13 round13.run calgary
python -m unittest test_knowledge test_relations test_families
```
