# Spectral output-layer synthesis

The opt-in search keeps the split reader's neural and raster teachers
unchanged. It tries every nonempty subset of three discrete oscillators plus
the original single-bank split control. Each oscillator adds two adaptive
weights. This varies the final layer's width from two to six, leaving the
hidden network fixed. The decoder uses a shared six-slot implementation
and a one-byte mask. All variants pay for both decoding paths.

## Experiment

| File | Control ELF | Best spectral ELF | Extra bytes | Best stream change |
| --- | ---: | ---: | ---: | ---: |
| obj2 | 123736 | 127040 | 3304 | -1 |
| pic | 99168 | 102480 | 3312 | 0 |
| book1 | 262216 | 265520 | 3304 | 0 |

The optimizer minimizes the full linked size. It breaks ties by lower
mask. All spectral masks tie on obj2 and pic after alignment. Mask 2 wins
among spectral readers on book1. The original control wins all three.
The reader charge includes ELF headers, code, tables, symbols and padding.
The stream includes termination and lookahead. The header includes side
information. No weights or fitted coefficients travel outside the ELF.
Runtime weights, the original input and search traces are not archive bytes.

## Dynamics

Bits 0, 1 and 2 select periods 4, 8 and 16 in **teacher decisions**.
The neural teacher sees transformed decisions, including implied bits.
The raster teacher sees oriented pixels. Neither is a character clock.
Each mode uses a quantized cosine and its quarter-period shift. Their
weighted sum adjusts the teacher probability in proportion to the distance
to the nearer endpoint. One shared prediction error updates the enabled
weights, with integer damping and clipping. The teacher learns on its
original output so a cold forecast trace is reusable across masks.

The offline diagnostic in spectrum.json projects the teacher errors onto
the same columns. For an orthogonal pair, the projected squared error
energy in probability units is (cosine² + quadrature²) / (norm × scale²).
It peaks at period 16 on obj2 (0.3245), 16 on pic (0.0306), and 4 on
book1 (0.0579). These are sums over full periods, not bits saved.
Only this diagnostic drops the final eight decisions on obj2. All coding
and replay use the entire sequence. No projection from future data enters
the online predictor.

## Reproduction

Use trusted x86-64 Linux inputs with GCC 14.2 and POPCNT. Follow the
[split benchmark](../split/README.md) to generate ROOT and CACHE (its WORK)
for files 0, 11 and 13, retaining cold traces and standalone readers.
OUT must be a new directory. Keep executables, traces and corpus local.

```sh
python -m optimization.x86 spectral "$ROOT" "$CACHE" "$CAL" "$OUT"
python -m optimization.x86 spectral
python -m unittest research.shortest_x86.spectral.test_spectral
```

The first command generates new evidence in OUT. The second checks the
committed receipts against split controls and regenerates the Lean witness
in memory. The native replay checks each control and the smallest spectral
ELF per file against manifest-verified originals, with empty environment
and stdin. The remaining 18 candidates are linked and priced only.
Timings are from concurrent jobs and are not a speed comparison.

Spectral.lean proves the quantized Gram matrix, projection decomposition,
superposition and interference identities, resonance, damping, shared
feedback, energy and readout bounds, and finite cost selection.
SpectralPrices.lean certifies the two minima per file from the supplied
measurements. These results concern this fixed grid and this build.
They depend on empirical native measurements. The theory does not prove
machine-code equivalence or optimality over arbitrary frequencies or nets.

## Hidden layers from measured frequencies

The second experiment keeps the teacher fixed and synthesizes a nonlinear
hidden layer between the teacher and the arithmetic coder. For each file,
fold all signed errors (scale × outcome − forecast) modulo 4096 and compute
a real FFT. Rank bins 1 through 2047 by squared magnitude, breaking ties by
lower index. This omits DC and Nyquist. It keeps the full final partial
period with zero padding. The three highest peaks supply the candidate
frequencies. No FFT runs in the decoder.

