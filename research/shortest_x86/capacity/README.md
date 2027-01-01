# Width discovery for the FIFO x86-64 predictor

Run from the repository root with the project Lean toolchain on PATH.

```sh
python3 -m optimization.x86 proof-search capacity audit
python3 -m optimization.x86 proof-search capacity screen OUT SIGNALS
python3 -m optimization.x86 proof-search capacity bench OUT SEED CALGARY SIGNALS
```

Use a fresh private OUT per command. The benchmark uses the existing x86-64
Linux toolchain, the 569,445-byte key-87 executable from recipe_proof, the
14 originals and the pinned 576,719,872-byte causal input from suffix.
The public audit needs none of those private files. It validates the
aggregates, generates a Lean file and runs Lean with warnings as errors.

## Which widths?

The short screen varies the common hidden width from 8 through 1,024,
doubling each time. It then tries the integer midpoint on either side of
the best where a neighbor exists. On the first 524,288 decisions the best
was 1,024, with 22,430.57 ideal bytes versus 22,443.39 at 32. The extra
trial was 768. These estimates omit the decoder, arithmetic termination
and the rest of the corpus. They cannot exclude any width.

The full search prices common widths 32, 64, 128 and 256. When 64 wins
the 32/64/128 bracket, the optimizer also prices 48 and 96. The pinned
certificate requires that bracket and fails closed on a different outcome.
The two stages have different budgets. All full candidates use the same
4,096-word FIFO, the same upstream signals and the existing step sizes.

Three additional programs vary how capacity is used.

* Split keeps 128 recurrent dimensions and uses the first 32 for words.
  Separate lexical vectors avoid paying for unused dimensions in memory.
* Grow starts at 32, counts incorrect binary predictions by the recurrent
  readout, then adds 32 after each 65,536 misses up to 128. The width is
  latched at byte boundaries. The lexical layer remains at 32. No transmitted
  growth schedule or saved state is needed. Allocation covers the full cap.
* Routed uses 64 recurrent dimensions, 32 word dimensions, 16 coordinates
  for normalized retrieval with 16 points per preceding byte, and 48
  coordinates for the recurrent readout and its gradient. The additional
  retrieval feature brings the mixer to 21 inputs.

The scaling model interpolates between endpoint observations in width,
log2 width or reciprocal width. It chooses the least sum of absolute
integer residuals, separately for the dyadic prefix scores in microbits,
the complete main streams in bytes and the best executable at each tied
dyadic width. These simple models cannot capture an interior optimum.
The midpoint tests are chosen from the measured bracket. A fit never
prunes a program or extrapolates a certificate.

## Price and evidence

Each full forecast covers 18,022,496 decisions. The arithmetic coder and
independent reader skip the same 8,064 implied bits while updating the
predictor. Each plan crosses two layout choices with prefix keys 0 and 87.
For each of the 36 compact programs the outer unpacker must recover the
linked inner image exactly. The unshortened layout is 18 bytes larger
and dominated for all 36. Only the minimum requires full standalone replay.

Count 37,467 seismic bytes, 4,573 break bytes, 18,249 stored raster bytes,
1,080 loader bytes, main stream and packed prefix. The prefix includes
code, constants, alignment and 4,800 bytes of shared seismic data before
packing. Four zero bytes are supplied by the mapped segment. Program
choice is compiled into the reader. Online weights, generated constants
and growth require no external files. The weight-array RAM estimate covers
the input, output, word and context vectors, excluding other process memory.

Lean checks exact route coverage, serialized totals and minimum, dyadic
and midpoint decisions, scaling residuals, projection bounds and the
deterministic growth rule. QuantEnvelope supplies a separate arithmetic
lower bound with 24 fractional bits per bit. For a matching transcript,
the proof transfers to any implementation with at least the charged
non-payload overhead. The reported count of such cuts includes equality.
The scanner, compiler, byte prices, correspondence to the formal transcript,
and native execution are empirical inputs to these proofs.

