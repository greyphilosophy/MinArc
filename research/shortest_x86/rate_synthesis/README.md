# Deriving a learning-rate matrix for MinArc's x86-64 Calgary specialist

This experiment changes how the decoder learns after each reconstructed bit. Its active predictor uses 16 contextual weight rows and 17 scalar features. The baseline applies one rate to all 272 updates. The solver derives the membership of two groups directly from how much each connection changes future coding loss. The stored result is a 17-word bit mask plus two rate constants and the code to use them. The adaptive weights themselves still start at zero.

The winner uses **0.75×** the base rate on 213 connections and **2×** on the other 59. The grouping describes roles in the 16-by-17 update loop. It is reused for every selection of the 16 physical weight rows. The 24,064-by-17 weight array stays in zero-initialized RAM. Neither the gradient nor the trace is stored in the executable. See RESULTS.md for complete measurements and CPU accounting.

## How the calculation works

At a single bit, x is the feature vector, p the prediction, y the actual bit and η the base rate 18/(16 × 8192). For the selected weight row in each context j and feature k, the update is

    w'ⱼₖ = wⱼₖ + η mⱼₖ (y − p) xₖ

The teacher and PPM inputs are fixed by earlier decoded data. The host clears the outcome bit before forecasting. One forward pass saves the probability at each step. One backward pass uses the recorded probabilities and regenerates the features and row indices. If A is the derivative of all later loss with respect to the updated weights, then at the baseline m = 1 the gradient contribution for the multiplier is

    Gⱼₖ += Aⱼₖ η (y − p) xₖ

The score derivative includes feedback through the next state. At each step, set B to the sum of Aⱼₖ xₖ over all active cells. The adjoint to propagate to an active weight is Aⱼₖ + xₖ (b − η B dp/dz), where b is the derivative of this step's bit loss with respect to the correction score z. The code uses the local slope of the mixer's piecewise linear odds gain, reconstructed from its recorded probability and the base odds. It uses zero slope outside the clamp. The forward directional test uses the actual mixer's row pointers, independently recomputes the forecasts and propagates a tangent instead of an adjoint. Agreement checks the local linearization. It does not imply differentiability of a quantized, byte-rounded ELF.

### The tractable problem

Use the integer rate q in 0 through 16, where m = q/8. G is rounded to units of 1/1024 bit per unit multiplier. H is a chosen positive penalty in the same fixed-point convention. The local score of a cell is

    G (q − 8) + H (q − 8)²

The factor of eight relative to the linear prediction in bits is absorbed into the score scale. H sets the strength of regularization. It is a design choice, not a measured Hessian. For an independently set rate, round −G/(2H) to the nearest integer with downward ties, then clip the offset to [−8, 8]. Tying all members of a row or column first sums their gradients. The product of row and column factors is tested empirically. Its components are solved separately.

For a two-rate matrix with a ≤ b, assign a whenever G + H(a + b − 16) ≥ 0, otherwise b. If a = b the result is independent of the assignment. Exactly 153 unordered pairs cover the full menu including equal rates. Each requires only one comparison per cell. This solves every binary assignment for the specified additive score, without encoding 2²⁷² configurations for a fixed distinct pair. Real rescaled weights affect later bits and interact. The practical objective includes the actual final stream, compiled decoder, and all stored overhead. Those are measured after synthesis.

### Scope of the proof

* Mixer.lean and Rates.lean give algebraic forward and reverse identities for the linearized update and show how tied gradients combine. The proof models algebra using integers, with slopes supplied as inputs.
* Rates.lean proves the direct clamped solution and additive optimality over alternative assignments.
* Palette.lean covers all assignments with at most two different rates from 0 through 16. Calgary.lean verifies each selected local solution at its recorded integer gradients.
* Precision.lean proves arithmetic split safety and equivalence between product and quotient-remainder formulas. Calgary.lean checks membership and a lower bound over all 11 recorded full executable lengths.

The two optimality statements have different scopes. Only the 11 compiled builds are compared by actual file length. Neither proof establishes a minimum over arbitrary x86-64 programs. Lean trusts the supplied measurements. Native evaluation is used for the large rate certificates. GCC, the instrumented traces, floating point, Linux execution and byte comparisons are external to the proof.

## Checking this Git checkout

Run these checks from this directory. The record checker regenerates the plans, winning model source and Lean ledger and compares the recorded hashes. It does not execute the decoder or rerun the benchmark.

```sh
python3 -B -m unittest -v test_synthesis
python3 -B verify_record.py
```

The checkout keeps one control decoder in `newer/decoder.cpp`. The trace probe
uses `decoder_source.probe()`. The linker binds the side-stream offset for
each model with `link.for_stream()`. The verifier regenerates the probe and
all eleven decoder sources and checks their exact bytes against the historical
manifest. `DRIVERS.sha256` covers the revised local drivers separately.

Run `python3 -m unittest test_synthesis test_experiment` from this directory
for the offline checks. In a fresh rebuild with the archive inputs restored,
`experiment.py CACHE CALGARY` runs control, learned and shared batches in order
with one, three and two workers respectively. The individual scripts still work.
Keep the original ZIP intact for historical reproduction.

To rebuild all eleven native executables from their archived arithmetic streams,
use the pinned Linux toolchain below and run the following in the checkout.

```sh
MINARC_RATE_ARCHIVE=/path/to/MinArc-Rate-Synthesis.zip python3 -m unittest test_rebuild
```

This checks the ZIP digest before extraction, compiles and runs the host prefix
encoder in a temporary directory, and compares each source, inner image and
final executable byte for byte. It does not refit the models or execute the
generated decoders. Use the separate replay instructions for output checks.

The original MinArc-Rate-Synthesis.zip is stored separately in the experiment owner’s Library. The repository omits compressed corpus data, binaries and redundant generated sources. To check the complete package before extracting it into a fresh directory, run `python3 -B verify_record.py /path/to/MinArc-Rate-Synthesis.zip`. The following instructions apply to that extracted package.

## Reproduction

These tools compile and run executable code. Use trusted inputs and a disposable working directory on Linux x86-64 with POPCNT, procfs, memfd_create and execveat. Use CPython 3.12, GCC/G++ 14.2, binutils 2.44 and Lean 4.19.0. Provide 14 original Calgary files in the order in calgary.sha256. The target is the concatenation of the contents. Directory metadata and filenames are outside this objective.

To check the delivered evidence, run from the extracted root.

```sh
sha256sum -c SHA256SUMS
python3 -m unittest -v test_synthesis
python3 certificate.py
python3 replay.py out/tiematrix2/winner.run /absolute/path/to/calgary
```

For the two-rate winner alone, run the Linux ELF with stdout redirected to a binary file. This can take a long time. No external model or data file is needed at extraction. replay.py uses a separate temporary directory, empty environment, closed input and direct byte comparison against all 14 inputs.

For a full rebuild, use a fresh copy of the package. Move out/ away first. Use a new absolute cache directory, or use the two matching cached files signals and levels. Allow a few GiB of scratch space.

```sh
mv out recorded
bash run.sh /absolute/path/to/trace-cache /absolute/path/to/calgary --native
```

Omitting --native runs the instrumented reconstruction only. The raw input to the search is a prior compressed MinArc checkpoint. The probe/ directory permits regenerating the two signals from that checkpoint. The build does not measure deriving the original checkpoint from scratch. The source under newer/ pins the 572,771-byte control. src/inner supplies unchanged seismic and side data. The experiment is an optional standalone research extension. It does not change MinArc General.
