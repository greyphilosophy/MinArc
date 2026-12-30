# Smaller arithmetic stream for the full Calgary self-extractor

The minimum is **572,771 bytes** across 140 distinct Linux x86-64 executables.
The [benchmark](BENCHMARK.md) gives the byte ledger, replay evidence and CPU
measurements. This experiment starts from the 572,849-byte output of the
[previous prefix search](../README.md). It changes the arithmetic predictor,
probability representation and reader in the Calgary research specialist.
The general archive format and the default general-purpose codec are unchanged.

## Why the winning program is smaller

The arithmetic stream and the packed reader interact. A different stream length
changes constants in the reader, which can change its price even for equally
long instruction sequences. For this reason the search charges every executable
after compilation, linking and packing.

| Change applied cumulatively | Main | Packed reader and seismic headers | Entire file | Step |
|---|---:|---:|---:|---:|
| 0 · Previous checkpoint | 497,061 | 12,944 | 572,849 | — |
| 2 · Use 15-bit probabilities without inflating the tails | 497,033 | 12,916 | 572,793 | −56 |
| 14 · Raise the update rate by 12.5% | 497,023 | 12,920 | 572,787 | −6 |
| 122 · Use one wide product in the reader | 497,023 | 12,908 | 572,775 | −12 |
| 128 · Use the peak Walsh mask, 0xe8 | 497,026 | 12,901 | 572,771 | −4 |

These differences are specific to the stated order. The history mask increases
the arithmetic stream by three bytes and saves seven packed bytes with the wide
reader. With the split product, the two history rules tie at 572,787 bytes.
The shortest arithmetic stream overall, row 15 at 497,021 bytes, costs 572,811
as an executable. These measurements show why counting just that stream would
have picked the wrong program. The two sampled masks also lost to the peak.

## Search and causal prediction

The input model is MinArc's pinned stream-synthesis reader, key 5. The
packet linker and instrumentation live in src. Shared headers come from
research/shortest_x86. The existing
Pasqda writer and independent reader supply the interval operations.
The postprocessor updates 16 rows of residual logistic weights after each bit.
Its 17 features include the base forecast, disagreements with other forecasts,
a bias, the predicted sign and the backoff model's contribution. All weights
start at zero. The winning rate is 18 / (16 × 8192). The baseline uses
16 / (16 × 8192).

The search builds a signed error histogram over 18,022,496 forecasts. Before
each bit, take the byte at bits 8 through 15 of the past and a column given
by the five most recent bits. Add 8192 y − (2p + 1) to that cell, where p
is the teacher's 12-bit forecast and y is the observed bit. For each of the 32
columns compute the 256-point Walsh transform. Among four-bit masks, keep
the original 0x0f as a control. Select the largest squared coefficient norm
of the other 69, then sample twice without replacement from the remaining
squared norms with integer tickets and seed 20261230. A direct signed matrix
product independently checks the 69 × 32 relevant transform coefficients.

Only the four selected history bits plus five recent bits index the changed
weight bank at decode time. The mask is compiled into the reader. Using the
masked byte as is avoids instructions to pack its bits. The sparse indexing
reserves 7,680 additional rows of 17 floats in zero-initialized memory
(522,240 virtual bytes). Only 512 distinct row addresses of the bank are
reachable. The executable cost includes all resulting changes to code, memory
descriptors and compressed constants. There are no saved weights or trace
files needed at runtime.

The first eight predictor configurations vary the original rate, PPM feature
scale, bias and two history XORs. The next twelve add three proposed masks,
higher rates, zero bias and changes to the relative step of shared rows.
For each predictor the six coding laws use (bits, threshold, shift) in
[plan.py](plan.py). Round the forecast down to a bin, clamp it to the last
bin and reflect the upper half. When the distance to the nearest extreme
is below threshold, add that distance shifted right by the stated shift.
Reflect back. Threshold zero disables this adjustment. Each coding law uses
an odd midpoint weight 2v + 1 and denominator 2^(bits + 1). The wide reader
is an additional build for just the unadjusted 15-bit law for each predictor.

Training uses the unquantized forecast, so one pass per predictor suffices for
all six coding laws. The builder extracts the observed label from the low bit
of the first trace channel and clears it before forecasting. Each of the 120
encoded results is decoded independently against the complete trace, including
the required read-ahead into the charged side stream. One history XOR only
permutes rows, giving 114 distinct stream digests. All 140 complete binaries
are distinct. Each outer diagnostic must emit the exact linked inner image.
Only the selected final executable is run through the entire native decode.
The cache regeneration separately runs the instrumented checkpoint.

## Reproduce

Use Linux x86-64 with Python 3.11 or newer, GNU binutils, GCC/G++, Lean 4.19.0
and the 14 original Calgary files. The recorded versions are Python 3.12.16,
GCC 14.2.0 and GNU ld 2.44. Compiler and linker versions can affect prices.
The control is required to match its pinned SHA-256. Use a fresh output
directory for each command. Run from research/shortest_x86.

Verify the archived table, all three mask selections and the generic Lean
proofs without a local checkpoint, Calgary data or native reader execution.

```sh
python3 -m unittest dequant.test_dequant dequant.test_certificate dequant.stream.test_stream
python3 -c 'from dequant.stream.runner import prove,EVIDENCE; prove(EVIDENCE,frozen=True)'
```

Native builds additionally require the local MinArc-Stream-Synthesis.zip
checkpoint. Its reader derives from the [historical PAsQDa experiment](../../README.md#historical-target--pasqda-april-2005)
by way of the MinArc adapters. The historical decoder credits Mahoney,
Rhatushnyak and Skibiński. The repository omits the adapted third-party
source and counter table. [The builder](build.py) reads only
`runs/key5/decoder.cpp` and `src/c` from the ZIP, checks their lengths
and SHA-256 values before compilation, and uses no archive paths as
destinations. Run trusted inputs in an isolated Linux environment.

The cold command derives both traces from the control. It verifies them and
the original output before using them. It then runs every encoder, builds and
checks all 140 executables, checks Lean and replays the winner. The result
directory contains the standalone winner.run and summary.json.

```sh
python3 frontier_cli.py arithmetic /path/to/calgary /path/to/control.run results \
    --checkpoint /path/to/MinArc-Stream-Synthesis.zip --jobs 3
```

Reuse results-traces for another search with --cache. The shorter command
below recomputes the mask, one stream and its reader. It checks the encoder,
the outer recovery and the complete binary digest against row 128. It skips the
other trials, proof compilation and native replay.

```sh
python3 frontier_cli.py arithmetic /path/to/calgary /path/to/control.run quick \
    --checkpoint /path/to/MinArc-Stream-Synthesis.zip --cache results-traces --rebuild-only
```

## What Lean checks

[Arithmetic.lean](Arithmetic.lean) imports the earlier MinArc dequantization
proofs. It checks the equality of the two arithmetic interval formulas, an
interior cut for a valid bin, 32-bit intermediate and 64-bit product bounds,
the masked history address bound and a general finite minimum theorem.
[Minimum.lean](evidence/Minimum.lean) checks the peak and the two ticket
selections on the measured energies, the presence and prices of all 140 rows
and a 78-byte improvement over the control. The full audit cross-checks
physical lengths, stream identities and recovery of the chosen reader.

The Lean proof takes measurements as data. Compiler correctness, floating-point
execution, trace capture and the actual byte comparison remain external checks.
The certificate covers the enumerated 20 × 7 grid. It makes no global
compression claim or claim about unseen data. Calgary was used for tuning.
The reconstruction target is the byte concatenation in research/calgary.sha256
order. The benchmark does not store file names, permissions or timestamps.
