# Refit the Calgary mixer at the transferred matrix

The 571,670-byte x86-64 program is the control for this experiment. The
two shortest builds tie at **571,520 bytes**. Selection keeps the earlier
joint two-rate solution. It updates the same 213 slow and 59 fast cells
as the transferred model, at 19/32 and 78/32 of the original learning
rate. No floating-point derivative code ships in the executable.

| Candidate | Rates in 32nds after hit / miss | Main | Packed reader | Whole ELF |
|---|---|---:|---:|---:|
| Original | 32,32 / 32,32 | 496,757 | 13,127 | 571,670 |
| Transfer from #65 | 24,64 / 24,64 | 496,566 | 13,197 | 571,549 |
| Diagonal | 20,75 / 20,75 | 496,537 | 13,202 | 571,525 |
| Joint | 19,78 / 19,78 | 496,533 | 13,201 | 571,520 |
| Independent miss rates | 19,76 / 21,94 | 496,527 | 13,223 | 571,536 |
| Shared miss increment | 18,78 / 23,83 | 496,528 | 13,206 | 571,520 |
| Fast group miss increment | 19,75 / 19,95 | 496,527 | 13,220 | 571,533 |

Each total also includes 998 bytes of loader, 104 bytes of mask digits,
37,781 bytes of seismic data, 4,628 bytes of side data and 18,275 bytes
of raster data. The packed reader includes 4,800 bytes of seismic header
before compression and the complete compiled model including rate table,
constants and alignment. Charging the 34-byte rate mask again would double
count it. The existing executable is always eligible at its original price.
No external weights, flags, cache, model selection tags or other files
are read by the final decoder. Only the main mixer was refit. Side and
raster payloads are unchanged, as are the obj2 inference rules.

## Method

1. Take the accepted 16 by 17 grouping from rate_synthesis. At its new
   trajectory, propagate four forward sensitivities through all 18,022,496
   updates. For a directional logit derivative z, accumulate the Bernoulli
   Gauss–Newton term p(1-p) z zᵀ / ln(2). This approximates loss curvature.
   It omits second derivatives of the logit and discontinuities from rounding.
2. Keep the off-diagonal entries to jointly solve the normal equations.
   The two fixed directions change one group each. The other two directions
   apply a common change or an opposite change after a teacher mistake.
   Solve each specified subspace and round steps to 1/32.
3. Independently propagate adjoints backward to recover all 272 gradients
   and their 272 miss-conditioned terms. Projection agrees with the four
   forward derivatives to within 4e-10. The 8,064 implied obj2 bits have
   zero direct coding loss and still update the state. The encoder checks
   each implied decision against the source.
4. The conditional programs derive the rate change from the previous
   teacher error already in the decoder. The mask stays stored. The
   shared increment buys five stream bytes at exactly five reader bytes
   compared with the fixed joint rates.
5. Rebuild the full ELF for every proposal, including the unchanged control.
   Reprice the main stream with integer interval arithmetic, check its
   independent readback, inspect the inner ELF after exec and reconstruct
   all 14 files with the instrumented reader. Select by actual bytes with
   stable ties. Verify the selected executable without instrumentation.

## What is certified

Curvature.lean proves nonnegative projected curvature, the interaction
identity, an update identity when changing rates, causal selection,
retention of the old option, and optimality of (-5,14) over **all integer
pairs** for the two-rate quadratic with measured coefficients rounded to
millibits. Its objective is scaled by 2 × 32². Ledger.lean checks the
minimum total across the seven measured builds. The causal variants use
rounded proposals without a claim of integer optimality. Lean receives
measurements as data. The floating-point traces, compilation, and exact
recovery are checked empirically. Calgary was used for both fitting and
evaluation. No claim concerns held-out corpora or arbitrary programs.

## Reproduce

Run from this directory on Linux x86-64 with Python 3.12, NumPy, GCC 14.2,
binutils 2.44 and Lean 4.19.0. Use only a trusted pinned executable.
The seed/ directory snapshots the MinArc obj2 reader and interval tools
with their prefix and raster dependencies. The repository omits corpus
data and executables. Provide the control ELF, 14 files listed in
../rate_synthesis/calgary.sha256 and the matching signals and levels from
the #65 trace cache. The original MinArc-Rate-Synthesis.zip can regenerate
that cache with recapture.py. The builder checks the input hashes and
regenerates the inner checkpoint from the control.

```sh
export LEAN_PATH="$PWD"
lean -j1 -DwarningAsError=true -o Curvature.olean Curvature.lean
lean -j1 -DwarningAsError=true Ledger.lean
OPENBLAS_NUM_THREADS=1 python3 meter.py /new/workdir /path/to/control /path/to/calgary /path/to/cache --native
```

Without the final flag the screen stops after the cached checks and proofs.
The instrumented decoder reads the forecast trace to accelerate validation.
Native replay runs with empty environment, closed input and an otherwise
empty temporary directory. The target is the concatenation of file contents
in manifest order, with no directory or metadata.
