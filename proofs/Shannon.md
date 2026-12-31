# Exact finite Shannon costs

A cost with fields `top` and `bottom` represents log₂(top / bottom)
bits. Keep both integers until the final comparison. For example,
adding two costs multiplies their ratios. A model assigning an observed
outcome zero probability has infinite cost. Use positive totals and
positive cost numerators. The raw arithmetic structure permits 0/0,
which has no information-theoretic interpretation. The library works
directly in the ratio domain without a real logarithm implementation.

## What Lean checks

* `info`, `wholeBits`, `length_spec` and `rounded` give exact thresholds
  for the information in an event of mass w/t. For positive supported
  events the least integral length is at least the ideal cost and less
  than one bit above it. Never call `lengthBits` for zero weight.
* `kraft` bounds the sum of occupied slots for these rounded lengths.
  For an exact Kraft sum choose grid = 2^D with D at least the largest
  length. Smaller grids can truncate terms. This result does not
  construct a prefix tree or prove the general source coding theorem.
* A table holds observed counts nᵢ and integer model weights qᵢ. Use
  N = Σnᵢ > 0 and a positive model denominator d ≥ Σqᵢ. Costs are
  block totals. Divide their bit interpretation by N for averages.
  The three ratios are

      entropy         N^N / ∏ nᵢ^nᵢ
      cross-entropy   d^N / ∏ qᵢ^nᵢ
      KL divergence   (d^N ∏ nᵢ^nᵢ) / (N^N ∏ qᵢ^nᵢ)

  Zero counts contribute a factor of one. `decomposition` checks the
  cross-entropy identity. `gibbs` and `nonnegative` prove the lower
  bound via an integer AM-GM proof, clearing denominators and allowing
  unused model mass. The expanded ratio list is a proof witness.
* `chain` prices a route and its conditional member. For `mixture`
  each row represents one distinct latent route to the **same** event.
  Set priorTotal to the sum of the route weights and use a common
  conditional grid. `mixture_mass` checks the mass bound and `overlap`
  shows the marginal cost is at most any single route cost. Supply
  normalized conditional distributions across events and include each
  latent route once. The decoder must be able to compute the mixture.
* `pays` compares two block likelihoods on a common denominator. Use the
  same observed events on both sides. A candidate with a fourfold
  likelihood gain exactly covers two extra bits. The theorem requires
  equal observation counts. Event alignment is the caller's responsibility.

The ratios can grow very large. These proofs supply a specification for
optimizer comparisons. They do not replace the production entropy coder,
price the finite arithmetic interval, or establish a new executable size.
Charge all emitted metadata, selection, model, reader and framing bytes
before accepting an actual archive improvement.

Run the focused checks from the repository root with Lean 4.19.0.

```sh
build=$(mktemp -d)
LEAN_PATH="$build" lean -DwarningAsError=true -o "$build/Shannon.olean" proofs/Shannon.lean
LEAN_PATH="$build" lean -DwarningAsError=true proofs/ShannonTests.lean
```

## Forecast discovery

The x86 optimizer uses this specification in its opt-in `shannon` command.
It requires NumPy, Lean 4.19.0 on PATH, the existing recurrence toolchain,
the two-strong 570198-byte control and its private forecast cache.
Use a fresh working directory.

```sh
python3 research/shortest_x86/frontier_cli.py shannon WORK CONTROL FORECAST
python3 -m unittest research.shortest_x86.test_shannon_search research.shortest_x86.test_double_base
```

Each row contains the zero and one counts for a folded 15-bit forecast.
The high side complements both the forecast and the event. The reader's
mass for a one is (2p+1)/65536. The Lean executable compares the original
forecast with two grid points near the empirical frequency. The search
retains the original on ties. For each positive integer k, a change is
proposed only if its likelihood ratio strictly exceeds 2^k. The reported
zero also covers gains below one bit.

`optimalPair` proves the choice among the three proposals and `threshold`
proves the strict test for positive original likelihood. Events have
positive likelihood on this grid. The proofs do not claim exhaustiveness
over other grids, stateful predictors or compiled x86 programs.

Charges of 32, 24, 16 and 8 bits per correction create a nested menu.
These are screening parameters. Empty and duplicate proposals require
no new image. The actual reader price is measured by compiling each
distinct switch, checking all 32768 possible inputs against the selected
map, recoding the full stream, and packing two layouts. The unmodified
control participates without a selector. Both the counts and the results
are in-sample. Use the measured winner only after separate native replay.

### Calgary result

The 18014432 coded decisions exclude 8064 implied updates. Best of two
layouts for each distinct switch, including 61369 fixed bytes in each ELF.

