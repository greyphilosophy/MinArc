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

## Calgary results

All 12 selected executables reproduced the complete 3,141,622-byte
concatenation. Three builds per reader yielded 36 prices and 24 distinct
image hashes. The 627,608-byte winner uses the existing dual failure-history
model, the level-three record transform and GCC 14.2 link-time optimization.
The same model previously occupied 627,640 bytes. The 32-byte saving is
entirely in the reader. The runner also reproduced the previous image hash.

| Reader | Payload | Everything else | ELF bytes | Decode CPU seconds |
|---|---:|---:|---:|---:|
| Switch | 623,068 | 9,268 | 632,336 | 130.31 |
| Failure history | 622,627 | 9,620 | 632,247 | 158.56 |
| Persistent | 622,017 | 10,436 | 632,453 | 146.30 |
| Suffix | 621,943 | 10,564 | 632,507 | 161.86 |
| Champion-inspired | 621,606 | 10,852 | 632,458 | 186.27 |
| Recursive | 623,031 | 10,260 | 633,291 | 164.47 |
| Derived | 622,971 | 11,524 | 634,495 | 143.48 |
| Records + switch | 616,519 | 11,220 | 627,739 | 132.87 |
| Records + failure history | 616,052 | 11,556 | **627,608** | 135.78 |
| Records + persistent | 615,402 | 12,372 | 627,774 | 169.29 |
| Records + suffix | 615,325 | 12,500 | 627,825 | 163.04 |
| Records + champion-inspired | **615,061** | 12,788 | 627,849 | 170.85 |

Payload includes 107 guidance bytes and the terminated stream. The second
cost column includes ELF metadata, code, constants, padding and the 332-byte
inverse program where applicable. The champion-inspired stream saves 991
bytes over the winner, but the other costs rise by 1,232 bytes.

The installed-reader archive comparison includes 143 directory bytes,
48 header bytes, 40 frame bytes and the complete native packet. Switch,
recursive and derived archives cost 623,315, 623,278 and 623,218 bytes.
Both new archives passed named extraction with direct comparison of all
14 files, taking 123.26 and 107.91 CPU seconds respectively. The reader
and Python runtime are installed separately. The native helper used here
was 142,136 bytes. Neither archive is a self-extracting score.

The successful staged benchmark charges 2,823.65 CPU seconds, including
166.16 for a reused records fit from the structured study. We regenerated
the record ordering, compared its bytes and inverse plan, reused the
matching switch fit and regenerated the four correction streams. The flat
fit was fresh and matched the packet used for concurrent recoding. Linking
cost 32.39 CPU seconds, executable replay 1,863.08, native packet and
directory verification 342.34, and price certification 2.42. Single runs
under different loads do not establish relative speed. The receipt totals
successful benchmark phases once. Retries after memory exhaustion, exploratory
builds, repeated tests, CI and orchestration outside those phases were not
metered as part of that total.
