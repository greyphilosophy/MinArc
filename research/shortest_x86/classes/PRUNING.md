# Pruning equivalent Calgary loader branches

The optional `intermediate --prune` optimizer extends the [72-image experiment](INTERMEDIATE.md)
with the conditional checkpoint from PR #83. Each of seven roots has three independent
one-byte comparison shortenings. Width, control and joint also permit a four-byte
zero tail to be supplied by the ELF mapping. That gives 3 × 16 + 4 × 8 = 80 images.

Before pruning, the optimizer verifies the pinned input bytes and each loader
handoff. It compiles the arithmetic checker, recovers 18,022,496 decisions per
trace, checks object inference and re-encodes each main stream exactly. The compact
teacher root is derived by the mask solver and checked against the teacher's
inner ELF. Two paths share a class only when the file IDs, decisions, side,
seismic and picture bytes compare equal. Each choice retains its own reader.
A class match authorizes comparison of complete alternatives under the same
continuation. It never permits grafting a suffix onto an unrelated reader.

Search visits the most promising root first, then takes each available saving
before exploring its sibling. Subtracting **all** remaining credits from the
current file size gives a lower bound. A verified leaf in the same class may
cut that subtree if its (size, exhaustive index) is at most (bound, first index).
An earlier tie thus survives. Bounds are never used as completed solutions.
Each cut records its first index, count, bound and witness index.

[Pruning.lean](Pruning.lean) proves the descendant cost and index bounds by
induction, the pruning rule under equal observations and a common continuation,
and the first minima of the finite price table by kernel reduction.
The implementation and the native decoder are outside that proof. The separate
audit compares every cut against the exhaustive ledger, checks disjoint coverage
and verifies the identities and prices of retained images.

## Results

Both runs returned IDs 47 and 79. The former costs 571,513 bytes. The latter
costs **571,329 bytes**, including 1,086 loader bytes (ELF header and mask
digits included), 13,208 packed decoder bytes, 496,410 main bytes including
objects, 4,573 side bytes, 37,781 seismic bytes and 18,271 stored picture
bytes. The loader supplies four additional zeros. No trace, routing selector
or search certificate ships. The three bytes below 571,332 come from the
shorter comparisons. Pruning saves search work and preserves the same ELF.

The pruned run checked seven root handoffs and two emitted leaves. Twelve
cuts covered 78 leaves. Exhaustive search checked all 80 handoffs, including
the seven identities. This certificate covers only these roots and suffix
choices, with file length as the objective. CPU is measured separately.

## Reproduction

Use Linux x86-64 with procfs, Python 3.11+, g++ with C++17 and Lean 4.19.
From research/shortest_x86, INPUT contains the six .run and .trace pairs
pinned in classes/intermediate_inputs.json and classes/conditional.json.
CALGARY holds the 14 files named in research/calgary.sha256.

```sh
python3 frontier_cli.py intermediate --prune --audit
python3 frontier_cli.py intermediate --prune --compare INPUT CALGARY NEW_DIRECTORY
chmod +x NEW_DIRECTORY/winner.run
python3 classes/verify_native.py NEW_DIRECTORY/winner.run CALGARY NEW_DIRECTORY/native.json
```

Omit `--compare` to skip rebuilding the exhaustive reference. The offline
audit uses frozen evidence. Live comparison writes both images and ledgers
and checks byte equality. Run proofs/check-v1.sh at the repository root
for the proof checks and receipt tests.

## Cost boundary

Times are seconds on a shared Linux host. CPU includes the Python process,
compiler, checker, mask solver and child loaders. The independent runs
overlapped. The CLI pair ran sequentially with other work on the host.

| Run | Pruned CPU | Full CPU | Pruned wall | Full wall |
|---|---:|---:|---:|---:|
| Independent | 48.25 | 134.15 | 56.90 | 141.89 |
| CLI pair | 30.84 | 199.50 | 32.85 | 222.71 |

Peak per-process RSS in the CLI pair was 270,052 KiB. The whole command
used 230.62 CPU seconds and 256.51 elapsed, including startup, JSON and
comparison overhead. Across both comparisons the measured search work
was 413.03 CPU seconds. Observed savings varied with load. The structural
reduction from 80 to nine handoffs is deterministic.

The benchmark starts at pinned checkpoints and traces. Earlier training,
trace production, software development, artifact packaging and CI are
outside this boundary. Native decoding is a separate expense. A first
standalone attempt ended with signal 9 after 493.31 CPU seconds and
536.94 elapsed, with no output. It is charged separately from successful
work. See pruning_costs.json for the measurements.

A second standalone attempt ended with the same signal and no output
after 363.20 CPU seconds and 365.68 elapsed. The third ran the identical
571,329-byte executable without traces, exited zero and matched all
3,141,622 bytes of the 14 manifest files. It consumed 1,146.91 CPU seconds
(1,132.86 user and 14.05 system), 1,154.54 elapsed and 757,784 KiB peak RSS.
The two comparisons and all three standalone runs together consumed
2,416.44 metered CPU seconds. Production of the winner from existing
inputs plus one successful decode cost 1,177.75 CPU seconds using the
sequential pair's pruned timing. Output comparison and hashing by the
native verifier are outside its child CPU measurement.
