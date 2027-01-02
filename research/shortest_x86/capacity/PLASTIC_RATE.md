# Per-expert learning on book1

Use GCC 14.2, Linux x86-64 and Lean 4.19. From the repository root run

```sh
python -m research.shortest_x86.capacity.plastic_rate /tmp/cal/book1 --jobs 5 --output /tmp/book.run > /tmp/results.json
python -m unittest research.shortest_x86.capacity.test_plastic_rate
```

The serial entry is standalone.py --plastic-rate INPUT OUTPUT. Keep images local.
Five workers are optional. Lower the job count for lower peak memory.

## Experiment

Use the 72-slot, width-30 reader with two private banks and 64 active lanes.
Slot 47 still computes in isolation, leaving 63 votes. The denominator,
routing, steering, initialization and early update schedule match the
control. Only completed bytes count toward the 32768-miss switch.

Each unmasked physical slot independently scores three possible multipliers
for its preceding output update at the same binary tree node. Store the
unit-rate vector v, including the steered residual and context weighting,
and the applied multiplier a. On the next visit, h is the current hidden
vector and z includes the prior. Re-evaluate the reader's sigmoid at

`z + (r - a) dot(v,h)` for r in {0,1,2}.

The dot product measures how the previous residual-weighted direction
projects onto the current state. At first use all candidates coincide.
This local comparison holds recurrence and other slots fixed. It does
not undo their intervening learning. Floating-point order can affect ties.
Full independent encodes evaluate downstream consequences.

* Mode 1 accumulates squared error of the candidate probability.
* Mode 2 replaces just that vote in the ensemble mean and accumulates
  squared error of the resulting mean.
* After 256 or 2048 active byte visits, prefer the lowest accumulated
  score, breaking ties in order 1, 2, 0. Reset scores and use the result
  on the following visits. Floor 1 excludes pauses. Floor 0 allows them.
* A zero multiplier freezes both the output and context-row updates.
  Recurrence, probability scoring, hypothetical directions and the visit
  clock continue, allowing a restart. Inactive private slots retain state.
* The controller uses completed observations only. No rates, decisions,
  validation data or traces accompany the packet.

Plan fields are mode, visit period, minimum multiplier and masked slot.
The all-zero policy prefix selects the original reader. Each slot's four
activity counters are stops, restarts, decisions to double and paused byte
visits. Encoder-only comparison fields sum the doubled central slope and
curvature and report total excess squared loss of the applied and normal
rates over each block's best allowed action. These are fixed-state local
diagnostics, not bits. They exclude partial blocks. The four loss bins
use actual quantized coding probabilities.

## Lean scope

PlasticRate.lean proves the gradient inner-product identity, finite-difference
derivatives, flat and local-optimum tests, the distinction between individual
and ensemble scores, optimal selection over the allowed actions, pause and
restart criteria, a next-block regret bound under bounded score drift, and
a conditional limit on squared-loss savings. If each action changes by at
most d between two blocks, the previous unrestricted minimizer costs at most
2d above the new optimum on the same probe trace. No such drift limit is
assumed for pruning. These are discrete, fixed-grid arguments. The C++
implementation, its floating-point probes and the measurements are empirical.

The generated proof checks the exact grid, price coverage and the minimum of
the 27 reported static ELF lengths. It does not establish a global optimum
over architectures, learning policies or untested rates.

## Results on book1

The input was recovered from recorded true bits and whitespace data and
checked against the 768,771-byte book1 SHA-256 before use. All nine
smallest-per-policy images reproduced those bytes in an empty directory
with empty environment and null stdin. The control reproduces the prior
masked reader SHA-256. All policies switched after byte 33,207.

| Score | Visits | Pause | Stream B | Reader B | Total B | Delta B | Stops | Restarts | Encode s | Decode s |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Control | – | no | 237527 | 2168 | 239695 | 0 | 0 | 0 | 287.807 | 428.388 |
| Individual | 256 | yes | 237886 | 2776 | 240662 | 967 | 43159 | 43105 | 397.228 | 606.766 |
| Individual | 256 | no | 237397 | 2744 | 240141 | 446 | 0 | 0 | 587.029 | 839.229 |
| Individual | 2048 | yes | 237677 | 2776 | 240453 | 758 | 4525 | 4486 | 337.781 | 444.096 |
| Individual | 2048 | no | 237452 | 2744 | 240196 | 501 | 0 | 0 | 321.395 | 540.004 |
| Ensemble | 256 | yes | 238229 | 2808 | 241037 | 1342 | 45822 | 45768 | 222.976 | 731.702 |
| Ensemble | 256 | no | 237425 | 2776 | 240201 | 506 | 0 | 0 | 183.05 | 325.431 |
| Ensemble | 2048 | yes | 238143 | 2808 | 240951 | 1256 | 5865 | 5814 | 174.619 | 715.303 |
| Ensemble | 2048 | no | 237404 | 2776 | 240180 | 485 | 0 | 0 | 177.545 | 483.718 |

