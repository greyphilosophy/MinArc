# Full-price predictor and executable search

The experiment starts with ordinary source bytes. No champion archive, historical
decoder, corpus dictionary or probability trace is needed by the new readers.

## What changed

1. A native fit now emits OCRA and OCPD alongside the old alternatives. Hard
   support is checked against the input before emission. A static rule can
   suppress an arithmetic decision, but the adaptive state still observes its
   bit. The freestanding decoders store at most 256 leaves for a 16 KiB region.
2. Four tagged lexical and failure-history specialists keep their state across
   interval restarts. A residual mixer learns from errors on its own output.
   This adapts the persistent prediction experiment within a single member.
   There is no cross-member MGP1 compatibility or new enwik9 result.
3. A second stage uses eight byte suffixes (1, 2, 3, 4, 6, 9, 16 and 32),
   a unanimity feature and weights keyed by partial byte and previous high bit.
   It specializes the context experiment for the compact switch reader.
4. A third stage adds sparse and spatial probes and averages two normalized
   five-input calibrations inspired by the historical adapters. These use
   the relative weights of the two text formulas on new causal features.
   The adapted probabilities differ from the historical streams.
5. MAB1 reduces two lag-108 XORs to a single lag-216 residual probe.
   The encoder and executable use the same specialized lag. The search
   prices identity and optional record preprocessing, emitted arithmetic
   streams and three GCC layouts including link-time optimization. This
   compiles one bounded MAB1 program into a feature. It does not search every
   possible MAB1 program or x86 instruction sequence.

The combined predictor accumulates stages 2 through 4. Alphabet restrictions
are competing readers, not extra flags in the combined predictor. Readers
inherit the switch schedule fitted by OCSW. Each interval restarts the range
coder but preserves predictor state. Earlier candidates remain available.
The two base controls are OCSW and dual failure history.

## Evidence and limits

[The Lean file](Portfolio.lean) proves compatibility of hard restrictions
under agreement, state carry across splits, isolation of table groups,
prefix address bounds, bounded calibration, XOR cancellation and the
finite price rule. The existing [alphabet](Alphabet.lean) and
[history](Derived.lean) proofs cover parsing and support. The generated
certificate checks all layout prices. Actual machine behavior and hashes
are tested empirically. The certificate does not prove the compiler,
full decoder equivalence, or a global compression minimum.

The [receipt](../evidence/portfolio.json) gives the exact inputs, build
flags, hashes, costs and timing scope. To check the prices independently
on Lean 4.19, run from the repository root.

```sh
python3 -c 'import json; from optimization.portfolio import check_lean; check_lean(json.load(open("evidence/portfolio.json"))["rows"])'
```

Use a new empty output path for the benchmark. It rebuilds the native fit,
checks all 14 canonical lowercase files, fits the record transform again,
replays the least expensive build per reader and compares every byte.
Research outputs are temporary and carry no deployment cost. The decoder
requires the Linux x86-64 syscall ABI and enough RAM for its model tables.
