# Parallel Calgary forecasts

The joint-hidden command accepts --workers N for independent predictors
and --simd for four-lane updates. With --simd alone one worker runs.
With neither flag the original search remains in use. The reader is
unchanged. Each batch finishes before serial linking resumes. This
preserves candidate order and tie breaking. Each worker uses the same
read-only cache files, private learning state and a separate tape.
At launch the scheduler reserves 1024 MiB of available Linux memory
and budgets 128 MiB per forecast worker. It checks the limit again
before adding workers and stops if even one cannot fit. This is an
admission estimate, not protection from changes on a shared host.
Allow 72089984 bytes of scratch per queued model plus linking space.

For policy zero there are only two distinct step values per decision.
Build their delta rows once. Preserve the original multiplication order,
then update four coordinates at a time with scalar tail handling.
Rows are still visited sequentially, including repeated indices.
The dot product and range decoder retain their order. Parallel.lean
covers sharing, lane access, tail coverage, admission arithmetic and
ordered results under per-job equality. It assumes the same rounded
operations. Machine-code equivalence is checked experimentally.

Run from research/shortest_x86 with the [joint inputs](Joint.md).

```sh
python3 frontier_cli.py forecast-speed OUT SEED CACHE --workers 2
python3 frontier_cli.py joint-hidden NEW SEED CACHE CALGARY --workers 2 --simd
python3 -m unittest positional.test_parallel positional.test_joint positional.test_search
lean -DwarningAsError=true positional/Parallel.lean
```

The speed command times the host forecast stage including trace hashing.
Its frontier contains modes undominated in elapsed and CPU seconds at
fixed output size. It does not select a global default.

| Six full Calgary predictors | First wall / CPU seconds | Repeat wall / CPU seconds |
|---|---:|---:|
| Existing batched emitter | 129.29 / 112.85 | 291.59 / 234.23 |
| Shared SIMD | 194.98 / 175.30 | 83.92 / 67.03 |
| Two workers with SIMD | 113.67 / 145.88 | 123.41 / 133.47 |
| Two original workers | unmeasured | 193.97 / 274.59 |

Each pass checked all 18022496 events per predictor against joint.json.
The repeat reused compiled emitters. Shared-host load varied substantially.
The reader pricing experiment overlapped the first comparison. These
are observations, not reliable estimates of isolated speedup.
[First](first.json) and [repeat](warm.json) used 445.490633 and
709.332771 CPU seconds respectively including initial compilation.
[Reader pricing](vector_price.json) used 13.539777 CPU seconds.
It rebuilt the verified 571248-byte executable exactly. Moving SIMD
into that ELF instead cost 40 bytes, so it was rejected at pricing.
Only the loader handoff was checked for that larger candidate.

A two-worker prepare call for control and loop1 plus full interval recoding
took 40.344870 wall and 49.050364 CPU seconds, peak single process 73620 KiB.
The 496322-byte main stream matched the previous build byte for byte,
SHA-256 3ea3c7e86dd074d82991f946bfc30f04c3bd4b7e97e9405e9c173b87250a7578.
Total measured CPU was 1217.413545 seconds excluding development, tests,
proofs and historical cache and replay costs. The unchanged reference
inherits the [standalone receipt](joint_verified.json). No new standalone
speed or size improvement is claimed.