A separate theorem excludes all explicitly stored, independently packed
dense weights with 8 ≤ word width ≤ state width ≤ 1,024 and at least
four bits per scalar. Even 8/8 requires 641,028 bytes. This exclusion
does not extend to low-rank, entropy-coded, shared or generated weights.
Other online widths, learning rates, topologies, prefix keys and arbitrary
machine programs are open. No distribution-wide optimality is inferred.

## Calgary results

| State | Words | Policy | Main | Packed prefix | Best ELF |
|---:|---:|---|---:|---:|---:|
| 32 | 32 | fixed | 493661 | 14415 | 569445 |
| 48 | 48 | fixed | 493578 | 14431 | 569378 |
| 64 | 64 | fixed | 493524 | 14416 | 569309 |
| 96 | 96 | fixed | 493491 | 14423 | **569283** |
| 128 | 128 | fixed | 493528 | 14431 | 569328 |
| 256 | 256 | fixed | 493857 | 14431 | 569657 |
| 128 | 32 | split | 493644 | 14431 | 569444 |
| 32 to 128 | 32 | grow | 493675 | 14504 | 569548 |
| 64 | 32 | routed | 493611 | 14746 | 569726 |

The best uses columns and key 0. Its main stream saves 170 bytes and
its packed reader spends eight more than the control. The winning
width is specific to this data, update rule and reader family. In particular
the prefix score improved from 64 to 256 while the full total got worse.
Under the fixed input and step sizes, the next untested midpoints around
the minimum are 80 and 112. The certificate does not rule them out.

The experiment used the previously pinned base forecast, regenerated the
other eight and reused the causal signals. Private bench regenerates the
base as well and requires its digest. The recorded CPU accounts for
250.893 s of screening including the refinement, 5047.956 s of full
forecasting and 150.618 s for recoding, arithmetic replay, compiling,
packing and inner image checks. These totals include benchmark compilation.
Upstream signal production, the historical control forecast, development,
CI and proof checking are separate. The audit reports its own runtime.

Both the provisional 64-wide winner and final 96-wide winner ran in empty
working directories with empty environment, no stdin data and no external
model. Both exited zero, emitted no stderr and matched the 3,141,622 bytes
in manifest order. Standalone CPU was 1,659.927 s for 64 and 1,736.459 s
for 96. Peak RSS was 798,108 and 817,692 KiB respectively. The final
executable SHA-256 is
`27cce344bf275e4f83e62d366b99f99735326e84c855503fa926f5b7079efd20`.
Only aggregate measurements are checked in.

## Training-free preflight

Run `python -m optimization.x86 proof-search capacity preflight FILE` or
supply a Calgary directory (14 SHA-256 checks, manifest order, cross-file
transitions included). Add `--preflight` to capacity bench to schedule
full forecasts by score after the existing prefix experiments. The two
midpoints wait for the bracket. Results return to canonical audit order.
No plan is discarded. Standalone preflight requires no seed or signals.

For the exact task of reproducing the 256 by 256 adjacent byte count
matrix C, rank(C) is the minimum inner dimension in C=UV over rationals.
It also lower bounds state dimension for linear weighted automata computing
substring counts, since C is a Hankel submatrix. With a shared affine
bias use rank(C-C[0]) by subtracting the reference row. Modular elimination
gives a lower bound and maximum matching on nonzero entries gives an
upper bound by determinant expansion. Small gaps with ceiling at most 96
use rational elimination. The memory column counts bits to index distinct
rows. Hinges count nonzero vector second differences, one necessary knot
each for a scalar integer-knot ReLU spline with affine skip. Byte order
matters. The low-nibble comparison saturated at 16/15/4/14 on every file.

| File | Linear | Affine | Bits | Hinges |
|---|---:|---:|---:|---:|
| bib |78|78|7|95|
| book1 |81|81|7|94|
| book2 |96|96|7|101|
| geo |128|128|8|254|
| news |98|98|7|103|
| obj1 |256|255|8|254|
| obj2 |256|255|8|254|
| paper1 |91|91|7|101|
| paper2 |88|88|7|100|
| pic |123|123|8|216|
| progc |91|91|7|100|
| progl |82|82|7|97|
| progp |86|86|7|101|
| trans |97|97|7|110|
| Combined |256|255|8|254|

