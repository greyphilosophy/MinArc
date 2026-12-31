# Recursive predictor synthesis on full Calgary

The selected **572,801-byte** program saved 63 bytes over this branch’s control. It passed an independent [standalone replay](evidence/REPORT.md) after the original timeout. The [receipt](evidence/receipt.json) covers all 3,141,622 bytes of 14 files. This result is historical and does not supersede smaller programs on other branches. Calgary was used for tuning.

This is a MinArc research extension for the Calgary self-extractor. The benchmark uses the 14 original files in calgary.sha256 order, without archive directory metadata. The objective is the complete stored Linux x86-64 ELF. Runtime is measured separately. No caches, external dictionaries or proof files are inputs to the standalone executable.

## Bounded search

Starting from the 572,864-byte winner, the generator holds the other 15 residual contexts fixed and emits the remaining context and the update law. A policy (distance d, low width b, rate rule r) selects the latest b bits and 9−b bits from d positions back. The row is 15872 + (((history >> d) & ((1 << (9-b))-1)) << b) + (history & ((1 << b)-1)). The latest bit is bit zero. The decoder synthesizes adaptive weights from zero as decisions become available.

Each recursive step chooses the smallest complete linked program seen to date, including its packed reader. The parent is retained and previously priced programs are reused. Ties use lexicographic policy order. The next step can return to an earlier distance choice. The four levels were:

1. Try distances 6, 8, 12, 16 and 24 with five recent bits.
2. At distance 16, try two through six recent bits.
3. At split four, test rate multipliers 1, 0.75, 0.875, 1.125 and 1.25, plus two rules discounting either correct or incorrect predictions by 25%. Updates use the observed bit only after forecasting.
4. With the best split and rate, revisit distances 4, 7, 9, 10, 14 and 20.

The four levels reached 21 distinct predictor programs. The search has a depth guard and a clock guard. This is an adaptive search. It does not exhaust the Cartesian product of all distances, splits, rates or arbitrary predictors. The budget refers to elapsed time. Timings in CPU seconds add across cores.

## Full executable pricing

| Stage | Main stream | Packed prefix | Loader | Other streams | Total |
|---|---:|---:|---:|---:|---:|
| Prior control | 497061 | 12951 | 1094 | 61758 | 572864 |
| Distance 16 | 497056 | 12933 | 1094 | 61758 | 572841 |
| Four recent bits | 497051 | 12934 | 1094 | 61758 | 572837 |
| 1.125 × learning rate | 497040 | 12930 | 1094 | 61758 | 572822 |
| Compact instructions | 497040 | 12930 | 1091 | 61758 | 572819 |
| Compact instructions and second mask set | 497040 | 12917 | 1086 | 61758 | 572801 |

All 21 are crossed with three loader configurations. The previous 572,820-byte experiment (the second mask sequence is embedded in outer.py) provided two instruction substitutions and a second 100-byte mask sequence. Its main stream is not used. Substituting a byte move and a string store saves three instruction bytes. The remaining gain depends on actually recompressing the prefix with the new masks. For the winner the 1,086 bytes include 232 ELF and segment headers, 704 instruction bytes, 50 bytes of constants and name, and 100 mask bytes. The packed prefix covers a 24,712-byte inner reader and 4,800 seismic header bytes. Other streams are 37,781 seismic, 5,702 side and 18,275 picture bytes. Arithmetic termination and padding are counted. The decoder lookahead uses the start of the side stream.

## Verification and scope

Each encoder processes all 18,022,496 decisions from the pinned traces and clears the outcome bit before forecasting. An independent arithmetic reader checks every label against the emitted stream. Every loader has a diagnostic build that emits its inner ELF for byte comparison. The control must match its prior executable byte for byte. certificate.py replays each edit, rolls back, checks the restored source and validates the measured prices and executable hashes. joint.py verifies all three emitted files per policy and generates Joint.lean. The joint proof checks the minimum over those 63 measured prices. Lean also checks depth, reversal, row bounds, update scales and interval splitting. The C++ compiler, x86 execution and measured price ledger are outside Lean's formal semantics.

fast.py builds a separate diagnostic decoder from the same inner packet and selected source. It reads the cached PPM and teacher features with all label bits cleared, rejects any embedded label bit, retrains the residual mixer, decodes the actual arithmetic and side streams and runs the seismic, picture and text reconstruction. It compares the entire output with the original files. This check depends on the supplied forecasts. standalone.py instead runs a copy of the selected ELF in an empty temporary directory with an empty environment and closed input. Only a passing standalone receipt establishes unaided native replay. See [the successful standalone report](evidence/REPORT.md) for which checks completed.

## Check the evidence

Run from this directory. The first three checks do not run a decoder or require a corpus.

    python3 test_evidence.py
    python3 audit.py
    lean Joint.lean
    python3 audit.py /path/to/MinArc-Calgary-572801.run

For a new standalone replay, use a fresh output directory and the trusted executable. The harness checks the pinned program hash before launch and requires the repository manifest. Only the recursive search has a time budget. The replay samples CPU usage every five minutes until exit.

    tools=$PWD
    mkdir /tmp/minarc-replay
    cd /tmp/minarc-replay
    python3 "$tools/meter.py" /path/to/MinArc-Calgary-572801.run /path/to/calgary

## Rebuild from the external checkpoint

Use Linux x86-64 with POPCNT, memfd_create and execveat, Python 3.12, GCC/G++ 14.2, binutils 2.44 and Lean 4.19.0. As with the [related stream experiment](../dequant/stream/README.md), supply the original MinArc-Stream-Synthesis.zip. The archive contains corpus-derived streams. prepare.py checks its SHA-256 and only stages the required inputs and sources in a fresh directory. The compiler and native binaries run locally. Use trusted inputs and several GiB of temporary space.

    python3 prepare.py /path/to/MinArc-Stream-Synthesis.zip /tmp/ctx801
    cd /tmp/ctx801
    python3 recapture.py cache /path/to/calgary
    python3 check.py /path/to/calgary

Skip recapture.py when reusing the original signals and levels files under cache/. The recorded run used these cached inputs with five workers for predictor trials and three for loader variants. To rebuild just the winner with the validated cache, run:

    python3 -c 'import tree,outer; outer.both(tree.trial((16,4,3)))'
    sha256sum runs/d16b4r3/outer100.run

Expected SHA-256 is `68fcdbfbb2383e93c0b53037543c5cc92a288c0df163b0606d5a2ec036da6244`.

For the full search and certificate, run the following in the staged directory. The outer timeout applies to tree.py only. If the deadline interrupts a level, retain search.json as a partial result. The joint audit requires all four levels and 21 policies.

    BUDGET=2360 timeout -k 3s 2390s python3 tree.py &&
      python3 certificate.py &&
      python3 outer.py &&
      python3 joint.py

The optional diagnostic runs with `python3 fast.py clean` followed by `python3 fast.py d16b4r3 /path/to/calgary`. The older time-limited receipt is under evidence/history. The successful unaided run is under evidence directly.
