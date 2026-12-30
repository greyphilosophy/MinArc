# Predictor-aware transformation discovery

Run from MinArc's root on Linux x86-64 using the [discovery prerequisites](README.md).
The CLI accepts a single stream or a directory containing the 14 manifest files.
Use a fresh output path and trusted images only.

```sh
lean -DwarningAsError=true research/discovery/Feedback.lean
python3 -m unittest research.discovery.test_feedback research.discovery.test_ops test_sfx.SFX.test_selection
OPENBLAS_NUM_THREADS=1 python3 minarc.py discover /path/to/calgary winner.run --feedback --jobs 3 > run.json
python3 research/discovery/audit_feedback.py run.json /path/to/calgary winner.run
```

## What the search measures

1. **Conditional cost.** Record OCM1's 16-bit-scale probability q immediately
   before each observed bit. Count both outcomes per q and report in-sample
   H(bit | q) times the number of decisions, in bytes. Separately accumulate
   the actual forecaster's ideal cost −log₂ P(observed bit). Neither estimate
   includes framing. The causal baseline for correction predicts whether
   the most probable bit was wrong, using bit position, predicted side and
   floor(log₂(max(1, min(q, 65536−q)))).
2. **Error annihilator.** Add the XOR of the previous error and the error eight
   decisions back. This vanishes on equal lagged outcomes. Code the current
   error under the selected bin. The decoder uses its own OCM1 prediction to
   recover the source bit before the ordinary mixer learns from it.
3. **Complement symmetry.** Pool predictions q and 65536−q after converting
   both to probabilities of error. Ties predict zero. Measure pooling alone
   and with the sparse features.
4. **Sparse synthesis.** Compare parity masks 3, 129, 257 and 65793 over the
   error shift register, whose low bit is newest. These are four specific
   two- and three-term operators. Mode 2 also tests 129 without pooling.
   Each candidate uses a separately compiled reader, so no mask table or
   selector stream is needed for these routes.
5. **Downstream impact.** Reuse discovery's 162-operator block search. Replay
   each distinct proposed byte stream through OCM1 and compare the common
   prefix, union bounding interval of changed blocks, and remaining suffix.
   Estimate acceptance by adding all ideal-cost changes and the actual
   non-payload delta. This full replay evaluates the estimate before final
   selection. It does not save search CPU. For all models the final decision
   uses actual verified executable length, including arithmetic termination.

For error probability p, running expected count E and observed count O
(in units of 1/65536), the estimate is floor(p(2²⁰+O)/(2²⁰+E)) clipped
to [max(1, floor(p/2)), min(65535, 2p+1)]. Update after coding. Halve
all three counters at 4096 visits. Encoder and decoder share feedback.h.
The 512 zero-initialized bins and history use 6,152 bytes of static state
before alignment. Trace files use 32 bytes per input byte per distinct
stream on the encoder. Calgary needs 301,595,712 trace bytes for three
streams. Allow additional scratch and RAM per worker, especially near
the 64 MiB input limit. The decoder needs none of those traces.

## Verification boundary

Feedback.lean proves the invariance of conditional histogram cost under
outcome swaps for an integer log table, complement symmetry away from ties,
causal reconstruction for an arbitrary common state update, the error
annihilator and sparse support bounds, probability and counter bounds,
signed cost accounting and a minimum for the ten supplied size triples.
This does not verify floating-point logarithms, C++ compilation, native
arithmetic coding or exhaustiveness outside that menu. Unit tests compare
337,365 coded decisions against a Python reference, including aging and
boundary probabilities. Each complete ELF must reproduce the input.

## Full Calgary

All 3,141,622 bytes matched for each candidate. This is a development
corpus. The OCM1 control and both byte transforms reproduced their previous
ELF hashes. The winner prints the solid stream to stdout, with no external
model or decoder. No filename table is carried. Adding the separate MFD1
metadata would cost 143 bytes before any directory-creation code.

| Route | Payload | Plan | Reader | ELF | Δ bytes | Code CPU s | Build CPU s | Extract CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| identity | 654257 | 0 | 2372 | 656629 | +0 | 0.555 | 0.223 | 35.904 |
| conditional | 653479 | 0 | 2805 | 656284 | -345 | 0.790 | 0.386 | 34.209 |
| annihilator | 653292 | 0 | 2861 | 656153 | -476 | 0.794 | 0.276 | 25.733 |
| symmetry | 653769 | 0 | 2794 | 656563 | -66 | 1.010 | 0.296 | 25.531 |
| parity-3 | 653543 | 0 | 2851 | 656394 | -235 | 1.202 | 0.576 | 25.495 |
| parity-129 | 653556 | 0 | 2852 | 656408 | -221 | 0.702 | 0.287 | 23.362 |
| parity-257 | 653598 | 0 | 2852 | 656450 | -179 | 0.741 | 0.365 | 27.305 |
| parity-65793 | 653678 | 0 | 2860 | 656538 | -91 | 0.745 | 0.279 | 26.641 |
| byte-annihilator | 656478 | 576 | 2592 | 659646 | +3017 | 0.758 | 0.242 | 23.825 |
| byte-symmetry | 658691 | 576 | 2592 | 661859 | +5230 | 0.821 | 0.402 | 25.232 |

The empirical conditional entropy was 653,361.15 bytes. OCM1 ideal cost
was 654,252.48 bytes. The winning payload can beat the first estimate
because it conditions on additional history and position. The reader column
includes ELF headers, code, constants, alignment and embedded lengths.
The payload includes finalization, guard and padding. Compared with the
previously documented compact OCSW image (632,336), the winning OCM1
variant remains 23,817 bytes larger.

The proposals touch blocks inside geo. Across [1507328,1589248) the
second-difference plan added 2,156.17 ideal bytes and lag-four XOR added
4,275.30. On the untouched suffix they added 64.29 and 158.35 respectively.
The prefix had zero change. Adding 796 overhead bytes predicts losses of
3,016.46 and 5,229.64 versus actual losses of 3,017 and 5,230. Most of
the penalty arose inside the changed region.

### Resource ledger

One run, three workers, shared Intel Xeon Platinum 8573C, GCC 14.2,
GNU ld 2.44, NumPy 2.3.5. CLI totals from shell time were 378.592 user
plus 12.544 system = 391.136 CPU seconds and 166.663 wall seconds.
Inside run(), 390.724 CPU seconds included setup and compilation 3.533,
proposal discovery 1.470, trace generation 75.786 (21.577 shared by the
first eight rows, 27.349 and 26.859 for the last two), histogram 0.199,
arithmetic coding 8.120, reader builds 3.331, candidate extraction 273.238,
winner replay, file checks and publication 24.469, and other orchestration
0.580. Figures rounded separately. The largest worker-reported child
high-water mark was 242,176 KiB, not the combined resident set. Treat the
individual CPU times as observations on a shared host, without a speedup
claim. The final Lean check took 3.183 CPU seconds, regression tests 2.537
and a separate small CLI run 9.144, outside the benchmark.
An independent manifest and ledger audit with empty-environment extraction
of the saved winner passed in 25.082 additional CPU seconds.
