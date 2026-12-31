# Five causal predictors in the Calgary x86-64 search

[Benchmark and scope](BENCHMARK.md) · [Lean models](Structures.lean) ·
[Measured grid](evidence/Portfolio.lean) · [Hankel assignments](evidence/Fit.lean)

This command extends the [arithmetic search](../stream/README.md) in
MinArc's heavyweight Calgary specialist. The command accepts the compact
572,716-byte checkpoint. Its SHA-256 is
`49099546e4b8726823aa870ccfc70dee9e80137f6bfd7e0c1ecf38c78a3d4a2f`.
It carries the same inner image as the previous 572,771-byte winner.
The [outer build](packing.py) reproduces the newer parameters and shorter
loader, then checks the complete binary and recovered inner image before
proposing any changes. The third wrapper rebuilds the newer 572,615-byte
checkpoint from these same inputs and checks its full SHA-256 digest.
The last two configurations use a pinned 572,220-byte checkpoint as the
source of an independently optimized line-break stream.
All controls belong to the solid stdout experiment.
The General and Slim codecs are unchanged.

## What the five switches do

Each switch has three settings. The [screen](screen.py) encodes and
independently decodes a 1,048,576-decision prefix with the control and
15 individual variations. The cheapest finished stream within each family
advances, breaking ties by the lower setting. The control is always retained.
The prefix participates in training and evaluation. No held-out result is
inferred from this experiment.

| Bit | Mechanism | State and operations in the reader |
|---:|---|---|
| 1 | Hankel predictive states | A 64-entry table maps a six-bit history to one of eight representative continuation distributions. The state and a second context index an adaptive weight row. |
| 2 | Low-rank error matrix | A score correction for context pair (i,j) is u[i] times (1 + v[j]). Both factors update from the forecast error and the old factors. |
| 4 | Sparse Walsh features | Parities of selected subsets of the last 12 bits and eight previous mistake flags address one learned bank in conjunction with another causal variable. |
| 8 | Adaptive tensor train | Three context axes select a two-component row, a two-by-two matrix and a two-component column. Their scalar contraction corrects the score. Both boundary vectors and the central core update after decoding. |
| 16 | Complex amplitude model | Two complex numbers 1 + i phase and r + i s combine constructively or destructively. Their squared magnitudes plus 1/4 reweight the two odds. Both learned components adapt with signed error. |

The [runtime fragments](models.h) and the [header generator](screen.py) are
shared between the native reader and trace runner. The rank and tensor
updates clip stored factors to the interval from −4 to 4. Rank and tensor
corrections act before the existing score clamp. The amplitude adjustment
acts after it. The phase is +1 or −1. Its signed update is an online rule,
with no assumption of maximum likelihood convergence. The model is a
two-outcome classical computation of relative amplitudes. It requires no
quantum hardware.

The [fitter](fit.cpp) builds the 64 by 8 block of six-bit histories followed
by three-bit continuations. Counts include the 1,048,568 overlapping
nine-bit windows of the prefix. Smooth each row with a unit count per
continuation and scale by 65,536, rounding down. Start at the most frequent
history and add the farthest remaining row from the current set of centers
until it has eight members. The closest center in squared Euclidean
distance gives the stored state. This is a finite quantization of predictive
states. Equal cluster labels need not imply identical infinite futures.

In the same pass, accumulate centered 15-bit prediction errors using
`65536*y − (2*p+1)` at the 20-bit joint history key. A full integer
Walsh-Hadamard transform scores 1,048,576 possible parities. Choose a
cross-axis peak in each of the degree bands 2–3, 4–6 and 7–12.
The host checks all three coefficients by direct character sums on the
control. The sparsity applies to the retained model. The fitting algorithm
performs the complete transform. It assumes no sublinear speedup.

## From forecasts to complete programs

The [host](bench.cpp) reads 18,022,496 records per full pass. It removes
the label before computing a probability. A second pass initializes a fresh
model and uses only bits read by the independent interval decoder for
updates. All decisions must match. The recorded side predictions are still
inputs to this check. Only the full executable runs the underlying teacher
and generates its own predictions.

The [reader projection search](outer.py) also applies Walsh selection to
the inner program and seismic headers. It scores two-byte history masks
by centered correlation energy with eight next-byte bits. The three
bands select 2–4, 5–7 and 8–12 bits, excluding encodings that collide with
the delimiter. A first round considers deleting or replacing each of the
32 masks. A second round tests combinations of up to three distinct improving
edits. An edit adds at most two bytes to the control's 100-byte mask table.
Limiting the total to 106 bytes keeps both loader immediates short.
Only the best three improving slots participate in the second round.
The best projection is applied to every inner model, even if it increases
the total price for some of them.

