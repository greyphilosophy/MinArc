# Four-cell cycles on the compact augmented reader

Run in output_search on Linux x86-64 with GCC 14.2 and binutils 2.44.
Use new private directories. The trace is the unmodified base model, in
manifest order. The inherited reader requires a recognized resource fork.

```
python3 -c 'from compact_search import *; o=Path("cache"); o.mkdir(mode=0o700); print(run_case(calgary(Path("/tmp/cal")),o,True,True))'
python3 cycles.py /tmp/cal cache/aug-shared.trace private
python3 -c 'from cycles import *; o=Path("private"); print(certificate(json.loads((o/"cycles.json").read_text()),o))'
python3 -m unittest test_cycles
lean -DwarningAsError=true Cycles.lean
lean -DwarningAsError=true CyclePrice.lean
```

The screen folds complementary forecasts into 128 bins. A single compile-time
shift links each bin to another within a group of four. The adjustment uses
both signed residual histories, updated only after the bit is known. Decay
keeps each sum within ±1,048,576 by induction. The base model always trains
on its original forecast. Modes 11–13 use shifts 1–3. Modes 14–16 mirror
their arithmetic intervals to encode XOR differences from the preceding
byte within each four-byte group. An incomplete group needs no padding.
This preserves the ideal likelihood of each outcome but rounding and reader
size can change. Forecast hashes are in original bit coordinates.

Starting with the lowest total log loss, follow the best repair of the
largest 64 KiB block regret. Restart on a repeat. The repair graph need
not be a permutation. Restart ensures coverage even for self-loops. Evaluate
all three mirrored forms too. The joint statistic counts adjacent pairs
of blocks beating baseline. Its signed numerator divided by 47² gives
empirical covariance. Overlapping pairs are descriptive, not independent
replications. No claim of search speedup or held-out generalization.

The receipt combines two overlapping runs (base plus shifts and three
mirrored forms). The order field is the logical search order. Timings
for each batch include child CPU, so add CPU but do not sum wall times.
The capture field includes both initial layouts. A single rerun writes
one elapsed field and reuses the supplied cache. No trace, image or corpus
is shipped. Peak RSS fields are process maxima, not aggregate memory.
Lean proves finite shift properties, the positive covariance comparison,
a conditional generator budget, reconstruction identities, the byte
break-even condition and the minimum of the listed prices. Python checks
the receipt and private images. The compiler and native execution remain
outside the Lean proof.

All three shifts improved ideal loss in all 48 blocks, so the win indicators
have zero variance and give no evidence of positive covariance. The walk
closed at 11 → 12 → 11. Shift one won by 262 bytes (443 packet bytes saved,
181 additional reader bytes), without XOR. The best XOR version cost 101
more bytes. Capture, initial search including screen, and additional XOR
batch used 167.673, 452.775 and 259.571 CPU seconds. Timings include
overlapping jobs and variable host contention. The 880.020 CPU second sum
excludes tooling setup, cache copying, report assembly, tests and proofs.
