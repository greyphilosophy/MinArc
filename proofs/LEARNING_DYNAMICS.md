# Confidence-dependent learning and retention

This experiment starts at 2cf28dbc0cf8250f7b58fcdc630dcb1075edc933.
It preserves the existing joint Fisher search and adds a competing ordinary
group mode. All numbers below are for the two regression corpora. Both were
used for development. There is no held-out generalization claim.

## What changed

At a mode-8 forecast q, set u = abs(q − 32768)/32768. Each cell learns
using a convex interpolation of two rates and forgets a fraction of its
offset on each visit. The smooth proposal is

    rate = (1−u) a + u b
    w' = clip((1−d) w + rate (y−p), −1/2, 1/2)

Each rule indexes one table using already decoded bits and teacher
features. The predictor multiplies the teacher odds by the clipped sum
1 + Σw. The decoder observes y only after making its prediction. Its
integer implementation uses Q20 offsets, Q16 probabilities, three byte
coefficients scaled by 4096, nearest rate interpolation and truncation
toward zero for each increment. All banks use the same pre-update p.
No derivatives run during decoding.

An ordinary JX01 mode-65 packet starts with the count (1–4), followed by
one four-byte record per rule (address function, a, b, d), then the
terminated arithmetic body. New readers accept all previous modes. A
winning mode-65 archive needs the new reader. The normal earlier offers
compete first and win ties. There is no mandatory new archive overhead.

The eight address functions are fixed. The encoder propagates sensitivities
through previous visits to the same cell, differentiating both endpoint
rates and decay. Six damped diagonal Fisher steps on at most 2^20 events
rank single rules by smooth loss. It prices successive prefixes of up to
four ranked rules with the real coder. A five-pass refit of the highest
ranked context on the entire group addresses prefix bias. Composed rules
are priced together but their continuous parameters are fitted separately.
The continuous search approximates integer costs. It does not differentiate
thresholds, integer rounding or the address functions.

## Measurements

| Corpus | Previous | Fixed bytes | Description | Arithmetic | Total | Saved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calgary | 622250 | 61768 | 5 | 560033 | 621806 | 444 |
| Canterbury | 328784 | 19859 | 13 | 308371 | 328243 | 541 |

Calgary's full refit selected the preceding 16 bits with rates 43 and 65
and decay 1. The prefix fit alone produced 621959. Canterbury selected
three distinct contexts. A fixed grid of eight contexts by four constant
rates (8, 32, 64, 128) reached 621863 and 328631. Five guided full
integer prices per corpus beat 32 grid prices. Both methods were allowed
the CPU cost of the grid. This measures one baseline, not dominance over
all searches. Smooth proposal passes also consume CPU.

| CPU seconds | Calgary | Canterbury |
| --- | ---: | ---: |
| Prior encode, including cached operations | 1236.899 | 1015.597 |
| New proposal and arithmetic search | 49.647 | 37.849 |
| Trace checks, framing and selection | 2.857 | 0.459 |
| Independent arithmetic verification | 32.791 | 3.879 |
| Fixed grid alone | 128.011 | 45.357 |
| Entire grid and detector diagnostic | 157.575 | 62.021 |

See the [receipts](../evidence/learning-dynamics.json) for public reader
CPU and peak memory, hashes, every measured price and the reused costs.
The staged charge includes previous work conservatively. These are CPU
seconds from different runs under variable host contention. Development,
compilation and repeated regression runs are outside codec timings.
The installed native encoder grew from 375528 to 396016 bytes. The native
reader remained 88712 bytes on the measured Linux build. The installed
reader total remains 203033 with the CLI dependencies. Charging that
reader once gives 1153082 bytes for both files. Charging the entire tool
installation once instead gives 1898636 bytes, 19503 more than before.

## Scope of the other criteria

The search never receives Parsons's constants. A separate diagnostic
uses 1/32 and 1/512 averages of byte loss, a strict 1.85-bit gap and 4096
bytes of cooldown. On the prefix-selected programs, zeroing state cost
189 and 119 bytes respectively, and temporarily doubling rates cost 81
and 36. These controls pay no extra descriptor bytes. They are two
plausible actions, not verified replicas of Parsons's full implementation.
The test does not establish blind rediscovery of Parsons.