| Charge in bits | Changes | Main bytes | Packed bytes | ELF bytes |
|---|---:|---:|---:|---:|
| Control or 32 | 0 | 495559 | 13270 | 570198 |
| 24 | 1 | 495556 | 13278 | 570203 |
| 16 | 2 | 495553 | 13285 | 570207 |
| 8 | 24 | 495527 | 13632 | 570528 |

The full command used 75.983 CPU seconds and 153.793 wall seconds
including interpreter startup. Peak child RSS was 371504 KiB. This
excludes the original cache creation, exploratory checks, independent
verification, CI and prior native replay. The result is scoped to this
teacher and these eight rows. The selected ELF matched the control byte
for byte. Its prior standalone receipt is recurrence/evidence/native.json
under research/shortest_x86. This search did not repeat native execution.

### Sharing one charge

Add `--shared` to the shannon command to collect contiguous folded
forecasts with the same replacement. Each maximal run is tested alone.
Add the strict integer gain bounds of its disjoint events and require at
least 32 bits in aggregate. A changed zero-score entry still improves
likelihood because the selector preserves ties. ShannonShared.lean proves
composition of strict gains and the shared charge implication. The sum
can underestimate joint gain by discarding fractional bits. This screen
does not rule out cheaper readers for runs it skips.

On the same cached Calgary data, 2 and 3 both move to 1 and clear 28 and
18 bits respectively. Neither alone clears 32. Range and switch generated
identical images in both layouts. Direct mirrored comparisons cut the
best packed reader for this pair from 13285 to 13282 bytes. Six saved
payload bytes could not cover the twelve extra reader bytes. The best
pair cost 570204 bytes, one byte above the earlier single correction.
The combined certificate checks ten distinct executable hashes across
both experiments using the same 570198-byte control. Python checks
identity and accounting, Lean checks the corresponding finite price list.

The additional command took 107.042 CPU seconds and 189.723 wall seconds,
including a fresh discovery pass and both control layouts. It matched
the previously verified control byte for byte. No fresh native replay.

### Learning across separated regions

Use `shannon --stride WORK CONTROL FORECAST` in the same CLI. Each
rule applies one signed offset to folded forecast indices in equal-width
bands. Parameters are start, width, distance between starts, repeat
count and offset. The distance exceeds the width. Higher-side forecasts
receive the mirrored change. All other predictions remain unchanged.

The search uses prefix sums of log likelihood changes. It tries all
legal starts on the folded grid for widths 1, 2 and 4, distances of
2, 3, 4, 5, 8, 16, 32, 64, 128, 256 or 512 widths, and 2, 4 or 8 repeats.
The 24 offsets are signed 3 and signed powers of two through 1024.
No clipping is allowed. Floating-point ranking selects one finalist per
width for each of two objectives, total gain and minimum band gain.
Lean multiplies the exact joint likelihoods including any individual
losses, then checks each band's gain separately. The minimum objective
requires every band to clear one bit. A zero in the band report can
mean a loss or a gain of at most one bit. Neither screen proves a global
optimum. ShannonStride.lean proves separation and the integer threshold
identity. The actual filter and data extraction are external to Lean.

The 36,615,876 legal rules were scored on 18,014,432 coded Calgary
decisions from the same pinned control. In-sample measurements follow.
Each compiled map was checked at all 32768 inputs before recoding.

| Objective | Rule | Strict joint bits | Best ELF bytes |
|---|---|---:|---:|
| Minimum | 1,1,2,2,-1 | 26 | 570215 |
| Total | 2,1,2,2,-1 | 29 | 570215 |
| Minimum | 29,2,4,2,+16 | 16 | 570218 |
| Total | 2,2,128,2,-1 | 46 | 570216 |
| Minimum | 45,4,32,2,+16 | 20 | 570219 |
| Total | 1,4,512,4,-1 | 56 | 570212 |

The 45–48 and 77–80 bands separately cleared ten and nine bits.
The largest joint gain came almost entirely from the first band.
The best new image saved seven main bytes but added 21 packed bytes.
Across all three menus the certificate checks 22 distinct images.
The winner matched the prior native control byte for byte. No fresh
standalone replay was needed to identify the same image.

The final command took 79.588 CPU seconds and 80.155 wall seconds
including compilation and discovery, with 378016 KiB peak child RSS
reported by the build. Separate development runs used 47.680 CPU seconds
for the first total-only benchmark and 15.133 for an interrupted
discovery pass before correcting a local variable collision. Existing
cache generation, ad hoc diagnostics, tests and CI are outside the totals.
