# What the Calgary champions contribute to MinArc

This opt-in x86-64 experiment separates a published target, a recognized
package, a mechanism adapted into the search, and an executable whose
output has actually been checked. Only built MinArc images participate
in the size certificate. A public entry does not become a MinArc decoder
by being listed here.

## Evidence by author

[standings.tsv](standings.tsv) records all 29 rows on the
[challenge board](https://mattmahoney.net/dc/calgary.html) through
December 28, 2026. [Original history](https://www.mailcom.com/challenge/)
also mentions 619922 and 614738 during 2004. They are intermediate
milestones outside this table. Retain the board's 589863 and 537172
despite 589862 in the older narrative and 537152 in the linked filename
and Epstein's notes. An outer download can differ in size from the entry.

| Author | Evidence and use |
|---|---|
| Malcolm Taylor | 759881. A solid-stream target. No linked decoder on the board. |
| Maxim Smirnov | 692154 and 680558. Two sequential targets. The historical separate-file challenge had different totals. |
| Serge Voskoboynikov | 653720. The merged contest baseline. No verified algorithm attributed here. |
| Matt Mahoney | 645667. [Mahoney](https://mattmahoney.net/dc/paq.html) identifies PAQC as a PAQ6 derivative with five compressed files and a source reader. Count the decoder and its packaging jointly. The original decoder was not replayed here. |
| Alexander Rhatushnyak | Six targets. HA plus separately packed source, then PAQAR lineage. Prior [joint experiments](../pasqda/joint.py) showed the May 2006 reader could save 1056 bytes without touching the payload. The 2010 [recursive reader](../recursive.json) underlies the present family. |
| Przemysław Skibiński | 603416. The [PAsQDa comparison](../historical.json) distinguishes the submitted cost from a standalone ELF. Previous joint routing and calibration experiments remain available. |
| Clinton Mills | 574266. The record lengths, predictor orders and decay classes in [composition.h](../composition.h) supply the starting idea for schedule search. |
| Kamila Szewczyk | Seven entries. The first two document LSTM and targeted PPM. [Post 10](https://encode.su/threads/4634-Calgary-challenge) on December 21 describes annealing, regularized fits, symbol prediction and online pixel learning. Test these as hypotheses for that period. The 511909 [replay](../../../proofs/CHAMPION_BUDGET.md) and [splice](../../../proofs/SPLICE.md) are prior evidence. We did not recover its private settings. |
| Jordan Parsons | 561481. Check the [source importer](../inclusion.py) and dual-timescale change detector below. |
| Nunziante Immediata | Six entries. The 544546 [binary split](../rivals.json) is known. Later source packages are listed with archive URLs. No model attribution based on elapsed time, filename or ranking. |
| Andrew Epstein | Two entries. [Public source](https://github.com/Eppie/calgary-corpus-challenge) permits direct ablation of the seismic predictor. The new lexical and retrieval variants are small independent approximations. |

The registry matches ten raw packages by SHA-256 using archived evidence.
It cannot classify other inputs by length alone. This run matched local
Parsons 561481, Szewczyk 548447 and Immediata 544546 packages. A match
establishes identity only. Later unavailable binaries remain targets.

## Where the gap is

Freeze the PR 99 comparison at 571239. Its physical streams occupy
556926 bytes, including 18249 stored picture bytes. Packed material and
loader occupy 14313, including seismic headers. Against three known
data-file boundaries the differences are as follows.

| Entry | Data | Data difference | Remaining difference | Total difference |
|---|---:|---:|---:|---:|
| Parsons 561481 | 547670 | 9256 | 502 | 9758 |
| Epstein 529104 | 519064 | 37862 | 4273 | 42135 |
| Szewczyk 511909 | 498866 | 58060 | 1270 | 59330 |

This is accounting only. Source packaging, included headers, routing
and transformed alphabets differ. File boundaries do not assign blame
to a predictor. Epstein's 519123 stored block includes 59 bytes beyond
the raw data. Parsons uses five streams plus a 131-byte header.

## What was actually measured

**Epstein.** [geo.py](geo.py) verifies the external source and manifest
before compiling only the seismic definition with a new interval coder.
All 24350 samples and 5000 raw header bytes round-trip in each retained
case. With all five predictors, samples use 37205 bytes. Freezing the
weights costs 299 bytes. Removing the order 36, 7, 80 or 20 component
individually costs 49, 61, 100 or 42 bytes. The largest impact among
these four comes from the long filter. The order-two component supplies
tail mass. Removing it produced an anomalous 337841-byte exploratory
run. Exclude it from the checked grid because numerical validity is
unestablished. A separate sanitizer replay caught a NaN-to-integer conversion after the removal. The reference coder and raw headers are not an ELF price.
The 30248-byte instrumented test harness is not a deployable reader.

**Parsons.** Source inspection identifies a fast average of byte log
loss with step 1/32 and a slow one with step 1/512. After a 4096-byte
cooldown a difference above 1.85 triggers adaptation, including decay
of counters and shorter recurrent training history. The byte loss then
sets a new regime via the fast average. [change.json](change.json)
replays that detector on the PR 99 forecasts, resetting at each file.
121 triggers include 39 in lane 4 and 32 in lane 11. This tests transfer
of the detector alone. The submitted model enables it only on selected
profiles. Neither these positions nor the losses are Parsons forecasts.

**Epstein-inspired text.** His source uses a growing vocabulary up to
32768 entries, a 48-wide word layer and delayed training in batches of
eight words. His retrieval search uses 128 signed coordinates. We instead
store four completed followers in each of two hashed contexts and
condition votes on observed letters and the current bit prefix. Retrieval
compares eight recurrent coordinates across 32 same-byte predecessors.
These ablations are not a reconstruction of four 512-unit networks.

| Graph | Main | Best packed | ELF |
|---|---:|---:|---:|
| Control | 496323 | 13233 | 571239 |
| Previous token hash | 496379 | 13266 | 571328 |
| Whole successors | 496339 | 13570 | 571592 |
| Retrieval | 496412 | 13471 | 571566 |
| Confidence calibration | 496394 | 13312 | 571389 |
| Decaying PPM evidence | 496278 | 13368 | 571329 |
| Run counts | 497059 | 13335 | 572077 |
| Successors and retrieval | 496521 | 13800 | 572004 |
| All five | 497667 | 14063 | 573413 |
| Calibration replacing a feature | 496419 | 13261 | 571363 |

All ten plans were screened on 262144 book1 decisions and replayed
across all 18022496 events in both decoder layouts. Evidence routing
saved 45 main bytes at a cost of 135 packed bytes. Replacing a feature
reduced the overhead but lost predictive information.

**Seismic.** In [bank.json](bank.json) all 19 streams round-tripped.
The best fixed blend costs 42868 including headers. The damped and
faster posterior updates reach 42579 and 42530. These moved the full
ELF to 571752, 571492 and 571463 respectively. The alternative
[Gauss–Seidel experiment](seidel.json) annealed 98 distinct configurations.
The selected two predictors use orders 8 and 28, inverse forgetting
losses 16 and 128, ridge 4194304, eight sweeps and a 1/512 share for
a context-based magnitude distribution. Its 42553-byte stream saved
28 bytes but the linked image cost 571480. This is a new design using
the post's ideas. The original mixture weights and training details
are unknown.

**Picture.** The starting model combines a 28-context two-dimensional
mixer with Hamming patch retrieval. We added a hashed partial-glyph
continuation vote and a 128-unit softsign network trained after each
active decision by stochastic gradient descent. The symbol model has
no connected-component dictionary. Voting, the network and both saved
63, 83 and 131 stream bytes respectively. They added 117, 245 and
364 packed bytes respectively. All four streams recovered 513216 bytes
exactly. The best complete image in this group remains the control.

**Schedule synthesis.** Keep the Mills-style segmented least-squares
decoder. Start with inverse temperature increasing as the search cools,
measure the actual cell probabilities, retain the best schedule at each
phase and encode it. The first pass mutates a small discrete vocabulary,
then permits arbitrary integer memory settings and moves boundaries.
The second uses three seeds and a smaller alphabet with coarser shifts.
All record headers and record lengths are preserved. Every schedule is
compiled into the decoder. No uncharged side table is required. Cross
all 13 schedules with both layouts and both main models (PR 99 and
PR 107). The original two ELF hashes must recur before admission.

## Result and verification boundary

The cheapest corrected image measures **571172 bytes**. It uses compact
schedule 7, PR 99's main stream and a transposed table. Relative to PR 99
it saves 88 sample bytes and spends 21 more on the packed region, for a
net 67 bytes. It beats PR 107's 571230 by 58. The 62 plan entries include
25 header spans. Of the positive spans, 28 changed and 18 changed length.

| Physical bytes | Cost |
|---|---:|
| Main arithmetic stream | 496323 |
| Seismic samples | 37693 |
| Breaks | 4573 |
| Raster, excluding four implicit zeros | 18249 |
| Packed code, constants, header bytes and tables | 13254 |
| Loader and masks | 1080 |
| Total | 571172 |

The [Lean ledger](Ledger.lean) proves the minimum of 81 measured prices
including repeat controls. These are 20 main builds, four RLS finalists,
one Gauss–Seidel image, four raster builds and 52 schedule crossings.
Prefix loss and unlinked probes are not complete prices. The minimum is
conditional on the empirical pairs. No claim of optimality outside this
menu, or of independent rediscovery of a champion, follows from it.

An early cross-link included the upstream plan through a nested header
instead of the candidate's local plan. The 571144-byte result failed the
output check despite the right length. We reject that entire 39-build
batch. [binding.py](binding.py) verifies include provenance, the exact
schedule hash and full standalone seismic decoding for every retained
plan. [project.py](project.py) binds the local composition header before
building each reader. The rebuilt control hashes match both references.

[Champions.lean](Champions.lean) proves prefix causality for an online
learner, conservation of word votes, ridge coordinate optimality at an
exact solution, positivity of regularization, renormalization with
restart, strict integer blend cuts, retrieval and picture bounds, loss
monitor invariants, breakpoint conservation and cost identities.
These laws concern mathematical definitions. They do not prove floating
point C++, compiler behavior, equivalence to external programs or
unmeasured prices.

## Reproduce

Use the [shared prerequisites](../sharing/README.md#reproduction), GCC
14.2 and Lean 4.19. Run from the repo root. Use fresh writable directories.
CAL is the folder of original files, CONTROL the 571259-byte input to
shared corrections and CACHE the verified signals and levels. PARSONS is
the pinned d.cpp of the 561481 entry. CODEC is Epstein's original
[codec.hpp](https://github.com/Eppie/calgary-corpus-challenge/blob/main/codec.hpp).
The expected file SHA-256 with one final LF is
82d70d236c06249a9725b10aa7213063ab5418c601070451fb1b4be956e2617f.
Archive matching never executes external files. The seismic experiment
compiles the pinned source in a temporary directory. Use an isolated
environment for native experiments.

```sh
m=research.shortest_x86.champions
python3 -m "$m.universe"
python3 -m "$m.audit"
python3 -m unittest "$m.test_universe"
b=$(mktemp -d)
(cd research/shortest_x86/champions &&
 lean -o "$b/Champions.olean" Champions.lean &&
 LEAN_PATH="$b" lean Ledger.lean)
python3 -m "$m.geo" "$CODEC" "$CAL/geo"
python3 -m "$m.search" "$b/text" "$CAL" "$CONTROL" "$CACHE"
ref="$b/text/winner.run"
python3 -m "$m.bank" "$b/bank" "$ref" "$CAL/geo"
python3 -m "$m.seidel" "$b/gs" "$CAL/geo" "$ref"
python3 -m "$m.page" "$b/page" "$ref" "$CAL/pic"
python3 -m "$m.anneal" "$b/base" "$ref" "$CAL/geo"
python3 -m "$m.anneal" "$b/small" "$ref" "$CAL/geo" compact
python3 -m "$m.binding" "$b/bind" "$CAL/geo" "$b/base" "$b/small"
python3 -m "$m.project" "$b/joint" "$CAL" "$CONTROL" "$CACHE" "$b/base" "$b/small"
python3 -m "$m.change" "$b/clock" "$CAL" "$CONTROL" "$CACHE" "$PARSONS"
python3 -m "$m.replay" "$b/joint" "$b/small" "$b/clock/forecast" "$CAL"
python3 -m "$m.native" "$b/joint/winner.run" "$CAL" "$b/native.json"
```

## Cost and reconstruction notes

The [cached replay](cached.json) first checked each original against its
manifest. It rebuilt the winning ELF, compared its hash, checked the
inner ELF handoff, and regenerated all 3141622 bytes including the
new seismic payload. The forecast substitution applies only to the
main predictive stream. All bytes matched the originals. The [native
attempt](native.json) on the unmodified corrected winner exited on
signal 9 before output at 552984 KiB peak RSS. The host OOM counter
advanced from 134 to 135 during this attempt. This correlation does not
establish which process was killed. Independent full decoding remains
unverified. The package is an experimental candidate.

[CPU ledger](cpu.json) counts 3561.441 measured CPU seconds. It includes
704.533 for main-stream search, 683.859 for the page, 456.396 for
corrected crosses plus 72.223 for generating the projected control,
132.028 for cached verification, 39.349 for native verification and
697.057 for withdrawn links and their failed replays. Other measured
work includes schedule discovery, the change monitor, filter searches,
external probes and binding checks. CPU includes user and system time
of waited children plus parent process time where metered. Geo's
external probe counts children only. Wall times overlap. Setup and
cache production from prior studies, shell inspection, failed development
probes without receipts, the isolated sanitizer diagnostic, tests,
proof compilation and remote CI are excluded. This is a lower bound on
research cost, not a successful standalone decoding time.
