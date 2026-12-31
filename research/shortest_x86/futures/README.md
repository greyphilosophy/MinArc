# Distinguishable futures

Run from the root with GCC supporting C++17, Python 3.11+ and Lean 4.19.
Use new private output directories. The profile events expose input bytes
in reverse order and the synthesized generator stores almost all the input.

```sh
python3 -m optimization.x86 futures CALGARY NEW_DIR
python3 -m optimization.x86 shtuka --futures CALGARY OTHER_DIR
python3 -m optimization.x86 proof-search CONCATENATED_FILE PROOF_DIR --grammar state
python3 -m unittest research.shortest_x86.futures.test_profile
lean -DwarningAsError=true research/shortest_x86/futures/Futures.lean
```

Both profile commands accept a single file (1 through 16777215 bytes) or
a directory verified against research/calgary.sha256. Calgary is one stream
of 3141622 bytes in manifest order. Windows can cross file boundaries.
No padding, end marker or cyclical continuation participates.

## Complete profile

For byte a at position i and k future bytes require i+k < n. Count distinct
substrings of length k+1 starting with a. In lexicographic suffix order,
each suffix contributes a new class for every k from its longest common
prefix with its predecessor through its length minus one. All shorter
prefixes have already appeared. The sweep therefore handles all n widths
and 256 symbols with linear space after radix doubling and Kasai LCP.
k=0 is a presence check. Counts can decrease as suffixes run out.

The program checks the area against the distinct-substring identity and
compares the actual windows at the peak byte-for-byte in sorted order.
profile.bin.positions holds a little-endian uint32 starting position for
each distinct peak word. profile.bin starts with FUT1 and a uint32 n,
then n records (one expired byte, cumulative uint32 start count), then n
byte labels of starting events. Row zero ignores its expiration. All
integers are little endian. To stream all 256 columns, in Python run

```python
from pathlib import Path
from research.shortest_x86.futures.profile import rows
for k, counts in enumerate(rows(Path("NEW_DIR/profile.bin").read_bytes())):
    if k in (2, 36315):
        print(k, counts[0], max(counts), sum(counts))
```

calgary.json records selected rows [width, first maximizing byte, count,
sum over bytes], the full file digest and measurements. The peak is
519381 futures for byte zero at k=36315. Every eligible occurrence of
that byte has a different continuation. Both entry points regenerated
the same profile and predictor. Cost covers profile generation including
compilation and model replay, before the optional shtuka projection audit.

## Two different minimal machines

* Autonomous generator, stop externally after n outputs. Let m be the
  first position whose remaining suffix occurs earlier at b. Link the
  last of m states back to b. If two of the first m states coincided,
  determinism would repeat a longer suffix. The independent substring
  checks verify the match and uniqueness one byte earlier. GEN1 stores
  n,m,b as little-endian uint32 followed by the m outputs. The generator
  replays all bytes. Calgary repeats its final 216-byte suffix, so m is
  3141406. Of these states, 520432 emit zero. They need 19 hidden bits
  when the current emitted byte is already given. This counts states
  with unequal remaining horizons and can exceed the fixed-width peak.
* Input-driven probabilistic predictor. The context is the preceding
  two raw bytes. Recursively pool or split low-bit suffixes to depth 16.
  Prices are in 1/1024 bit units with rounded empirical log loss, a
  one-bit node tag, nine-bit leaf support, eight-bit symbols and 32-bit
  reduced counts. Empty contexts use a zero-support uniform escape.
  The first two bytes are priced literally. This in-sample objective
  omits runtime and executable costs and is not an archive measurement.
  Equal normalized rows share an ID. Two histories have identical
  future forecasts iff their current row and all 256 successor rows
  agree, because two inputs erase history. witness returns a shortest
  distinguishing string or None. The quotient stores transitions by
  shared bank in predictor.json. All histories are reachable, all edges
  checked and the whole stream replayed. 981 leaves give 934 distinct
  rows but 990 states after accounting for future behavior. Minimality
  concerns this fitted predictor, not all possible predictors.

The shtuka entry point maps each of its six state representations to
the quotient for all 65536 decoded suffixes. This concerns the new
byte-history predictor only. Existing neural trace proofs and packaging
prices are unchanged.

## Proof boundary

Futures.lean gives residual equivalence and witnesses, exact pooling,
optimal tree choices given integer node prices, state capacity, the
two-byte quotient and generator separation and construction. State.lean
is assembled with the existing state model by state_search.source.
The suffix at offset 65536 must have appeared earlier in any stream
longer than 65536 emitted by a deterministic two-byte kernel. The
optimizer checks this condition before bounded window screening.
The generated Lean proof assumes that input observation. state.json
reports the resulting literal minimum in Stateful.Produces only.
Python and C++ supply measured observations, including suffix order,
hashes and costs. No minimum executable size for general x86 follows.
