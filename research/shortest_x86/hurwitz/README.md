# Finite Hurwitz reader experiment

Run `python3 research/shortest_x86/frontier_cli.py hurwitz` to audit
the published prices. Append the pinned 3,141,622-byte Calgary concatenation
and optionally `--output new.run` to rebuild all 16 Linux x86-64 ELFs
(GCC 14.2.0 here). Redirect stdout for JSON. Each stripped file runs alone
in a fresh directory and stdout must equal the entire input.

This is the binary SFX context tree with mask 65535 and no delta.
It is independent of the much smaller recurrent Calgary reader.
For ranks 0 through 7 use floor(4096/(rank+q)^s), normalized by the
eight-term sum, with s in {1,2}, q in {1,4}. These finite sums approximate
differences of Hurwitz zeta values for s=2 and harmonic sums for s=1.
Each feature selects the lowest accumulated rounded negative log probability
in 1/256 bits by previous byte high nibble (weight index nibble for weights).
Discount scores every 256 events. Tables are compiled into the reader.
No infinite series, float math or adaptive parameters are sent separately.

* Bit 0 votes for recent next bytes under a hashed word prefix. The list
  starts at zero, so repeated zero slots initially bias the vote. Misses
  share rank 7. This is a vocabulary proxy, not a whole-word dictionary.
* Bit 1 votes for the previous continuation of a two-byte history, fitting
  capped log2 distances on hits.
* Bit 2 votes to repeat the last byte using conditional survival past
  its current log2 run bucket. Only completed runs train the model.
* Bit 3 trains a one-hot high-bit neuron. All 256 zigzag coefficients
  precede the data within the same arithmetic stream.
* The optimizer learns Hamming distances of strict improvements and prices
  each remaining program by shell mass divided by shell cardinality.
  This changes order only. It never excludes a candidate.

The measured minimum is mask 3 at 1,112,982 stream + 1,536 other ELF
bytes. Mask 11 saves 277 stream bytes but adds 288 reader bytes.
The control is 1,166,138 bytes. There is no external selector, library,
model, cache or dictionary charge. Training is included in encoding.
JSON records build, encoding, and verification CPU seconds, whole sweep CPU
and wall seconds, and peak single child RSS in KiB. Verification includes
process launch and byte comparison. Timings vary with machine load.

Lean checks finite model properties, schedule coverage given sorted IDs,
and a minimum over the measured reader/payload pairs. Python checks the
schedule, coverage, price arithmetic and agreement with the Lean literal.
Measurements and compiler correctness are empirical assumptions. The result
does not certify a minimum over other models, toolchains or x86 programs.

## Proof scope and replay checks

Run `bash research/shortest_x86/hurwitz/check.sh` from the repository
with the pinned Lean toolchain, GCC and Python 3. The script uses temporary
module files. The Python regression tests also bind the loss table and
order to the published search.

* Guarantees.lean proves that the strict four-way comparison minimizes
  accumulated integer loss, including after discounting. The score bound
  is inductive from zero. This is retrospective optimality on the four
  profiles, with no prediction guarantee on the next symbol.
* For all 32 masses the nearest log cost is checked by powering positive
  integers. The inequalities are equivalent to an error below 1/512 bit.
  The five uniform shell charges have the same bound. These prices measure
  rank events. Votes mixed with binary counts have different probabilities.
* The schedule proof replays every strict improvement and every next-mask
  decision for the published Calgary prices. The break-even theorem uses
  signed differences for payload and all other ELF bytes. CPU remains
  a separate measurement.
* Replay.lean specifies the move-to-front, distance, run and fit updates.
  It proves properties of each, including the positive position invariant
  and exact recovery of each one-step trained coefficient. On valid
  arithmetic frames the decoder recovers every bit and reaches the same
  state. The interface assumes that the code point lies in the selected
  child at each step. It does not verify byte renormalization, termination,
  native overflow in general, or the compiler.
* The composition theorem applies to a deterministic neural update driven
  by decoded bytes. The mixer may use both states. Reusing a cached neural
  trajectory requires that the update be independent of the added votes.
  This is a contract for a future neural port, not a benchmark of that port.

Trace.lean and trace.c compare 290 successive observations, including the
256-event discount, all 28 profile/node weight splits and 16 training
transitions. These are executable conformance checks, not a universal
refinement proof of the C source.