| File | Top bins in order | Control ELF | Fixed spectral ELF | Hidden ELF | Shortest hidden stream |
| --- | --- | ---: | ---: | ---: | ---: |
| obj2 | 768, 1792, 489 | 123736 | 127040 | 126696 | 42818 |
| pic | 1966, 387, 947 | 99168 | 102480 | 102128 | 18253 |
| book1 | 1918, 460, 1556 | 262216 | 265520 | 265176 | 179485 |

A bin k means k cycles per 4096 teacher decisions. Each selected bin supplies
two hidden neurons with quadrature phases. For phase value x and teacher
bias b the activation is ReLU(x+b) − ReLU(b). A shared output error drives
the bounded, damped readout updates. The phase table has 16 entries. The
decoder reconstructs the layer from one count byte and two little-endian
bytes per selected bin. No trained weights or frequency tables are external.

All seven nonempty subsets tie in linked size per file after alignment.
Relative to the controls the shortest streams save two bytes on obj2 and
zero on both other files. The complete hidden readers add 2960 bytes each.
The fixed spectral and hidden builds use different code layouts, so the
difference between them cannot be attributed solely to frequency choice.

Use NumPy for the FFT and the same ROOT, CACHE and CAL as above.
Optionally append the previous run's pixels file to reuse its raster trace.

```sh
python -m optimization.x86 spectral-hidden "$ROOT" "$CACHE" "$CAL" "$NEW_OUT"
python -m optimization.x86 spectral-hidden
python -m unittest research.shortest_x86.spectral.test_hidden
```

The benchmark checks the zero-mask stream against the original packet and
executes the control and first lowest-cost hidden mask. It also replays
the cheapest stream among tied minima if different. This gives eight
standalone checks across three files. Other hidden variants are priced only.
The combined certificate compares 15 choices per file including the earlier
seven fixed spectral readers and counts the control once.

Hidden.lean proves phase folding, linear response identities, a conditional
rank bound, index round trips, activation and probability bounds and subset
coverage. HiddenPrices.lean checks the hidden and combined minima from
observed charges. The floating-point peak ordering, native implementations
and linked sizes are empirical. No claim covers unselected bins, arbitrary
hidden networks or a full-corpus run.

## Local time-frequency model

[TimeFrequency.lean](TimeFrequency.lean) uses the same 16-level phase index
and 4096-bin frequency grid as the hidden model. It measures two signed
quadratures on rectangular windows with absolute phase. For each bin, a
window can slide by subtracting outgoing contributions and adding incoming
ones. Overlap reuses history. Coding costs cover disjoint output intervals.

Two checked examples illustrate why a local spectrum can matter.

* A four-decision oscillation reverses sign after 16 decisions. Each half
  has power 262144 at bin 1024, while the full 32-decision response vanishes.
* A change from period four to period eight moves the stronger response
  from bin 1024 to bin 512 across consecutive frames.

The coherent power identity includes the cross term between frames. Simply
adding local powers loses this phase information. The model does not assume
arbitrary short windows form an orthogonal basis.

The causal bank chooses between two bins at each requested history length.
It returns no selection during warmup. Equal decoded prefixes imply equal
choices. A frame beginning at s becomes usable at s + width, even when
the next frame begins earlier. This timing precludes using a peak to
predict the same observations that revealed it.

A separate offline two-policy recurrence proves attainability, a lower
bound against every full schedule, and a linear backward cost pass. Charge
any transmitted policy choices, resets and transitions in their intervals.
Include the shared reader and setup once. The exact minimum applies when
the previous policy captures all relevant history for the supplied costs.
A stateful coder may require a larger state. An offline optimum does not
establish that a decoder can infer the chosen schedule for free.

These are Lean results on integer signals and supplied costs. No native
reader, benchmark measurements or default policies change in this step.

## Causal multiscale hidden layer

Run the local search with the same trusted ROOT, CACHE, CAL and optional
raster trace used for the hidden experiment. NEW_OUT must be new.