Preflight.lean proves conditional rank budgets, a one-coordinate obstruction,
bias cancellation, state cardinality, hinge and knot conditions, and strict
byte-floor exclusion. Python computes the matrices and scores outside Lean.
Exact counts differ from approximate bit probabilities. The recurrent
optimizer can also access external tables. All nine plans remain possible,
widths 32 through 256. Historical standings for Parsons (561481), Immediata
(513986) and Szewczyk (511909) witness upper bounds only under matching
contest rules. No architecture or per-file bound follows from their sizes.

The heuristic sums marginal activation entropies of frozen binary projections
of sampled byte pairs, with a second bank for ASCII letters, scaled by
readout fraction and divided by the Euclidean norm of the two widths.
This surrogate ignores correlations and training dynamics. Against results.json
it ranked upper (96, 569283 bytes) fifth of nine and put wide (256,
569657 bytes) first. A top-one cutoff would have lost 374 bytes.

### Multiscale Hankel diagnostics

The preflight JSON includes hankel_profile for the same bytes as the other
diagnostics (including file joins for Calgary). For depths d = 1 through 4,
project each byte to its low bit. Count every overlapping 2d-bit word once
per occurrence, indexing rows by its first d bits and columns by its last d.
Each block is a minor of the occurrence-count Hankel matrix. Its rational
rank lower-bounds the dimension of an exact linear realization of that
count function. Blocks at different depths need not be nested.

Split rows by oldest bit. The two ranks minus stacked rank give the
intersection dimension of their row spaces. Separately, project away the
largest remaining row direction repeatedly using exact fractions.
greedy_99_dimensions is the first step leaving at most 1% of original
squared Frobenius energy (zero for empty blocks). Only the displayed ratios
are rounded. This is a feasible matrix approximation, not optimal SVD,
a sequential realization, a log-loss bound or a nonlinear width requirement.
Raw counts can be dominated by common words. Scheduling stays unchanged.

On the SHA-checked Calgary concatenation the ranks were 2,4,8,16 with
zero intersection at each depth. Greedy dimensions were 1,2,2,2.
At depth four individual files ranged from 1 (pic) to 10 (trans).
Lean checks the conditional dimension budget, first threshold crossing and
strict model/stream cost comparison. Python computes the matrix statistics.
Only measured total bytes can promote a candidate.

### Full Calgary neural residual replay

Run from the repository root with Python 3.11+ and g++ on little-endian x86-64.
BENCH is the private four_heads benchmark directory from PR #204 with
incumbent/fork.h and {incumbent,shared4096,shared22000}/forecast. Forecast
hashes and the implied-decision header are pinned. No training is needed.

    python -m research.shortest_x86.capacity.residual BENCH > /tmp/residual.json
    diff research/shortest_x86/capacity/residual.json /tmp/residual.json

The 14-file solid benchmark has 18,022,496 main decisions including 8,064
implied bits. GEO, side data and other fixed costs stay in the total.
The analysis concatenates coded decisions in decoder order, across group
boundaries. For each word w of 2d preceding MAP mistakes, sum the next
signed innovation 65536*y-(2*p+1) over matching histories. Split w in half
to index a Hankel block. Drop incomplete windows. The greedy calculation
uses exact fractions before rounding remaining energy to ppm. These sums
weight frequent histories heavily and include noise.

| Model | Greedy 99% dimensions at d=1,2,3,4 | Main | Packed | Total |
|---|---|---:|---:|---:|
| Recall | 1,2,4,5 | 493023 | 14781 | 569173 |
| Four 512-unit heads, vocabulary 4096 | 2,2,3,5 | 493532 | 14986 | 569887 |
| Four 512-unit heads, vocabulary 22000 | 1,2,3,6 | 493560 | 14951 | 569880 |