The smallest adaptive image saves 130 stream bytes and adds 576 reader
bytes. It requires a further 447 bytes of savings to win outright. Pausing
increases total size in all four matched pairs. The second ELF load segment
(model and output buffer) grows from 290,299,075 to 292,586,083 bytes.
The static file sizes include headers, code, padding and packet termination.
No side file or external model is required. Timings are concurrent wall
seconds under variable load, excluding compilation and proof checking.
The JSON records all build lengths and per-slot counters.

## Fractional rates

Run the full 13-policy search with standalone.py --fractional-rate INPUT OUTPUT
or add --fractional to the module command above. The original --plastic-rate
search remains available. Mode 3 uses individual squared error and plan
fields [3, period, k, 47]. Its three probes are k/4, 1 and 2. Each slot
chooses independently. Using one reduced option at a time keeps three
scores and the previous tie priority. The low index now represents a
positive step. The same multiplier scales both trainable updates.
The 256-visit window was the strongest original individual rate-only window.
The 2048-visit half-step tests sensitivity to window length.

The fractional_activity entries count reduced decisions, returns to at
least normal, doubled decisions and completed reduced blocks. Consecutive reduced
decisions count separately. The last decision can have zero subsequent
visits. Partial blocks are excluded from the fourth counter. The comparison span is the summed double-minus-reduced loss.
The Lean secant comparison accounts for unequal distances between rates.
The proof about adding a choice holds for the same observed score triple.
Changing the weights changes future probe data.

The combined certificate reuses the nine previously verified book1 rows
from plastic-rate-book1.json. Append the four rows from fractional-book1.json
in order. The selected index refers to that concatenation. The test rebuilds
the Lean certificate for all 39 sizes. These timings are separate runs
under variable contention.

| Low multiplier | Window | Stream B | Reader B | Total B | Delta vs control B | Encode s | Decode s |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.25 | 256 | 237572 | 2808 | 240380 | +685 | 267.630 | 324.438 |
| 0.50 | 256 | 237467 | 2792 | 240259 | +564 | 135.905 | 224.144 |
| 0.75 | 256 | 237380 | 2808 | 240188 | +493 | 108.262 | 278.143 |
| 0.50 | 2048 | 237485 | 2792 | 240277 | +582 | 229.633 | 430.772 |

All four selected ELF readers recovered book1 exactly with no external
data. Each reserves 292,586,083 bytes in its second load segment. The
three-quarter option saves 17 stream bytes over the 256-visit 1×/2×
policy and costs 64 additional reader bytes. The fixed control still wins.

## Bounded quadratic learning rates

Run standalone.py --quadratic-rate INPUT OUTPUT or add --quadratic to the
module command. This includes the original nine policies, four fractional
policies and four quadratic policies. The latter use plans [mode,256,k,47]
where mode 4 scores the expert and mode 5 scores the 63-vote mean with that
expert's probability replaced. Radius h is k/4 for k in {1,2}. Each
expert keeps the three previous-step probes described above. No extra
trained model, rate trace or lookup table is transmitted.

Let L, M, R be accumulated squared losses at 1-h, 1 and 1+h.
For a normalized offset x in [-1,1] the fitted loss times two is

    (L + R - 2M) x² + (R - L) x + 2M.

After each 256 active bytes, set the next multiplier to 1+h*x. For
positive curvature take x=(L-R)/(2*(L+R-2M)), clipped to [-1,1].
The reader compares against the endpoints before dividing. For other
curvatures choose the lower-loss endpoint, preferring the left on a
concave tie and the center if all three losses match. The recurrence,
guide phase, counters, isolated slot and both weight updates follow the
same conventions as the fractional reader. No future byte enters the fit.

QuadraticRate.lean checks the following statements in exact scaled arithmetic.

1. The three observations uniquely determine the quadratic.
2. Nonnegative curvature gives the tangent lower bound.
3. The clipped vertex is optimal on its cleared-denominator grid.
   Nonpositive curvature admits an optimal endpoint, including flat ties.
4. If the two absolute third differences on the five-point grid are bounded
   by m, the two intervening midpoint errors are at most m/2. This is a
   discrete smoothness assumption on the objective being interpolated.
