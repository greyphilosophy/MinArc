# What remains learnable on obj2?

We changed the predictor after the obj2 mode byte only. The four-forecast
pilot identified 98,633 shared mistakes, including 9,447 where every head
assigned the true bit less than 1/16 probability. The twelve-forecast Spark
report from #204 found 96,550 and 9,241 respectively. The first pilot head
gets all eight mode bits right, so including them in the Spark report makes
no difference to either intersection. Both measurements skip 8,064 implied
bits. The decoder still learns from implied bits once they are known.

## Full Calgary prices

| Plan | Main | Packed | Fixed | Complete ELF | Saved vs #222 |
|---|---:|---:|---:|---:|---:|
| #222 w256-g4 | 492,931 | 14,817 | 61,369 | 569,117 | 0 |
| 1 | 492,746 | 14,978 | 61,369 | 569,093 | 24 |
| 43 | 492,741 | 14,990 | 61,369 | 569,100 | 17 |
| 39 | 492,745 | 14,996 | 61,369 | 569,110 | 7 |

The fixed remainder includes outer framing and all other streams after
accounting for the 4,800 bytes passed through the packer. Each program
compiles in its own policy. No stored weights, forecasts, labels, mode
selector or additional side file are required. The weight array reserves
16 MiB of zero-initialized working memory. The fixed cost is not charged
again per file. Using the #226 joint emission convention the #222 control
emits 42,678 bytes for obj2, plan 1 emits 42,493. Charging the additional
161 packed bytes to obj2 gives 42,654, still 9,099 above the 33,555
reference under that convention. This is a marginal allocation in a joint
archive. It cannot be used as an independently decodable file size.

## Why the shared gains are larger than the net savings

| Plan | Four wrong | Four severe | Twelve wrong range | Twelve severe range |
|---|---:|---:|---:|---:|
| 1 | 444.57 | −19.33 | 299.24 to 597.86 | −35.63 to 1.10 |
| 43 | 457.61 | 140.86 | 313.12 to 603.62 | 122.27 to 158.79 |
| 39 | 492.61 | 150.27 | 360.10 to 615.06 | 133.76 to 164.29 |

Values are ideal bytes relative to #222. Severe is a subset of wrong.
Plan 1 gives back 259.46 bytes outside the four-way mistakes. Its overall
ideal gain is 185.11 bytes, which becomes 185 actual stream bytes. The
second half gains 58.07 ideal bytes. This is in-sample selection.

Only four pinned forecasts were available locally. Adding eight forecasters
can only shrink the intersection. Sorting the pilot gains and taking the
smallest or largest possible subset of the reported cardinality bounds
the unknown twelve-way sum. The implementation rounds each computed
double outward to millionths of a byte. This does not bound libm error.
The ranges depend on the same aligned forecasts and the Spark counts.
A positive lower endpoint means the correction helps that cohort in
aggregate even if the missing membership labels are adversarial.

## Search and proofs

The #222 width-256 recurrent teacher retains four groups with coefficients
12/16, 14/16, 10/16 and 15/16. Its updates remain unchanged. Each causal
correction selects a sparse bank by the preceding aligned word, bit lane
and teacher preference. Plan 1 sums nine prefix weights and updates each
by the observed residual divided by 128. Plans 0–31 cross four word
representations, four prefix strides and two learning rates. The leaders
for complete price, shared gain, overall gain and severe gain seed four
confidence policies each. Plan 43 pulls confident predictions toward the
center using a 1/8 offset in the odds multiplier. Only the teacher's
confidence is observable before decoding. No error label enters routing.

The lower field evaluates the #231 logLoss_taylor_upper inequality
(6ca40a42) on the actual changes in midpoint log odds. It is too loose
to certify the win. We priced every program. SharedSearch.lean proves
the sorted subset bounds, a conditional break-even rule and the minimum
over supplied prices, including the minimum with positive severe floor.
It does not prove global optimality, correct floating-point arithmetic,
the Spark inputs or equivalence to machine code. The optional upstream.py
checks a separate integer V3 network adapter against pinned #204, #222
and #232 sources if those Git objects are present. The numerical #231
calculation does not require rebuilding Mathlib.

## Reproduction

Run from the repository root with the original Linux x86-64 compiler
environment. ROOT contains the private w256-g4 and w256-g4-keys build
directories from #222. CACHE contains the first four bank.json files
named by key. WORK must have a fresh directory name for each plan.

```bash
python3 -m optimization.x86 obj-bridge
python3 -m unittest research.shortest_x86.obj_gradient.test_search
python3 -m optimization.x86 obj-bridge build "$ROOT" "$CACHE" "$WORK" 1
python3 -m optimization.x86 obj-bridge native "$CAL" "$WORK" 1
```

All 49 complete builds reproduced identical stream and ELF hashes on
a second pass. All passed arithmetic readback and unpacker handoff.
The two pricing passes took 311.543 and 263.034 child CPU seconds
respectively, with peak child RSS 97,256 KiB. These exclude generation
of existing traces, parent Python overhead, proof checks, development,
diagnostic replays and standalone verification. Per-plan times overlap.

Plan 1 ran standalone in an empty directory with an empty environment
and closed input. It reproduced all 3,141,622 bytes of the 14 pinned
files in order with exit status zero and empty stderr. Wall time was
1,375.897 s, CPU time 1,371.851 s and peak RSS 896,472 KiB. The other
new plans have no standalone claim.

## Optional Spark replay

On the host with the preserved #204 cache, use the revision in this link.
Set CACHE to the directory containing all twelve .forecast files. Supply
the pinned #222 teacher forecast if already present. This reads the cache
without modifying it. Only aggregate JSON should be returned.

```bash
set -euo pipefail
umask 077
git fetch origin research/obj2-gradients
job=$(mktemp -d "$HOME/minarc-shared.XXXXXXXX")
git worktree add --detach "$job/src" "${REV:?Set REV to the commit in the link}"
cd "$job/src"
python3 -m research.shortest_x86.obj_gradient.replay "$CACHE" \
  --teacher "$TEACHER" > "$job/results.json"
cat "$job/results.json"
```

If the teacher is absent and a local pinned signals file is available,
replacing the teacher option with `--signals "$SIGNALS"` generates one
temporary teacher forecast. This is a full sequential pass. The twelve
cached forecasts alone lack #222's predictions. The default plans are
1, 39 and 43. The replay rejects mismatched input or stream hashes and
checks the counts and bounds before reporting exact cohort membership
effects. Keep the private inputs and all executables local.