All blocks have full exact rank. To test usefulness without giving the
decoder future information, replay a separate adaptive calibration table
indexed by those mistake histories. Start with zero state and zero-padded
history. Adjust p by trunc(s/rate) times min(p,32767-p) divided toward zero
by 256. After decoding, accumulate the corrected innovation, saturating at
±128 times rate. Only coded bits update the table. The original neural
forecast remains fixed. This tests use of the contexts, not a trained
low-rank layer. The table requires 4 to 1024 bytes of working memory.

corrected_main is depth-major (0 through 4, hence 1 to 256 cells), then
rate-major in RATES order. All 90 streams round-tripped against the traces.
Five tied and 85 grew. A strict win requires net reader/metadata change at
most -1 byte even at the best setting. Baseline totals include 61369 fixed
bytes and the measured packed reader. No corrected ELF was built. The
certificate assumes nonnegative incremental overhead relative to each
reader. It proves the price comparison over recorded values, not trace
provenance, numerical ranks, or optimal neural width.

### Predicting whether an activation split pays

Activation.lean uses two decoder-visible activation bins within a fixed
history. Rows are bins and columns are two correction choices. Each entry
is a predicted total charge on the same target horizon for that bin and
choice, in common integer units. Freeze the split before evaluating it.
Order the choices so the proposed policy uses the diagonal. Include the
unchanged forecast as a comparator or check it separately.

The split saves at most the smaller of the two local advantages against
the better pooled choice. For a guaranteed strict improvement under the
forecast assumptions, require that smaller advantage to exceed all extra
costs plus twice the per-entry error radius. For example, with 24 bits of
advantage in each bin and four bits of uncertainty per entry, one extra
byte passes and two tie the conservative threshold. This is synthetic.
Charge routing, reader, parameters, metadata and any differential coder
slack. Use a positive ticks-per-byte conversion. Reverse the columns to
test the other orientation.

For larger menus, reject compares even the sum of hindsight cell minima
against the incumbent. Supply valid lower bounds for every allowed choice,
a lower bound on overhead and a bound on coder shortfall. For positive
evidence use a fixed causal policy, upper charges and upper overhead
instead. These comparisons assume each cell's bounds remain valid across
routing choices, including any downstream feedback. Pilot estimates alone
are heuristic unless the error bounds are justified. The cached four-byte
forecast rows contain no hidden activations. No activation-specific Calgary
saving or certified pruning follows from them.

### Which architectures can be excluded before training?

Calgary preflight verifies the corpus and exposes architecture_bounds.
The x86 bench --preflight path uses its online list before the width
sweep. All nine current plans survive, so bracket dependencies and the
36-layout native audit remain unchanged. No training savings are claimed.

Preflight.Network proves invariant preservation under recurrent steps,
equal future outputs under an output-preserving stable relation, a
conditional Hankel block width bound for exact linear factorizations,
integer error propagation with rational gain and rounding noise, and a
break-even exclusion from a stream savings upper bound. The gated block
selects histories by the activation bin at the prefix boundary. A valid
state must include adaptive weights. Applying these results to hidden
activations still requires model-specific invariants and coding bounds.
The byte-count task has rank 256 on Calgary. Eight single-width interfaces
cannot reproduce it exactly. This diagnostic never removes a nonlinear,
approximate or multi-source predictor.

A separate deployment grid considers each FIFO plan with 0/1/2/3 literal
bits per recurrent and lexical table entry independently. Zero denotes no
stored table. These are analytical layout alternatives, not new encoders.
The floor is 61369 fixed bytes plus the rounded-up joint fields for
131584 times state width and 28673 times word width entries. It allows a
free remaining reader and stream. It applies only when the fields are
mandatory, additional and uncompressed. No RAM charge, compressed weights,
sparse subsets or regenerable parameters are implied.

| Witness | Bytes | Strictly dominated layouts of 144 |
|---|---:|---:|
| Archived capacity upper, native receipt in results.json | 569283 | 117 |
| Jordan Parsons | 561481 | 117 |
| Nunziante Immediata | 513986 | 119 |
| Kamila Szewczyk | 511909 | 119 |