5. With certified uniform approximation errors, a separated outer lower
   bound permits contraction and a better outside probe warrants expansion.
6. The cross term from the other votes changes the local loss comparison.
7. A stream upper bound plus its reader must beat the incumbent in bytes
   to certify an improvement using that bound.

The implementation compares two fixed radii by complete replay. It does
not assume the smoothness or forecast bounds for pruning. A fitted
minimum on completed observations gives no guarantee on future log loss.
The whole-file fit to previously measured streams at 0.5, 0.75 and 1
uses a different objective and does not initialize the experts.

The four quadratic_activity counters per physical slot count lower endpoint,
upper endpoint, center and other interior decisions. The comparison fields
record completed blocks, strictly positive curvatures, sum of selected rates
and summed slope and curvature numerators. Timing excludes compilation.
The test concatenates the two prior reports and quadratic-book1.json in
that order and checks the selected index against the combined list.

| Scoring | Radius | Convex fits | Endpoint decisions | Stream B | Reader B | Total B | Delta B | Encode s | Decode s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Individual | 0.25 | 71.4% | 95.5% | 237575 | 2952 | 240527 | +832 | 160.661 | 579.316 |
| Individual | 0.50 | 74.5% | 92.6% | 237590 | 2936 | 240526 | +831 | 184.318 | 616.975 |
| Ensemble | 0.25 | 46.8% | 92.2% | 237585 | 2968 | 240553 | +858 | 232.857 | 681.602 |
| Ensemble | 0.50 | 47.0% | 94.6% | 237695 | 2968 | 240663 | +968 | 192.084 | 591.618 |

Each new policy completed 180,991 decisions. For the smallest quadratic
image, 167,651 were endpoint decisions. At least 121,500 convex fits
therefore landed at an endpoint. Positive curvature alone provides
little assurance that the vertex lies inside the probe interval.

All four minimum-size readers recovered the same 768,771 bytes with empty
cwd, empty environment and null stdin. Their writable segments each reserve
292,586,083 bytes, the same as the earlier adaptive readers. The best
quadratic image adds 63 stream bytes and 768 reader bytes over the control.
The combined 51-build certificate keeps the 239,695-byte control. The
first 39 measurements are reused from the prior verified runs. The new
17-policy CLI smoke test reproduced the original 13 tiny-input images by hash.

## Moving windows in Lean

QuadraticRate.Moving specifies the optional moving controller below. The quadratic controller
above keeps its center fixed. The new transition uses the same three
scores, each in integer loss units. Let e be a nonnegative uniform bound
on each score's deviation from the corresponding next-block loss. The
compose theorem allows adding probe approximation error and temporal
drift. Write A = L + R - 2M and B = R - L.

* Hold unless A > 4e. This certifies positive next-block fitted curvature.
* Move right if B + 2A < -8e, or left if B - 2A > 8e. The next fitted
  vertex is beyond the respective endpoint, and that endpoint strictly
  improves next-block loss over the old center under the bound.
* On a move, translate by one radius. Double the radius if the new
  symmetric interval fits. Otherwise try the old radius and hold if
  necessary. Expansion contains the whole old interval.
* Halve the radius, rounding up, if |B| + 4e ≤ A. The next fitted vertex
  is inside the middle half. All other cases hold.

The derivative coefficients at the right endpoint are (1,-4,3) and at
the left they are (-3,4,-1). Their absolute sums give the 8e threshold.
The corresponding half-radius coefficients have absolute sums of four.
The invariant holds unconditionally for every finite sequence starting
from a valid window. Every probe stays between one fixed-point tick and
the cap. The examples theorem checks seven transitions.

For comparable integer losses, budget proves that the number of center
changes plus final loss is bounded by initial loss plus the accumulated
upper bounds on loss increases at each incumbent. Each accepted change
saves at least one tick under the accuracy hypothesis. This limits
oscillation for bounded total drift. It does not ensure convergence to
the global minimum. For interacting experts, simultaneous changes by
other experts must be covered by the error bound. Establishing a usable
bound prospectively and measuring decoder costs remain open.

## Prospective uncertainty

Moving.Prospective works with three integer losses on matching left,
center and right probes. Adding the same constant to all three scores
does not change a decision. For changes dL, dM and dR, the exact smallest
integer allowance after removing one common shift is

    D = ceil((max(dL,dM,dR) - min(dL,dM,dR)) / 2).

The shift is a proof witness. The controller does not need the next
block to make a decision. If D is covered by the previously chosen
allowance, coveredMove proves that holding or strictly improving the
center are the only outcomes under the supplied loss function.

