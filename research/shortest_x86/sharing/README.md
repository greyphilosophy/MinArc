# Shared correction search on full Calgary

This opt-in command extends the second-stage graph from plan 10 of the
architecture search. It starts with the full 571259-byte result of the
branch search. The target is a complete Linux x86-64 executable, including
its decoder. All training and testing here use Calgary. The experiments
do not measure generalization to other data.

## How discovery works

1. On the first 262144 decisions, divide the trace into 64 blocks.
   For each of the 16 context roles accumulate (outcome − final probability)
   times that role's first-layer score within each block. These are local
   update directions. They omit future feedback through the online learner.
   Normalize each 64-vector, then repeatedly pair the closest remaining
   vectors by squared distance with lexicographic ties. Store the original
   block sums in gradient.json for the independent ordering check.
2. Try groups of two and four roles. Sum each group's scores before applying
   a single learned coefficient. Each context update is a sum of rank-one
   contributions, with one indicator per group. Inference and learning
   use the same folded scores. The width determines the inverse step size
   (256 × width). This is a restricted factorization.
3. Try the original order and the learned permutation. Generate the
   reordered first-stage index expressions and move each update-rate bit
   with its role. Nothing loads a permutation table at runtime. Every
   candidate runs its own floating-point trajectory because reordering
   additions can change rounding.
4. Route stage two by one global key, the previous miss, the last three
   misses, file category or order modulo eight. The keys are available
   before the current bit. Compare retaining the upstream learner's
   probability with feeding the final probability to both updates.
   The historical misses refer to the upstream teacher. No correctness
   flag or correction matrix is transmitted.
5. Screen 26 plans on the same prefix by ideal binary loss in bits.
   Replay every plan from zero across 18022496 events using the cached
   raw signals and PPM levels. The prefix rank only changes visit order.
   For each plan, build the row and column state tables separately.
   Select by measured ELF length with first-visited ties.

The search grew in three batches. The first eight plans included the
control, family representatives and explicit checks for routing ties.
A second batch completed the original 22-plan menu. The last four
crossed the learned permutation with each nonconstant key, preserving
separate learner errors. The released command performs the same set
sequentially. No unmeasured combination is assigned a price.

## Checks and scope

The encoder masks the current label before prediction. The arithmetic
checker infers 8064 object bits, checks them against the trace and
round-trips the other 18014432 decisions. The control reproduces the
pinned plan-10 forecast, arithmetic payload and exact inner executable.
Its repacked loader has the same length as the reference with a different
outer digest. Each of 52 loader handoffs must restore its own compiled
inner ELF byte for byte. The verification trace is external to each ELF.

Shared.lean formalizes the affinity identity, tied dot product and
rank-one update, the inverse role permutation including rate indexing,
safe in-place folding, shared error arithmetic, routing bounds and finite
minimum selection. Ledger.lean reduces all 52 measured main/reader pairs
to complete prices. The Python audit checks grammar membership, source
digests, enumeration order, component sums, tie choice and consistency
with the generated Lean ledger. These results are conditional on measured
prices. The compiler, float arithmetic, acquisition of gradients and
native execution are outside the Lean proof. The certificate applies to
this menu and fixed picture and loader only.

## Reproduction

