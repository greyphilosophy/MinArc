# Shared prediction work on the Calgary reader

This opt-in experiment keeps the single-bank width-64 learner and its
probabilities. It changes how much of the predictor needs to be computed
or stored twice. The search compares 48 implementations under each of
two fixed streams. Both original readers remain candidates.

| Stream and reader | Arithmetic | Packed | Fixed | ELF |
|---|---:|---:|---:|---:|
| Single bank, original | 493002 | 14768 | 61369 | 569139 |
| Single bank, shared 31 | 493002 | 14728 | 61369 | 569099 |
| Compact long20, original | 492914 | 14832 | 61369 | 569115 |
| Compact long20, shared 43 | 492914 | 14801 | 61369 | 569084 |

The improvement over compact long20 is 31 bytes, all in the packed
reader. The fixed cost comprises 37,467 remaining geo bytes, 4,573 side
bytes, 18,249 raster bytes and 1,080 framing and mask bytes. The first
4,800 geo bytes are inside the packed region. The reader contains the
whole implementation. It needs no separate selector or dictionary.

## What was shared

The lexical pass is index modulo three. Zero uses the old rescan, one
saves the first exact vocabulary endpoint while building word mass, and
two additionally narrows a stable list of continuing candidates. The
last approach saves comparisons at a higher code cost. A lexical pass
works on the prefix before the byte is learned. Changes to the vocabulary
happen only after the training lookup and invalidate the list for the
next word. At length 24 there can be no continuing entries.

The four bits of index divided by three select these edits in order:

1. Use the one live correction bank directly.
2. Sum the PPM, retrieval and spelling trees with one routine.
3. Use one calibrated odds routine at both mixer stages. Its first clamp
   must affect the second stage, so it takes the running logit by reference.
4. Reuse each word's age index from scoring in the gradient update. The
   clock, stamp and uses stay fixed until the updates finish. The bonus
   itself is mutable and must be read again.

Variant 43 uses the endpoint, shared tree and calibration routines, and
the age index cache. Variant 31 trades the calibration change for direct
bank access. Both caches use 4,097 unsigned shorts (8,194 bytes) for
age and a four-byte endpoint. The optional frontier uses another 8,192
bytes plus a count. The long20 correction uses its existing 4 MiB table.
None of these arrays is transmitted.

On the pinned decoded events, there are 379,209 word completions and
1,519,043,366 nonzero vocabulary row visits at word training. These are
the repeat lookups and age calculations removed at source level. They
are not a count of machine instructions or measured seconds.

## Reproduce

Run at the repository root with GCC 14.2 on x86-64 Linux and Python 3.12.

```sh
python3 -m unittest research.shortest_x86.shared_prediction.test_shared_prediction
python3 -m research.shortest_x86.shared_prediction.audit
lean research/shortest_x86/shared_prediction/Sharing.lean
python3 -m research.shortest_x86.shared_prediction.counts SIGNALS
python3 -m research.shortest_x86.shared_prediction.bench OUT SEED SIGNALS
```

OUT must be fresh. SEED is the trusted 569,173-byte retrieval executable
whose hash is pinned in bench.py. SIGNALS is the expanded private Calgary
cache from suffix/screen.py. The seed supplies the existing geo and side
payloads. The benchmark regenerates both arithmetic streams and checks
their digests. It uses column layout, key 87 and long20 mask 1. The
executables, streams and private traces stay local.

The ledger counts 96 packed images on fixed payloads. The Lean minimum
applies to those measurements. It is not a proof about arbitrary layouts,
GCC or floating-point equivalence. The recorded full forecasts cover the
two winners and selected controls. Only the two stream finalists were
run as standalone executables. No held-out compression claim is made.

## Timing limits

Four alternating pairs on the first 1,048,576 neural decisions yielded
identical reported losses. The median one-thread probe CPU times were
15.38 seconds for the control and 15.18 for variant 43. This 1.3% difference
is small compared with run-to-run variation. See pairs.json for the raw
measurements. The separate full-trace probes took 236.82 and 388.19 wall
seconds respectively (232.28 and 344.23 CPU seconds) under different
concurrent loads. These timings do not establish a full-corpus speedup.
Build, encoding and replay timings are distinct from the byte objective.

The two independent replays used an empty working directory apart from
the executable, an empty environment and closed standard input. Both
returned all 3,141,622 bytes, matching the aggregate digest and all 14
file digests in manifest order. Raw 31 used 1,590.45 wall seconds,
1,368.73 CPU seconds and 798,756 KiB peak RSS. Long20 43 used 1,453.50
wall seconds, 1,268.10 CPU seconds and 803,008 KiB peak RSS. These
overlapping runs compare different stream filters.