```sh
python -m optimization.x86 spectral-local "$ROOT" "$CACHE" "$CAL" "$NEW_OUT"
python -m optimization.x86 spectral-local
python -m unittest research.shortest_x86.spectral.test_local
```

The file descriptor is a one-byte scale mask plus three 16-bit frequency
indices from the original offline search. The reader adds bins 16, 32, 64,
128, 256, 512, 768 and 1024 and removes duplicates. Every 64 teacher
decisions it scores signed quadratures on the last 64, 256 and 1024
decisions. Each enabled complete window picks the first maximum positive
power. Identical winners share a centered ReLU pair. Inactive weights are
retained and frozen. The window selection uses teacher errors while the
active readout learns from its own error. Both histories are causal after
the descriptor has been read. No local switches are serialized.

| File | Control ELF | Best multiscale ELF | Stream change | Full-bank active set changes |
| --- | ---: | ---: | ---: | ---: |
| obj2 | 123736 | 126760 | -1 | 29070 |
| pic | 99168 | 102192 | 0 | 33170 |
| book1 | 262216 | 265240 | 0 | 75533 |

The stream column refers to the shortest stream among minimum-size
multiscale readers. All seven policies tie in full ELF size on each file.
The last column and activity.json use mask 7 only. The offline counters
record changes between consecutive frames, including initial activation.
Helped and hurt count changes in the probability assigned to the observed
bit across all teacher decisions, including implied bits. These counts
ignore magnitude. The arithmetic stream determines the actual byte cost.

The prefix ring uses 16 × 22 unsigned 32-bit entries of zero-initialized
runtime memory. Its 1408 bytes are not transmitted. Reader charges include
all ELF metadata, static code and data, and alignment. Header and stream
charges retain side data, termination and lookahead. Each standalone
reader is charged independently.

Local.lean covers prefix differences, retention until the oldest slot is
read, signed recovery after 32-bit wrap and 64-bit power bounds. The
independent test compares each native probability and activation mask
against direct window recomputation for all scale policies on synthetic
traces. LocalPrices.lean certifies the four multiscale choices, all seven
local choices and the union of 22 measured choices per file. The union
uses the original split control once and both earlier seven-choice menus.
The proofs cover the mathematical model and observed prices. Neither
machine-code equivalence nor an unrestricted minimum is claimed.

## Persistence and predictive contribution

Run the offline comparison with the same split CACHE and the completed
spectral-local output directory LOCAL. NumPy is required to recompute the
window tables. The second command checks the recorded evidence.

```sh
python -m optimization.x86 spectral-persistence "$CACHE" "$LOCAL" "$OUT_JSON"
python -m optimization.x86 spectral-persistence
python -m unittest research.shortest_x86.spectral.test_persistence
```

### Does the strongest frequency persist?

Use the same frequency bank as the full local reader. Compare disjoint
64, 256 and 1024 decision windows at lags 1, 2, 4 and 8 window widths.
Drop incomplete windows. A silent starting window is ineligible, and a
silent target counts as a miss. The independence reference is the dot
product of marginal peak frequencies on the eligible pairs, stored as
independent_numerator divided by starts squared. Alignment means a strictly
positive dot product of signed quadratures among repeats. These descriptive
rates are not significance tests. Pairs can share an endpoint with other pairs.

| Adjacent 64-decision frames | Raw repeat | Centered repeat | Centered independence | Aligned among centered repeats |
|---|---:|---:|---:|---:|
| book1 | 9.50% | 10.71% | 10.76% | 49.75% |
| obj2 | 12.06% | 13.17% | 12.67% | 51.65% |
| pic | 67.65% | 23.44% | 15.03% | 22.73% |

Centering removes the local residual mean before projection. For instance,
a wave with a period longer than the window can have a nonzero sum within
that window. A constant residual then contributes apparent frequency power.
The centered table is diagnostic only. It does not alter the native gate.

### Is the prediction worth using?