Only the local witness drives eligibility. The historical sizes are
conditional on comparable rules and feasibility. For the local target,
every literal recurrent snapshot loses even at one bit per entry.
Nine online and 18 lexical-only variants survive the floor. Eligibility
does not prove profitability. The capacity audit checks the ordered
excluded costs against Lean for all four thresholds. Ties survive.

### How much can a decoder learn online?

On a fixed causal input mechanism and fixed initial state, t decoded binary
observations can lead to at most 2^min(t,m) distinct m-bit checkpoints.
Include every piece of memory needed for subsequent predictions. This
bounds retained information in bits, not cumulative coding gain. A learned
fact can improve many predictions. No stochastic source model is assumed.

The second bound measures cumulative changes in Q24 coding charges.
Compare the teacher (zero final odds correction, q = 8*p+4) with a
learner on the same coded outcomes. Even allowing perfect hindsight, a
learner changing at most k outputs can save at most

    k*t + sum(max(0, reference_charge - best_possible_charge - t))

for any nonnegative price t. This follows by charging at most t plus the
excess for each changed decision. The private measurement uses the best
charge across the whole 15-bit output alphabet, sorts the potential gains
and chooses a marginal price. The arithmetic envelope converts the lower
charge to a stream floor. Q24 differences are charge differences, not
measured changes in executable size or Shannon mutual information.

Calgary preflight reads acquisition.json. Bench --preflight regenerates
it from the pinned signals before any training, checking the same implied
obj2 decisions. The public Lean audit checks the numerical inequalities
on the supplied summaries. Trace provenance and histogram construction
are external to the proof. The teacher floor is 500437 main bytes for
18014432 coded decisions. With 61369 fixed bytes and free reader this
does not exclude the teacher against 569283. With at least 14415 packed
bytes, 5306 changed probabilities are necessary even to tie. That reader
floor is conditional, not universal. With a free reader the conditional
Parsons, Immediata and Szewczyk targets require 197, 64773 and 68743
changes respectively within this FIFO layout.

For a variant of an archived forecast, one binary probability change
can save at most 16 bits (smallest odd numerator 1 over 65536).
The JSON reports the largest change budget still strictly dominated,
assuming at least the archived minimum packed size and identical fixed
sections, decision sequence and arithmetic contract. Null means no cut.
A weight update or activation change can affect arbitrarily many future
outputs. No unrestricted width is removed. Do not reuse archived bounds
for another forecast without establishing the change and overhead limits.

### How fast can a learner change the next forecast?

Calgary preflight and bench --preflight expose prediction_velocity under
architecture_bounds. Run the separate prefix measurement with

    python -m research.shortest_x86.capacity.velocity SIGNALS

Compare its JSON with velocity.json. Each plan runs on 16384 pinned
decisions. After each forecast, repeat its final readout with the same
features and the mixer rows and hidden corrections from just before the
previous update. Check the unmodified recomputation against the real Q15
output every time. This isolates one update, holding recurrence, PPM,
retrieval, vocabulary and row selection fixed. It does not simulate a
second training trajectory. First is one-based. Peak and total are absolute
Q15 displacements, not saved bits. The probe is diagnostic only.

All nine changed on decision two. The recurrent vector refreshes after
each byte, so its first new state can affect decision nine. Grow can
expand only at a byte boundary after at least 65536 misses. The mixer
still learns per bit. Different input contexts can cause rapid changes
even without learning. A bound on weight updates alone is insufficient.

For conditional pruning, consider a modification identical to an archived
forecast until the last 65 coded decisions, with zero initial correction.
At most 64 outputs then change. Keep the same decision sequence and fixed
costs, with packed size at least that plan's archived minimum. For a
bounded displacement d from the reference, scan the full monotone Q24
charge table for the largest reduction over distance d. Complementing for
a zero outcome preserves distance. The public audit checks the resulting
strict byte thresholds in Lean. The charge table and measurements are
computed outside Lean.

| Allowed Q15 displacement | Excluded variants |
|---|---|
| 32767 (unrestricted magnitude) | Base, Wide, Split, Grow, Routed |
| 256 | Also Lower |
| 16 | Also Quad |
| 1 | Also Double |