* Range only. With scores in [0,B], D can reach B and the B allowance
  always holds the center. B is a uniform worst case across triples.
* Conditional forecast. Given aligned previous and current triples p
  and s, set e = min(B, D(p,s) + A + P). A bounds the next triple's
  deviation from the extrapolation 2s-p, measured using D. P bounds
  proxy error in the same units. These must be justified in advance.
  After a window change, obtain matching observations again or fall
  back. Historical maxima alone cannot certify these future bounds.
* Online calibration. Start at zero, use the current threshold, then
  add nine ticks when D exceeds it or subtract one down to zero otherwise.
  For N completed decisions with score cap B, ten times the count of
  non-improving center changes is at most N+B+8. The potential proof
  holds for every prefix and assumes no distribution or independence.
  This illustrative 9:1 choice counts all decisions, including holds.
  It gives no conditional success probability for a particular move.
  The finite correction can dominate for large B or short sequences.

Calibration needs feedback for the original three rates before the
next threshold update. When only local surrogate scores are available,
the guarantee concerns those scores. It cannot certify actual downstream
coding savings. The optional moving reader below implements the online rule.

## Paired moving-window benchmark

Use standalone.py --moving-rate INPUT OUTPUT or the module command
with --moving. This adds six policies to the previous 17. The runner
checks a combined Lean minimum over 69 complete static ELF lengths. The
committed measurement appends moving-book1.json to the three previous
reports in the order of its base list. The selected index is global.

Each physical expert starts at 1× and a radius of k/4, with the same
guide, isolated slot, routing, state, quantized arithmetic coder and
individual squared-loss probes as the earlier controller. Rates are
integer sixteenths bounded by 1 and 48 ticks. Every pair consists of
two consecutive 256-active-byte blocks for that slot.

1. Round the three accumulated losses to integer ticks. Apply the
   Moving.step rule above and immediately deploy the new center.
2. Keep probing the original grid for another block. Compare these
   scores with the previous three after removing their common shift.
   Update the allowance and install the new grid for the next pair.

The fixed-allowance controls always use zero. Modes 6 and 7 use 16
ticks per unit of squared loss. After observing very few center changes
we added modes 8 and 9 with 1024 ticks per unit at radius 0.50. Odd
modes calibrate with the +9/-1 rule. All use individual scores.
The finite bound with the full score cap is loose for short per-expert
histories. Measurements here concern the local surrogate. Changed
learning trajectories are assessed by full independent encodes.

The four moving_activity entries per slot count downward and upward
center changes, expansions and contractions. The aggregate comparison
counts completed pairs, uncertainty misses, and moves where the deployed
endpoint tied or lost to the old center on the feedback block. It also
sums pre-decision allowances and deployed center ticks. Unfinished pairs
can affect coding but do not contribute to those diagnostics. All
diagnostics are encoder-only. No controller metadata is transmitted.

| Mode | Initial radius | Calibration | Moves | Misses | Stream B | Reader B | Total B | Delta B | Encode s | Decode s |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 6 | 0.25 | Off | 0 | 25425 | 237527 | 3144 | 240671 | +976 | 270.796 | 660.605 |
| 6 | 0.50 | Off | 6 | 26084 | 237546 | 3144 | 240690 | +995 | 209.984 | 550.914 |
| 7 | 0.25 | On | 0 | 7232 | 237527 | 3224 | 240751 | +1056 | 264.369 | 767.305 |
| 7 | 0.50 | On | 10 | 7401 | 237563 | 3224 | 240787 | +1092 | 387.178 | 500.367 |
| 8 | 0.50 | Off | 8526 | 90451 | 237291 | 3160 | 240451 | +756 | 556.683 | 373.384 |
| 9 | 0.50 | On | 24 | 10204 | 237493 | 3224 | 240717 | +1022 | 264.908 | 400.012 |

Each policy completed 90,460 pairs and recovered all 768,771 bytes in
isolation. Each writable segment reserves 292,588,387 bytes, up 2,304
from the static quadratic policies. Wall times under concurrent load
exclude compilation and proof checking. File sizes include the full
reader and all packet overhead. The original 51 builds are reused.

At fine precision, calibration cut misses but changed centers for
only 24 of 71 voting slots across the banks. Of 24 moves, 19 failed
to improve the local feedback score. With zero allowance all 71 moved,
and 4,217 of 8,526 moves failed to improve. The mean selected multiplier
across pairs was 1.159 with calibration and 1.559 without. The respective
streams saved 34 and 236 bytes over fixed 1×. A higher constant rate
could explain part of this gain. No attribution to adaptation alone
is warranted. The 239,695-byte fixed control remains the size winner.
