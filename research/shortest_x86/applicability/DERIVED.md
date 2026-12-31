# Predicting a complete executable's price before encoding

Run from the repository root on Linux x86-64 with GCC, binutils, Python
3.12 and NumPy. Use a new output directory.

```sh
python3 -m optimization.x86 derived INPUT OUT
python3 -m optimization.x86 derived INPUT CHECK --validate
python3 -m unittest research.shortest_x86.applicability.test_derived
lean -DwarningAsError=true research/shortest_x86/applicability/Derived.lean
```

The baseline is the existing literal, periodic and raw DEFLATE selector.
The alternative has 66 lag compositions and nine bit widths per 32 KiB
block. Zigzag-map each signed byte residual. For k below 8, one flag
introduces either a k-bit number or an eight-bit exception. The exact
block price for n bytes and e exceptions is

    3 + ceil((n*(1+k) + e*(8-k))/8)

Width 8 costs n+3. The three bytes store both lags and the width.
The reader, ELF and length fields add 668 bytes once on this build.
There is no external model. A strict block budget C requires at most
floor((8*(C-4)-n*(1+k))/(8-k)) exceptions for k below 8.

Count exceptions in the first 16 KiB of each block. Causality fixes
these residuals. Every unseen byte can add zero or one exception.
Take minima separately over the lower and upper costs, then sum
independent block bounds. The baseline sees all input. Only the alternative
is partially scanned. An upper price below the incumbent guarantees
a win and a lower price at least as high excludes a strict win. An
overlap needs more work. Exact search also skips lag pairs whose
8 KiB prefix rules out improvement. Validation forces both builds.

| Input | Lower | Upper | Actual | Baseline |
|---|---:|---:|---:|---:|
| Full Calgary | 1607644 | 2967068 | 2506158 | 1022532 |
| Short walk | 8991 | 9151 | 8991 | 12323 |
| Long walk | 46643 | 80551 | 49831 | 53946 |
| Noise | 21063 | 33439 | 33439 | 33009 |

Walks use cumulative sums modulo 256 of random.Random(39).randbytes(n)
reduced modulo four for n of 16640 and 98304. Noise is seed 5 with
32768 bytes. The Calgary check uses the canonical 14-file concatenation.
Both alternatives replayed exactly for all four cases. A separate
normal Calgary run returned the incumbent without encoding the new
candidate. Full histogram enumeration independently checked every
selected block price against all 594 choices.

The recorded trials and cross-check consumed 6.124 CPU seconds including
the extra early-return run. Decision timing includes screening. The
unpruned histogram check alone cost 0.701 CPU seconds, so there is no
demonstrated speed advantage over direct counting. This prototype
establishes price bounds for this grammar only. The Lean lemmas cover
price algebra, exception intervals, aggregation and a block switching
bound conditional on pointwise comparison. They do not verify the
C reader, the Python implementation or a general online regret theorem.
