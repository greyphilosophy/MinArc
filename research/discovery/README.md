# Reversible operator discovery

Opt-in experiment in MinArc General. Run from the repository root with
Python 3.12, NumPy (tested on 2.3.5), GCC and G++ with zlib development
headers on Linux x86-64. Use Lean 4.19.0 for the proofs.

```sh
lean -DwarningAsError=true research/discovery/Operators.lean
python3 -m unittest research.discovery.test_ops
python3 minarc.py discover /path/to/calgary new.run --jobs 2 > run.json
./new.run > recovered.bin
```

A directory means the 14 Calgary files in research/calgary.sha256 order.
A regular input file can contain any 1 to 67,108,864 bytes. The output must
be a new path. Only execute trusted images. The winner prints the input
stream to stdout. No external decoder, plan, checksum or filenames are used.
Use one worker on memory-constrained hosts. Existing sfx defaults are intact.

## Discovery

Split at 16 KiB, zero lag history at every boundary and leave OCM1 history
continuous. For x at index i write u=x[i-a], v=x[i-b], with missing samples
zero. Arithmetic wraps modulo 256. The block tag and two lag bytes encode:

* 0 keeps the block unchanged.
* 1 emits x−2u+v with b=2a. Nine second differences detect progressions.
* 2 pairs positions at each of eight power-of-two strides a. Emit x XOR u
  where bit a of i is set (i AND a is nonzero), otherwise x. This is a
  simultaneous change of basis for the common and contrast projections
  (s,t) ↦ (s,s) and (s,t) ↦ (0,s XOR t) over binary vectors.
* 3 emits x XOR u for ten possible translations. Exact matches become zero.
* 4 and 5 synthesize x−u−v and x−u+v over distinct lags. There are 45 sums
  and 90 ordered differences. This is a bounded sparse search.

The fifth mechanism ranks operators by empirical zero-order bit cost on
up to 4096 leading bytes (fixed terms removed), then evaluates the top two
per family and identity by zlib level 1 on the whole block. Identity wins
ties. The joint route uses the cheapest of the four family choices per
block. All planned routes have the same selector length. Actual OCM1
images compete by complete file length after byte comparison. The proxy
has no assumed accuracy guarantee. It cannot safely exclude alternatives
from a proof of global optimality.

## Proof boundary

Operators.lean proves causal inversion by induction for arbitrary byte
lists, the operator identities, the bounded menu count, a two-stage
fallback property, finite price selection and conditional proxy regret.
Screen and price functions are parameters. Floating-point scoring, zlib,
the C++ implementation, plan serialization, compiler and timings remain
outside the Lean model. The compiled inverse is exercised against every
operator on 1, 127, 257 and 16384 bytes, separately from full-image tests.
The experiment borrows the idea of shared invariants. It uses no GLN
dependency or unverified number-theory result.

## Calgary measurements

Two workers, one trial on a shared Intel Xeon Platinum 8573C, GCC 14.2,
GNU ld 2.44. All 3,141,622 bytes matched for each image. The input was used
for development. Each row includes reader code, constants, alignment and
ELF headers. The 12-byte intermediate OCM1 header is removed before linking.
The fixed length and plan offset are compiled in. Filesystem allocation,
benchmark logs and proofs are outside the decoder. The stream omits file
names and boundaries. The separate MFD1 directory table described in
[the compact reader notes](../../proofs/COMPACT_SWITCH.md) would add 143
bytes to the package, without providing directory extraction code.

| Plan | Changed / 192 | Payload | Plan B | Reader B | ELF B | Encode CPU s | Link CPU s | Decode CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Identity | 0 | 654257 | 0 | 2372 | 656629 | 22.792 | 0.343 | 37.629 |
| Annihilator | 2 | 656478 | 576 | 2592 | 659646 | 18.565 | 0.232 | 21.866 |
| Diagonal | 0 | 654257 | 576 | 2592 | 657425 | 19.556 | 0.427 | 26.574 |
| Symmetry | 5 | 658691 | 576 | 2592 | 661859 | 18.305 | 0.262 | 26.545 |
| Sparse | 0 | 654257 | 576 | 2592 | 657425 | 23.604 | 0.362 | 24.290 |
| Joint | 5 | 658691 | 576 | 2592 | 661859 | 21.456 | 0.324 | 25.124 |

The proxy favored lag-four XOR on zero-based blocks 92–96 inside geo.
It predicted 1,071 bytes of savings. The continuous OCM1 stream instead
grew 4,434 bytes. Selectors and decoder added 796 more. Second differences
on blocks 92 and 94 were estimated to save 122 bytes but cost 2,221 extra
payload bytes. The two abstaining routes retain the plan as controls.
A production encoder could skip identical plans. The winner remains
23,293 bytes larger than the previously reported 632,336-byte compact
switching reader. This comparison isolates the OCM1 transform layer.

Full run 320.994 CPU seconds and 185.603 wall seconds. CPU includes setup
and encoder compilation 2.768, discovery 1.293, encoding 124.279, builds
1.951, candidate extraction 162.028, final replay and manifest verification
28.260, and remaining orchestration 0.415. Values include user and system
time for the driver and children from entry to run() through verification.
Interpreter startup and JSON printing are excluded. Largest reported
child high-water mark 145,216 KiB, not aggregate memory. Timing varies
even for identical images. The independent ledger and empty-environment
replay below took another 26.058 CPU seconds. Lean checking and unit tests
are development costs, outside the compression and extraction timings.

```sh
python3 research/discovery/check.py research/discovery/results.json /path/to/calgary new.run
python3 research/discovery/probe.py /path/to/calgary
```

The first command expects the published toolchain and winning binary hash.
The second is a separate diagnostic for families that selected no blocks.
It forces each one's cheapest shortlisted nonidentity change relative to
the block baseline, then rebuilds and verifies the complete file.

The first diagnostic selected byte-identical blocks and took 96.890 CPU s
(52.896 wall). The final probe excludes byte-identical changes. Diagonal
on block 146 cost 657,426 bytes, sparse on block 145 cost 657,428. Both
fully recovered Calgary. The final probe took 113.794 CPU s (64.625 wall),
including 4.434 setup/search. See probe.json for encode/build/decode splits.
A second independent ledger and replay check took 32.446 CPU s.
The final Lean run took 3.234 CPU s. The operator and selection unit tests
took 1.444 CPU s. A separate small CLI smoke test took 10.603 CPU s.

## OCM1 feedback

Use [the feedback experiment](FEEDBACK.md) to rank models against OCM1's own
probabilities and compare the downstream cost of the byte proposals.

## Compact switching reader

[OCSW error discovery](SWITCH.md) tests higher-order, joint and recursive
corrections with sampled downstream cost measurement and complete ELF pricing.

## Compact decoder optimization

[Joint schedule and reader search](COMPACT.md) compares 211 builds,
including shared statistics, reused error history and x86-64 parity kernels.