Each coded decision is scored against the unmodified teacher using the
nominal probability mass for the observed outcome. A positive number is
an ideal log-loss saving in bits summed over the entire file. Actual
arithmetic byte counts include termination and lookahead. The 8064 implied
obj2 bits update history without contributing loss or stream bytes.

| File | Full energy | Repeat | Earned | Both | Teacher bytes | Both bytes |
|---|---:|---:|---:|---:|---:|---:|
| book1 | -12.0543 | -6.7732 | -9.2769 | -4.6757 | 179485 | 179485 |
| obj2 | +6.7492 | +3.1076 | +6.1316 | +3.7610 | 42820 | 42819 |
| pic | -0.5835 | +0.1713 | +0.3089 | +0.2910 | 18253 | 18253 |

The full three-scale model learns as before. Repeat admits an active
pair only if it was also active on the previous 64-decision hop. Longer
analysis windows overlap in this policy. Earned admits it only when the
score from completed hops is positive. Both requires both tests. At each
boundary, multiply the old score by 15/16 and add the last hop's conditional
gain. This gain is log2 of the observed mass with the full model divided
by its mass with just that pair's contribution removed before rounding.
Individual gains need not sum to the total. The per-bin frame counts
exclude a final partial hop, while cumulative bits include it.

This is a paired replay with frozen learning trajectories. It measures
immediate readout changes, without simulating retraining after removal.
The candidate bins come from the original whole-file descriptor. Only the
gating decisions use exclusively past observations given that descriptor.
The new gates are offline diagnostics. Their decoder cost has not been
priced and their sizes are excluded from the standalone certificates.
Even the best one-byte stream saving cannot pay the existing seven-byte
descriptor. The compression defaults remain unchanged.

Persistence.lean proves a squared-error threshold for carrying a phase
vector forward, invariance to constant shifts after centering, disjoint
window separation, causality of the scaled evidence recurrence, and exact
likelihood-product and byte-cost comparisons. Floating-point logs, empirical
rankings and coder execution are outside these proofs.

### Can a reversal predict another reversal?

For each active pair, compare its signed quadrature vectors in the two
preceding disjoint 64-decision frames. A negative dot product triggers a
reversal flag for the next frame. Warmup and zero dot products do not
trigger it. The transitions table records the previous sign and the next
sign for each selected pair, even if the pair later drops out. Because
the full learning trajectory is shared, these are conditional readout
tests. The later frame is used only for scoring.

| File | Next negative after negative | Next negative after positive |
|---|---:|---:|
| book1 | 50.11% | 50.09% |
| obj2 | 50.12% | 49.01% |
| pic | 53.92% | 48.94% |

Percentages exclude zero target dot products. The JSON retains all zeros.
These rates concern all active pairs. The earlier alignment table conditions
on the same bin winning both windows and answers a different question.

| Ideal bits saved versus teacher | Keep | Silence flagged | Invert flagged | Rotate flagged | Invert all | Signed score |
|---|---:|---:|---:|---:|---:|---:|
| book1 | -12.0543 | -7.4151 | -6.9101 | -7.6293 | -0.6710 | -11.6787 |
| obj2 | 6.7492 | 4.7443 | 1.6275 | 1.8971 | -10.1985 | 4.2225 |
| pic | -0.5835 | 0.1334 | 0.5508 | -0.0697 | -0.0309 | 0.9803 |

Inversion negates a pair's weighted contribution. Rotation negates both
wave inputs before the centered ReLU. Signed score uses the sign of the
previously accumulated leave-one-pair-out evidence instead of the phase
flag, silencing a pair at zero. No new policy produces a smaller stream
than the best prior policy for any file. This screen adds no decoder
policy or standalone price claim.

Persistence.lean proves two thresholds for squared vector error. Negation
beats keeping when the next dot product is negative. It beats silence only
when minus twice that dot product exceeds the prior vector's power. The
thresholds describe a realized pair of vectors. They do not predict the
future dot product or establish arithmetic savings.

## Bounded signed amplitude

Run with the same trusted ROOT, CACHE, CAL and optional raster trace used by
spectral-local. Pass a fresh NEW_OUT. Executables and traces stay local.