Run from the repository root with Python 3.11+, Linux x86-64, GCC/G++ 14,
GNU ld, /proc, memfd and Lean 4.19. Use a fresh directory for OUT.
CONTROL is the 571259-byte PR #92 executable. CACHE contains the pinned
signals and levels from that benchmark. CAL contains the 14 original
files named in research/calgary.sha256. No alternative predictor source
or generated library is needed.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" shared-corrections audit
python3 -m unittest research.shortest_x86.sharing.test_shared
python3 "$cli" shared-corrections bench "$OUT" "$CAL" "$CONTROL" "$CACHE"
python3 "$cli" shared-corrections cached "$OUT" "$CAL"
python3 "$cli" shared-corrections native "$OUT" "$CAL"
cd research/shortest_x86/sharing
lean -DwarningAsError=true -o Shared.olean Shared.lean
LEAN_PATH=. lean -DwarningAsError=true Ledger.lean
```

The cached verifier rebuilds the inner executable from the generated
header and recovered packet. It checks byte equality, then substitutes
the winning probability tape and verifies file numbers and bits while
decoding. The native command runs the unmodified ELF with an empty
environment. Both compare full output to the concatenated hash-checked
members. Replay accepts only the published winner. Incoming inputs are
trusted research artifacts with pinned digests.

## Result

Plan 23 with the original state layout wins at **571239 bytes**, down
20 from the published control. The first-stage roles are ordered
2, 6, 3, 15, 0, 1, 5, 12, 4, 11, 7, 9, 8, 14, 10, 13. The last three
teacher misses select one of eight 16-weight correction rows at step
1/256. The two learners retain separate errors. These 128 floats take
512 bytes at runtime, 448 more than one row, and start at zero.

| Plan | Main | Packed prefix | Whole ELF |
|---|---:|---:|---:|
| 0 original layout | 496335 | 13241 | 571259 |
| 0 transposed | 496335 | 13239 | 571257 |
| 21 permutation, transposed | 496335 | 13223 | 571241 |
| 4 three misses, original order | 496323 | 13237 | 571243 |
| 23 three misses, reordered | 496323 | 13233 | **571239** |
| 23 three misses, reordered and transposed | 496323 | 13247 | 571253 |
| 11 best tied groups | 496392 | 13237 | 571312 |
| 18 prefix leader | 496395 | 13229 | 571307 |

The other 61683 bytes are 1080 loader and mask, 37781 seismic samples,
4573 line-break data and 18249 stored picture bytes. Four trailing zeros
come from the ELF mapping. The packed prefix includes decoder code,
constants and 4800 seismic header bytes. Total overhead outside the main
stream is 74916 bytes. Ranking only the prefix would have lost 68 bytes
against the linked winner. The gains from permutation and routing do
not add independently.

The verified trace-assisted reconstruction matched all 3141622 bytes
across the 14 files. The winner SHA-256 is
`0fd507cecf2ec2902b5c21814238b046a96fe334e8a1005fc216c463cfdded6c`.
See cached.json for the independent reader rebuild and forecast hashes.

## CPU ledger

Times in seconds include parent and waited children. These are incremental
research costs from the supplied caches. report.json contains per-plan
training (including compilation, arithmetic encoding and readback) and
per-image build and handoff measurements. The table uses shell timings
including process startup, so do not add those nested measurements twice.

| Stage | CPU | Wall |
|---|---:|---:|
| First eight full plans and 22 prefix screens | 424.862 | 439.811 |
| Remaining batch through plan 11, including interrupted plan 14 | 553.308 | 677.487 |
| Resumed plans 14–17, 19 and 20 | 357.113 | 460.010 |
| Four additional screens and crossed plans | 203.407 | 278.100 |
| Preliminary reader and gradient checks | 13.648 | 13.585 |
| First interrupted full batch | 82.477 | 82.722 |
| Interrupted auxiliary setup | 10.915 | 10.895 |
| Standalone transposed control, SIGKILL | 283.027 | 321.350 |
| Trace-assisted winner reconstruction | 85.401 | 113.422 |
| Final local proof, ledger and seven regression tests | 11.274 | 22.043 |

The first setup and two trace writes encountered insufficient scratch
space. The resumed batch retains the first eight completed prices.
The published gradient fixture comes from the identical control prefix
probe. The full search batches consumed 1538.690 CPU seconds including
the interrupted portion of the second batch. Wall times overlap. The
control interruption is not a successful replay. See the PR for final
standalone status and accounting. Prior cache production, tool setup,
repository operations, source editing, unmetered inspection and remote
CI are excluded.

## Bounded specialization of plan 23

From the repository root, supply fresh work space, the signals/levels
directory, the 571259-byte branch winner and all 14 Calgary files.

    python3 -m research.shortest_x86.sharing.specialize WORK CACHE CONTROL CALGARY

The normal shared-corrections benchmark now compiles once per unique
source across pilot and full passes. The map belongs to one invocation
with fixed headers, flags and compiler. Each evaluation starts a new
process. The model header is restored on cache hits for the downstream
reader build. There is no cross-run binary trust.

The optional search above takes the audited shared winner, freezes the
layout, mask digits and online expert, and changes only the probability
presented to the arithmetic coder. The pilot and full pass use one build.
All six arms share the expert and omission graph. Each has its own range
state. The reader generator converts a contiguous admissible set into one
unsigned range comparison. It rejects noncontiguous sets. The original
expert still learns from each true bit.

For probabilities 4096 through 28671, allow integer shifts from -4096 to
4096. Else use zero. For twice-residual r = 2p + 1 - 65536y, the change
in squared error divided by four is d(sum r + n d). Over 3559179 eligible
coded events the sum was 40048369. The exact integer minimizer was -6.
The surrogate proposes one arm. It cannot eliminate an executable.
Specialization.lean covers the abstract laws and observed bounds, with
implementation checks in test_shared.py. It assumes the recorded counts,
lengths, compiler behavior and monotonicity of committed output.

| Shift | Events processed | Main or committed bytes | Complete ELF or lower bound |
|---:|---:|---:|---:|
| 0 |18014432|496323|571239|
| -6 |18014432|496323|571260|
| -1 |18014432|496323|571260|
| 1 |18014432|496323|571261|
| -4096 |16707584|509675|at least 571358|
| 4096 |16941056|509598|at least 571281|

Every candidate pays at least 61683 fixed bytes (1080 loader, 37781
seismic, 4573 side, 18249 net picture). The cuts ignore all packed
reader bytes and pending bits. Every 4096 coded events the sweep checks
committed bytes against the incumbent. It skipped 2380224 coder updates
and two builds. A separate uncapped check with cap 4294967295 found
532030 and 527949 bytes respectively and reproduced the other four
streams exactly. The minimum is scoped to these six candidates, not all
8193 shifts. All four completed loaders passed handoff. Trace-assisted
reconstruction of the unchanged winner matched all 3141622 input bytes.
See specialization.json for hashes and nested timings. No fresh standalone
decoder run. The tape, compiled tools and search ledger are offline only.

| Measured job | User + system CPU seconds |
|---|---:|
| Full pilot, forecast, sweep, linking and verification |103.059|
| Preliminary compiled sweep |14.946|
| Uncapped replay and first paired pilot builds |13.041|
| Four further pilot pairs |14.831|
| Intermediate Lean checks including one failed proof |13.762|
| Final proofs, ten tests and CLI audit |9.445|

The full job took 147.275 wall seconds. Its nested verification consumed
32.282 CPU seconds. Two pilot executions took 3.452 CPU seconds with
fresh builds versus 5.929 with reuse in the initial comparison. The
repeat measured 2.483 reused, 3.321 fresh, 6.145 fresh and 2.516 reused.
The compile count halves on repeated sources. Timing varies with load.
These shell costs include waited children and exclude prior checkpoint and
cache production, editing, interactive inspection, repository I/O and CI.