For the separate ramp scenario, bound the increase in absolute displacement
by r Q15 units per coded decision. At step t use min(32767,t*r), rounded
up to a tabulated distance. With rates 1 or 4, Lower also loses relative
to the unrestricted magnitude case. Rates 16 and 512 keep the same five
exclusions. These are conditional families, not claims that measured
prefix peaks bound future updates. The online plans train from the start
and remain in the full search. The comparator is the 569283-byte capacity
winner. Ties survive.

### Learning efficiency per adjustment

Run the manual replay with the private pinned input. The public audit uses
the aggregate record and requires no private data.

    python -m research.shortest_x86.capacity.efficiency SIGNALS > /tmp/efficiency.json
    diff research/shortest_x86/capacity/efficiency.json /tmp/efficiency.json

For each actual prediction p, q is the prediction with the preceding
mixer-row and hidden-correction writes undone, using the same current
features. Pre-update copies cover repeated row addresses. Recompute p
independently as a check. Always learn from the actual trajectory. This
isolates the immediate effect on the next decision. It does not remove
recurrent, lexical or PPM learning, nor estimate long-run retraining.
The initial forecast has no preceding write and counts as unchanged.

The replay checks the full forecast SHA-256, prefix measurement, actual
Q24 charge and exact main size against the capacity archive. It scores
18,014,432 coded bits per plan across both groups, including cross-file
transitions. Implied decisions update history and incur no coding charge.
GEO and the side streams do not use this mixer. Encode and decode both
streams against the paired forecasts. These are arithmetic replays, not
standalone executables or new contest entries.

An improvement increases the probability assigned to the realized bit.
A fix crosses the MAP threshold from incorrect to correct. Harm and new
errors are their reverses. Most probability changes do not flip the MAP
prediction. The denominator for bits_per_change is improved plus harmed,
excluding unchanged probabilities. Net gain is gross saved minus gross
lost in Q24 bits (divide by 2^24 for bits). Actual byte differences also
reflect arithmetic rounding and termination. Positive means the normal
update wins against the delayed mixer.

The optimizer reports update_efficiency in Calgary preflight and capacity
audit. The selective floor gives every decision the cheaper of p and q
with hindsight for free. It is 61369 plus minimum archived packed cost
plus the rounded-up Q24 charge after removing all harms. Exclusion is
strict against the 569283-byte capacity incumbent and applies only to
selectors preserving both trajectories, decision order and at least that
non-stream overhead. A different learning rule or a smaller reader needs
new evidence. Lean proves the accounting and exclusion implications.
C++ measures paired outcomes and Python binds the arithmetic to the
public records. Only aggregate counts, charges, sizes and hashes are kept.

| Plan | Improved | Harmed | Fixed | Broken | Microbits per change | Main bytes saved | Selector floor |
|---|---:|---:|---:|---:|---:|---:|---:|
| Base | 1842002 | 955392 | 138 | 156 | 4.195 | 1 | 569392 |
| Double | 1840374 | 955901 | 185 | 174 | 4.120 | 2 | 569256 |
| Quad | 1843040 | 957779 | 173 | 189 | 4.460 | 1 | 569275 |
| Wide | 1846957 | 959571 | 176 | 171 | 4.665 | 2 | 569603 |
| Split | 1840811 | 954167 | 159 | 181 | 4.333 | 2 | 569392 |
| Grow | 1841037 | 955908 | 149 | 153 | 4.277 | 2 | 569496 |
| Routed | 2016369 | 1051600 | 305 | 306 | 3.895 | 1 | 569640 |
| Lower | 1840927 | 956180 | 183 | 180 | 4.210 | 2 | 569326 |
| Upper | 1841883 | 955961 | 172 | 172 | 4.318 | 2 | 569230 |

Only Double, Quad and Upper have floors at or below 569283. Their extra
byte budgets to tie are 27, 8 and 53 respectively, assuming perfect
selection. A strict win requires at least one more byte of savings.