```sh
python -m optimization.x86 spectral-amplitude "$ROOT" "$CACHE" "$CAL" "$NEW_OUT"
python -m optimization.x86 spectral-amplitude
python -m unittest research.shortest_x86.spectral.test_amplitude
```

The inner predictor retains all three time scales and learns on its original
path. Let p be the teacher forecast, n the probability scale, d the signed
difference between the local prediction and p, and e = n × outcome − p.
Start with C = E = 0. Before observing the next outcome, use the minimizer
of the fitted quadratic (E + λ) a² − 2 C a on [−1,1].

* Set λ = n²/64, then clip C/(E + λ) to [−1,1].
* Quantize to the nearest multiple of 1/32768, breaking half ties away
  from zero. Add the resulting scaled correction to p, truncating the
  correction toward zero. Both endpoints are representable.
* After observing the bit, update C ← C − trunc(C/H) + d e and
  E ← E − trunc(E/H) + d². The seven policy IDs 1 through 7 use
  H = 2^(4+2×ID), ranging from 64 to 262144 decisions.

All history is available to the reader, including implied object bits.
The descriptor is one policy byte plus three 16-bit frequency indices.
The scale policy replaces the former window mask. No amplitude trajectory
is serialized. The reader includes the local predictor, gain logic, ELF
headers and alignment. The stream includes termination and lookahead.
The benchmark charges the complete per-file executable, including side
data, without amortization across files.

| File | Control ELF | Adaptive ELF | Selected H | Stream change | Fractional nonzero gains / decisions |
|---|---:|---:|---:|---:|---:|
| obj2 | 123736 | 127328 | 1024 | −1 | 1937588 / 1974520 |
| pic | 99168 | 102760 | 64 | 0 | 2419383 / 4105728 |
| book1 | 262216 | 265808 | 64 | 0 | 5030637 / 5031488 |

All seven adaptive variants tie on executable size per file. Resolve ties
by stream size then policy ID. The selected obj2 stream also matches the
best earlier local stream. The histogram in gains.json counts −1, (−1,0),
0, (0,1), +1 in that order across all decisions. A fractional gain may
leave the integer forecast unchanged. The diagnostics run separately.

Amplitude.lean proves clipping optimality for a squared normal-equation
residual and the monotone, 1-Lipschitz projection under explicit ordered
scalar laws. It also proves nearest-grid optimality for positive denominators,
the equivalent integer quadratic comparison, bounded signed corrections
and prefix causality. These are per-decision fitted objectives. Minimizing
them does not imply minimal arithmetic length. The rounded decay recurrence
approximates exponential weighting.

AmplitudePrices.lean separately certifies measured minima among the seven
adaptive readers and across 29 candidates per file, including previous
menus with a single control. Native replay covers the control and selected
adaptive reader per file. Other adaptive builds are linked and priced.
The certificates depend on observed costs and do not establish machine-code
equivalence or an optimum over arbitrary predictors. Defaults stay unchanged.

### Log loss and an oracle ceiling

For coding, score the probability assigned to each actual coded outcome.
Minimizing summed negative log probability maximizes the product of these
masses when denominators are fixed. LogOracle.lean gives an example with
two observed ones and probabilities (500+25a)/1000 and (100−8a)/1000.
On every rational grid a=t/q in [−1,1], +1 minimizes squared error and
−1 maximizes likelihood. Their respective mass products are 48300 and
51300. This example concerns a shared gain fitted to past observations.

For the frozen local correction, let p be the teacher's observed mass and
d the absolute displacement. Assume symmetric endpoints p±d with d<p.
Drop unchanged decisions. Even a selector seeing the next outcome can
obtain at most p+d. Let B, E and U multiply p, (p+d)(p−d) and p+d
respectively across positions. Given (B²/E)^1000 ≤ 2^s, the Lean proof
bounds U/B by 2^bits using integer powers alone. For m,k positive with
(1+1/(4m))^k ≤ 2, the sufficient bit budget is n/k + ms/1000.