The [shared-history variant](route.py) reproduces the later 572,615-byte
checkpoint. At the seismic header boundary it preserves three local bytes
and reads five bytes from 25 positions back. The eight-byte load ends
before the current byte. The model carries counts and weights over the
boundary. The assembly shares one address calculation among the four
weight rows. This wrapper has 104 mask bytes, leaving space for just one
two-byte addition. Its second plan therefore uses the best single edit
from the same projection screen on the original wrapper.

The [line-break reader](lines.py) ports MinArc's separate line-break
experiment from the x86-64 stream search. The input checkpoint SHA-256
is `dd49b16b955e472518053e28d5cc49b832bb0b8bdf0645bb8392259dad81946b`.
In five wrapped text files, pending markers delimit words.
After main decoding, the decoder has the preceding column and the length
of the next word. A second pass replaces each marker with a space or LF
using a 5,242-byte range-coded stream. A boundary remains a boundary
whichever symbol was chosen. The control's inner image must compile to
the exact checkpoint hash before any result is admitted. For each subset,
the arithmetic reader is checked again with the first four bytes of this
shorter stream. These bytes can enter its final lookahead.

All 32 subsets use the original four wrappers and the two compact
shared-history wrappers with the shorter line-break stream. Slot 192
retains the unmodified 572,220-byte checkpoint with its original loader.
This gives 193 separately measured executable files.
The hot code contains its selected constants.
Every price is the length of the complete linked file. The header, loader,
mask delimiters, compressed code, fitted choices, stream terminations,
other payloads and padding all count. Build-only traces and analysis tables
are unnecessary at replay. Zero-initialized state is part of the runtime
memory requirement.

## Reproduce

Use Python 3.11 or newer, Lean 4.19.0 and a Linux x86-64 host with GNU
binutils, GCC/G++ and support for memfd_create, execveat and seccomp user
notifications. The recorded
measurements used Python 3.12.16, GCC 14.2.0 and GNU ld 2.44. Compiler
and linker changes can alter the program or invalidate the control.
Run only trusted inputs in an isolated environment.

From `research/shortest_x86`, check the evidence and proofs with no corpus,
checkpoint, network access or execution of historical code.

```sh
python3 -m unittest dequant.structures.test_structures
python3 frontier_cli.py structures --audit
```

A native build needs the standard 14 Calgary files, both pinned controls,
the private MinArc-Stream-Synthesis.zip reader checkpoint and the verified
`signals` and `levels` from the [arithmetic search](../stream/README.md).
That search documents the cold path to generate the cache from the earlier
control. The reader uses the same PAsQDa-derived local source as that
experiment. The historical credits and input restrictions apply here.
Run with a fresh output directory.

```sh
python3 frontier_cli.py structures CALGARY MinArc-Calgary-572716.run results \
    --cache CACHE --checkpoint MinArc-Stream-Synthesis.zip \
    --line-control MinArc-Calgary-572220.run --jobs 4
```

Add `--rebuild-only` with another fresh directory to reproduce just the
published winner. This checks the entire binary against the published
digest and skips the long standalone decode. The full run writes
`winner.run`, `summary.json`, the ledgers and the generated Lean witnesses.
The standalone program writes the concatenation in
[manifest order](../../../calgary.sha256). File names, directories,
timestamps and permissions are outside this benchmark.

Before selection, the [handoff check](handoff.py) runs each actual linked
wrapper in a temporary directory. The [Linux fixture](../../handoff.c)
stops it at the transition to the inner program and reads the pending
image from its file descriptor. This checks all inner images byte for
byte. The 192 newly linked wrappers also have a diagnostic loader check.
The winning file then
runs to completion in an independent process.

An optional extra check reproduces the winner and line-control output
using predictions regenerated from the pinned traces. It verifies the
decoded main decisions and file numbers during the complete output
pass. Run this against a full build directory. Its cost and results are
reported separately from the live standalone replay.

```sh
python3 -m dequant.structures.cached_check results CALGARY
```

## Formal and empirical boundaries

The [source](Structures.lean) proves nearest-center reuse and address
bounds, the rank-one minor and update identities, sign multiplication and
Walsh splitting, tensor regrouping and a finite-difference identity, complex
interference and positivity, arithmetic split agreement, deterministic
synchronization under equal observations, and a finite minimum theorem.
Algebraic identities use exact integers or numerators after clearing scales.
They do not prove floating-point equivalence.

Lean checks the concrete nearest-center assignments, projection screen
prices, coverage of all switch choices and complete-byte minimum. The
[checker](certificate.py) also binds the generated sources, hashes, choices
and native receipts. Measurement, model fitting, C++ execution, arithmetic
termination, the compiler and the operating system remain empirical.
No claim extends to discarded pilot settings, other outer masks, arbitrary
machine code or another corpus.
