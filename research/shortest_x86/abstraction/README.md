# A conditional minimum for full Calgary

Run from the repository root with Lean 4.19 on PATH.

```
python3 -m optimization.x86 proof-search abstract audit
python3 -m optimization.x86 proof-search abstract bench OUT SEED TRACE WINNER CALGARY
```

Use a new private OUT directory. SEED is the 569,449-byte FIFO build,
TRACE its full 18,022,496-row forecast, WINNER the pinned 569,445-byte ELF,
and CALGARY the original 14-file directory. The private run requires the
existing Linux x86-64 packing toolchain. It checks hashes, rebuilds the
winning binary and requires exact standalone output. Publish only aggregate
measurements. CI checks the proof from the receipts without the corpus.

## What is covered

* Recursive prefix recipes from ../recipe_proof on the original inner ELF.
  The 128 normalized settings cover arbitrary compositions and both layouts.
  A capped prefix returning exactly the cutoff supplies a lower bound.
* Nine separately packed correction readers. Starting with the old context,
  once all its bands close, propose history XOR (history shifted right by t)
  XOR (forecast shifted right by 11), for t from 1 through 8. Order by
  recoverable Q24 loss on the first 524,288 rows at grid 4 and width 256.
  This screen changes order only. Every tap receives a full scan.
* For each reader use grids 1, 4 and 16, widths 2^0 through 2^17 and
  dense or sparse storage. All signed nibble vectors are bounded, including
  those that would exceed the reader capacity. Their inclusion relaxes the
  lower bound. The projected history key groups decisions sharing one
  weight. The implied decisions still update history. The base network,
  updates, stationary correction table and forecast are fixed.

The two branches form a union. Repacking a changed reader with arbitrary
recursive settings, training other networks, dynamic corrections and
other x86 programs are outside this certificate.

## How exclusion works

For each fine context compute the least loss over 16 weights. Independently
minimizing over the fine contexts relaxes every coarser table. For dense
storage add the narrowest table price in the proposed interval. For sparse
storage split each three-byte ticket among at most 2^(hi-lo) copies.
Subtract from zero-weight loss only the positive savings above those
fractional prices. One byte is 2^27 loss units. Round up once.

Dynamic programming finds a cover with the fewest contiguous bands for these
bounds. Failure to cover any width aborts certification. Lean checks all
routes and intervals, proves the relaxation and carries it through the
arithmetic transcript to physical bytes. Transfer requires a mapping to a
covered candidate of equal or lower cost. The expansion theorem checks the
inherited routes independently before attributing a possible win to a new
route. Prefix scores alone never certify exclusions.

## Trust boundary

Lean checks the generated theorem from Abstract.lean, QuantEnvelope and
Recursive using the measured integers. It assumes the prefix floors and
attainment, and that real implementations satisfy Realizes (slot totals,
multiplicity, normalized arithmetic transcript, padding and storage).
The trace, compiler, scanner, ELF execution and measurements are empirical.
The audit checks structural consistency and hashes recorded in the receipts.
A private rebuild is needed to reproduce those measurements.

Each of 18 sample streams was encoded, decoded against the forecast,
linked and checked through the outer unpacker. Only the winner underwent
full standalone replay. Costs for building and scanning, prefix search,
native replay and proof audit are separate. Reader timings are nested
inside the scan. Existing seed and trace production are upstream inputs.

The first pass closes all 972 choices in 151 intervals at the 569,445
threshold. For a stronger bound take the minimum of the singleton bounds
and solve the interval cover again at that threshold. Lean checks the
resulting 262 intervals at 569,688. The smallest linked correction sample
is 569,689. This leaves one byte between the bound and the sample size
and no gap for the union under the stated hypotheses.

The winning breakdown is 493,661 main + 37,467 seismic + 4,573 breaks +
18,249 stored raster + 1,080 loader + 14,415 packed prefix (including
decoder, constants and shared data). Four trailing zeros are free.
Corrections replace that prefix and add ten framing bytes and either
ceil(width/2) bytes or three bytes per nonzero. No external model file.
Three interrupted standalone attempts are reported separately.
The audit verifies the prior standalone receipt against the identical binary hash and target digest.

Fresh scan and sample CPU was 160.040 s and fresh prefix CPU was
187.168 s. The three signal-9 runs used 907.271, 413.828 and 766.521
CPU s, respectively, with no output. Total for those five measurements
was 2,434.828 CPU s. Exclude the prior successful replay (1,369.122 CPU s,
777,628 KiB peak RSS) from that total. The fresh verification of standalone
behavior is by binary identity with that archived replay. The rebuilt file
and the manifest-ordered originals were independently hashed and matched
both ends of the receipt. There was no fresh successful execution.
Proof audit time is reported by the command separately. These measurements
exclude exploratory builds, CI and development time.