The Python reference compiler merges identical affine states with the
same input, halving the cells for two duplicate pairs. It demonstrates
counting, smoothing, gradient updates, momentum, and a discrete detector.
The production decoder executes only the bounded confidence rules.
It does not synthesize arbitrary symbolic equations or prove minimal
state dimension. Lean checks the affine embeddings, duplicate-state law,
conditional synchronization, bounds, tangent algebra given the prediction
derivative, pruning implication and the finite measured minima. Native
correctness, floating-point calculus and measured data remain external.

The heavyweight experiment uses the separate stream_attack checkpoint.
A frozen forecast tape covers all 18022496 decisions including both
objects. Replaying the unchanged teacher reproduces the original 497026
bytes. The four prefix proposals added 85, 62, 75 and 75 bytes. The
shortest challenger linked at 572471 including 189 extra packed decoder
bytes. Its main stream passed independent interval decoding. The loader
reconstructed the linked inner image. Replaying 248986 line-break events reproduced the
5242-byte side stream. Eight count caps ran through exact range coding
and decoding. Halving both counts at a total of 512 saved 24 bytes but
cost 41 packed bytes, yielding 572237. Pairing this with the selected
main-stream change cost 572481. Only these four linked prices enter
the executable certificate. No challenger won. The original executable
has a prior cached replay tied to its SHA-256, distinct from a fresh
standalone run. The main screen used 92.873 CPU seconds, the side
screen 12.326 and the three challenger builds 15.979, 20.002 and 30.672.
Rechecking all ten General packets after source cleanup took another
12.653 and 14.073 CPU seconds, outside the search totals. The executable stretch goals remain
open.

## Reproduction

Use the same cache, corpus order and toolchain as [the rate search](WEIGHT_GEOMETRY.md).
Use the unmodified full raw files and mode-8 event files. The stage builder
validates their hashes, checks every label and uses the original specialized
packets. It replaces the ordinary group and invokes the real CLI decoder.
The short production integration test also runs without a cache.

```sh
bash core/build.sh
export OMP_NUM_THREADS=1 OMP_STACKSIZE=32M OPENBLAS_NUM_THREADS=1
d=../bench
for t in dynamics_replay verify_dynamics dynamics_compare
do
  g++ -O3 -std=c++17 -ffp-contract=off -fopenmp research/$t.cpp -lz -o "$d/$t"
done
for n in Calgary Canterbury
do
  "$d/dynamics_replay" "$d/$n.events" > "$d/$n.all"
  python3 -m research.bench_dynamics "$d" "$n"
  "$d/verify_dynamics" "$d/$n.events" "$d/$n.all" "$d/$n-dynamics/selected.mna"
  # Use the first four packets to reproduce the prefix-only detector controls.
  python3 - "$d/$n" <<'PY'
import struct,sys
with open(sys.argv[1]+'.all','rb') as f, open(sys.argv[1]+'.prefix','wb') as out:
    for _ in range(4):
        hdr=f.read(5)
        out.write(hdr+f.read(struct.unpack('<BI',hdr)[1]))
PY
  "$d/dynamics_compare" "$d/$n.events" "$d/$n.prefix"
done
lean -DwarningAsError=true proofs/LearningDynamics.lean
python3 -m unittest -v test_dynamics test_geometry test_gradient
python3 -m research.check_dynamics
# Nonzero until all stretch milestones pass.
python3 -m research.goals evidence/learning-dynamics.json
```

The optional heavyweight screen needs the separate research checkout with
stream_attack.py, its build dependencies and the local reader checkpoint.
Compile research/dynamics_x86.cpp with the same flags and run it from a
directory containing wrap with forecast on stdin. Use research/link_dynamics.py
with the external shortest_x86 source directory, the pinned reader directory,
a new work directory and the shortest emitted challenger stream as arguments.

Run research/side_dynamics.py with the Calgary concatenation, side event
tape and wrap as arguments. To link the 512 cap, save the bytes returned
by run(rows,512) and pass that path as the final optional argument to
link_dynamics.py. The unmodified main stream is named main_.