| File | n cap | s | m | k | Ideal gain ceiling (bits) |
|---|---:|---:|---:|---:|---:|
| book1 | 1843531 | 12726 | 230 | 638 | 5817 |
| obj2 | 537523 | 3450 | 238 | 660 | 1636 |
| pic | 244861 | 615 | 379 | 1051 | 467 |

These are conditional bounds relative to the teacher. Use proposed counts
from gains.json (conservatively including implied positions) and round
the negative sum of energy and invert_all gains in persistence.json up
to millibits. Floating measurements suggest the premises. Lean does not
verify trace extraction, floating error or finite coder length.

The measured adaptive ELF exceeds the control by 3592 bytes and the
mask-7 local ELF by 568 bytes. Only book1 has enough ideal headroom to
warrant testing a similarly priced incremental change, even after adjusting
for the local endpoint's gain relative to the teacher. Reprice any new
implementation. Prefer causal log scoring with positive masses and compare
finished executable sizes. The bounds do not cover changes to earlier
predictor state or a larger correction range.

### Final log-score feedback

This opt-in cold search rebuilds the neural forecasts for each model.
It cannot replay a fixed teacher trace as the model changes its own future
inputs. The cached joint trace supplies labels and file boundaries only.
Use the same private split ROOT, CACHE and Calgary originals as above.
On x86-64 Linux with GCC 14.2, run from the repository root with a new OUT.

```sh
python -m optimization.x86 spectral-logloss "$ROOT" "$CACHE" "$CAL" "$OUT"
python -m research.shortest_x86.spectral.score "$OUT"
python -m optimization.x86 spectral-logloss
python -m unittest research.shortest_x86.spectral.test_logloss
```

The last two commands check the committed receipts and tests. The first
writes new receipts and a Lean certificate into OUT. Keep OUT private.
The diagnostic replays neural probabilities excluding 8064 implied obj2
decisions. Those labels still update causal history.

* Control rebuilds the unmodified split reader.
* Network uses y minus the coded probability (2p+1)/65536 for the
  correction and mixer rows. Each row receives the pre-update skip
  factor 1+active[j]. Backpropagate through the quarter-scaled bit
  feature into the bit head and recurrent input updates. The context
  mixers blend three parts local logit residual and one part final.
  Word softmax and auxiliary bit heads retain local cross-entropy training.
  This is a surrogate gradient through the approximate exponential,
  quantization and clipping. There is no differentiation through the
  arithmetic coder, discrete vocabulary selection or across the full history.
* Joint also selects all three scales with the existing amplitude bins.
  Start gain at +1 so the hidden weights can learn from zero. For signed
  displacement d toward the observed outcome and doubled observed mass M,
  move the Q15 gain by trunc(4096 d / max(1,M)) then clip to ±32768.
  Hidden readout updates use the old gain, available probability room
  and inverse observed mass. Raster uses the adjusted probability for
  its own logistic update and has no half-step. The spectral peak
  selector still uses residual energy. The joint comparison measures
  the entire added path, including its effect on subsequent learning.

| File | Earlier ELF | Rebuilt control | Network | Joint | Streams (control / network / joint) |
|---|---:|---:|---:|---:|---|
| obj2 | 123736 | 123800 | 123328 | 126584 | 42820 / 42796 / 42796 |
| pic | 99168 | 99232 | 98784 | 102040 | 18253 / 18253 / 18253 |
| book1 | 262216 | 262280 | 261776 | 265032 | 179485 / 179430 / 179432 |

The rebuilt control costs 64 extra bytes per file versus amplitude.json
with identical stream lengths. Keep both baselines. Neural-only saves
472, 448 and 504 bytes versus the matched build. Only 24, 0 and 55 bytes
respectively come from the streams. The remainder is a linked reader size
change. In particular pic bypasses the neural path. These are individual
executables and do not imply a saving of three readers in a joint archive.

| Ideal coded bits | Control | Network | Joint |
|---|---:|---:|---:|
| obj2 | 342520.163 | 342333.079 | 342329.005 |
| book1 | 1435841.858 | 1435403.396 | 1435418.737 |

Count each complete linked ELF, including reader, code, tables, ELF
metadata, alignment, header, the joint seven-byte descriptor and terminated
stream with lookahead. The integer gain requires no transmitted history.
logloss.json includes standalone output and ELF hashes and wall seconds
for encoding including linking and for running the standalone reader.
Times reflect concurrent load and exclude shared compilation, input
preparation and failed attempts. All nine new executables recovered the
manifest originals with empty environment, empty working directory and
no stdin. One joint book1 encoding was killed and retried with less
concurrency.

LogFeedback.lean proves the logistic residual identity, reciprocal score
ordering, clipped step bounds and direction, and a conditional range guard.
LogPrices.lean certifies the least observed cost among the three new
builds and the earlier control per file. Hash checks, code generation,
native recovery and floating-point diagnostics are empirical. No global
optimality or executable equivalence claim is made. Defaults stay unchanged.

### Full Calgary champion with final log-loss feedback

Port the neural-only update to the shared Long20 implementation 43.
The feedback probability includes the history correction before coding.
The encoder regenerates all 18,022,496 decisions from known outcomes
and verifies file IDs and labels. History and training include the 8,064
implied decisions, which bypass arithmetic coding and Long20 cell updates.
The residual is a surrogate gradient through clipping and rounding.
No amplitude controller, spectral descriptor or frequency data are used.

| Reader | Neural stream | Packed | Fixed | Complete ELF |
|---|---:|---:|---:|---:|
| Shared Long20 43 | 492914 | 14801 | 61369 | 569084 |
| Final feedback | 492993 | 14870 | 61369 | 569232 |

Packed bytes include the reader and the first 4,800 geo bytes. Fixed
cost includes 37,467 remaining geo bytes, 4,573 side bytes, 18,249
raster bytes and 1,080 framing and mask bytes. Each linked executable
includes its model choice. The stream includes termination. Training
traces and compiler inputs stay local. No external decoder is needed.

The measured minimum stays with the incumbent. The feedback build costs
148 more bytes, comprising 79 stream and 69 packed bytes. The per-file
ideal losses in champion.json reproduce both coded streams. On book1 and
progl feedback saves 50.74 and 1.65 ideal bytes. The other ten neural
files lose ground, with 68.17 extra ideal bytes on obj2. The geo and pic
streams are fixed. Ideal lengths do not include coder rounding.

Use the [shared prediction benchmark](../shared_prediction/README.md)
output directory SHARED, its pinned 569173-byte seed SEED and manifest
originals CAL. Use GCC 14.2 on x86-64 Linux with POPCNT. OUT must be new.

```sh
python -m optimization.x86 champion-logloss "$SHARED" "$SEED" "$CAL" "$OUT"
python -m optimization.x86 champion-logloss
python -m unittest research.shortest_x86.spectral.test_champion
```

The first command checks the private input pins and writes measurements
and a Lean certificate under OUT/model. The second checks the committed
receipts and generated certificate. Both archives are executed separately
with empty environments, stdin from /dev/null and only the archive in the
working directory. Recovery is compared directly to all 14 manifest files
in order. Timings measure the forecast and native replays separately,
exclude compilation and packing and reflect concurrent system load.

ChampionFeedback.lean covers Q12 projection, context residual rounding,
16-bit update range, implied-label replay and the break-even condition.
ChampionPrices.lean certifies the two observed totals and their minimum.
Compilation, execution, hashes and measured inputs are empirical. This
experiment leaves default prediction unchanged.

During this run [age retention](../age_retention/README.md) landed on
main with a 569,079-byte signed-age reader. The extended certificate
checks its observed 492,908 + 14,802 + 61,369 against both Long20 builds.
Its independent native receipt supplies the third witness. The feedback
port and two fresh replays use the shared Long20 architecture selected
at the start of the experiment.
