# Causal association on the posterior word model

The 32-coordinate schedule won on full Calgary. Coordinate i retains
a coefficient of 1/2 + i/64 before the input and squash, ranging from
0.5 through 0.984375. The decoder generates this schedule without
a transmitted parameter table. The original retention was 0.75.

| Plan | Main | Packed at best | Columns | Other layout | Best minus control |
| --- | ---: | ---: | ---: | ---: | ---: |
| Posterior control | 493602 | 14474 | 569452 | 569445 | 0 |
| Shared successors | 493551 | 14564 | 569495 | 569484 | +39 |
| Recall with words | 493273 | 14779 | 569421 | 569438 | −24 |
| Clocks | 493552 | 14458 | 569379 | 569397 | −66 |
| Wider gated state | 493583 | 14510 | 569465 | 569462 | +17 |
| Context correction | 494177 | 14592 | 570138 | 570147 | +693 |
| All five | 493988 | 15067 | 570424 | 570439 | +979 |

Both layout columns give total standalone bytes. Each price adds 61,369
fixed bytes (42,267 GEO, 18,253 picture and 849 framing and other fixed
charges after packing). The 4,800-byte prefix handled by the outer packer
is accounted for by the inherited linker's packing convention.
The 4,096-slot posterior policy is unchanged. Source generation is shared
by the trace probe and the native decoder.

* Shared successors count matching pairs in the last four successor hashes
  of the previous word and the candidate's latest predecessor. Hashes
  intentionally alias into 8,192 buckets. Zero successor hashes are ignored.
* Recall adds a separate residual for the inherited age-discounted
  quantized state search over 512 positions per preceding byte.
* Clocks vary the recurrent coefficient by coordinate.
* Gated doubles width to 64 and interpolates the old state and proposal
  using the squashed learned byte row. It shares the existing online
  updates. This is a compact gate with no separate temporal backpropagation.
* Context learns correction terms from bit errors indexed by prefix,
  parenthesis state, punctuation distance threshold, previous uppercase
  letter and file class. The parenthesis flag follows the latest delimiter.
* Joint enables all switches. The schedule acts inside the gated proposal.

## Reproduce

Use the [suffix inputs](../suffix/README.md), including the pinned PR 99
seed and teacher signals. Use a fresh output directory on x86-64 Linux.
The experiment used Debian GCC 14.2. The CLI below prices all seven plans,
replays only the minimum with empty environment and no stdin, and writes
results.json, winner.run, native.json and verified.json. CPU includes the
driver and waited child processes. Input preparation is external.

```sh
python3 -m research.shortest_x86.association.run WORK SEED CALGARY SIGNALS
python3 -m research.shortest_x86.association.audit
python3 -m unittest research.shortest_x86.association.test_association
```

The last two commands check the committed evidence and a synthetic probe.
CI does not rerun Calgary. The measured table combines three batches with
the same input checks and 18,022,496 decisions, 8,064 inferred. Arithmetic
replay checks all coded outcomes. The witness check compares all 3,141,622
output bytes against the 14 manifest-verified files in order. Lean checks
discrete abstractions and the finite minimum on the submitted costs.
It does not verify generated machine code, floating point equivalence,
or optimality beyond these fourteen prices. The other 25
nonempty switch subsets are outside the experiment.

## Cost and replay

The three completed pricing batches took 3,220.097 CPU seconds including
setup, compilation, forecasts, recoding, packing and both layouts. The
winning native replay took 1,350.767 CPU seconds, 1,452.757 elapsed seconds
and 777,884 KiB peak child RSS. Successful work totals 4,570.864 CPU
seconds. Batches overlapped in wall time. The native receipt binds the
winning SHA-256 to the output digest and exact byte comparison.

The control and recall attempts with signal 9 consumed another 926.095
and 651.421 CPU seconds respectively. Recorded CPU therefore totals at
least 6,148.380 seconds. Initial failed setup, an earlier killed control
run, an out-of-space gated attempt, input preparation and CI have no
complete CPU receipts and are excluded. The gated retry is counted.
The recall price has no successful standalone receipt. Only the
winning clocks image is certified here as independently replayed.

## Resumable subset search

The original seven-plan experiment remains reproducible. To audit it
together with subsequent measurements, run from the repository root

```sh
python3 research/shortest_x86/frontier_cli.py association-subsets
python3 research/shortest_x86/frontier_cli.py association-subsets --limit 1 WORK SEED CALGARY SIGNALS
```

The second command needs the original benchmark inputs, Lean and a
dedicated trusted Linux work directory. It builds and executes native code.
Reuse WORK to resume. Each completed mask saves its smaller image and
publishes its JSON receipt last. Keep local images and corpus data private.
A model fingerprint covers the generated source and trie. The loader
checks both layout ledgers, matching forecast and decision counts, and
the saved image digest. A file lock prevents concurrent writers.

Bits 0 through 4 enable shared, recall, clocks, gated and context in order.
Zero denotes posterior and 31 denotes joint. For each mask the objective
is the smaller complete executable across both layouts. The queue tries
smaller subsets first. Within a size it estimates additive costs adjusted
by measured pair savings. For a fixed background B, the interaction is
cost(B+A) + cost(B+C) − cost(B) − cost(B+A+C). Positive values mean
savings beyond additivity. A rescue means neither addition alone saved
bytes but together they did. Estimates never eliminate candidates.

Each batch regenerates a Lean certificate and checks the winning native
receipt, replaying a new local winner if necessary. Coverage.lean checks
the measured minimum and the exact remaining queue membership. Only an
empty queue establishes the minimum over all 32 masks and 64 layouts.
The incremental CPU field sums successful new pricing jobs only. Native
verification, historical work, interrupted jobs and proof checks are separate.

### First additional pair

Recall + clocks (mask 6) cost 493,216 main + 14,786 packed + 61,369
fixed = 569,371 bytes with columns, or 569,386 without. The pair
saves 74 bytes over posterior, 16 less than the additive prediction.
It beats clocks alone by 8 bytes. Standalone replay reproduced all
3,141,622 bytes. Pricing consumed 436.275 CPU seconds and verification
1,393.828, with 783,164 KiB peak child RSS on replay. There are now
16 measured layouts and 48 outstanding.

### Clocks + gated

Mask 12 doubles the clock width to 64 and adds input-dependent gating.
Full Calgary cost 493,612 main + 14,516 packed + 61,369 fixed = 569,497
ordinary bytes or 569,500 with columns. Compared with clocks alone, the
main stream grew by 60 bytes and packing by 58. The additive estimate
was 569,396. Lean checks the −101 byte interaction using the cheaper
layout for each of the four masks. This changes priorities for larger
subsets without excluding any of them.

Pricing took 457.635 CPU seconds (460.002 elapsed). The losing pair
received arithmetic replay only. The 569,371-byte winner retains its
original standalone verification. Nine masks cover 18 layouts, leaving
23 masks and 46 layouts pending.

### Shared + clocks

Mask 5 cost 493,498 main + 14,582 packed + 61,369 fixed = 569,449
bytes on full Calgary. Columns cost 569,456. Relative to clocks alone,
shared successors saved 54 main bytes and added 124 packed bytes.
The 70-byte net increase exceeds the standalone shared penalty of
39 bytes by 31. This gives a −31 byte interaction.

Pricing and arithmetic replay used 369.050 CPU seconds (380.787 elapsed).
The losing image was not separately executed. The existing 569,371-byte
winner retained its verified native receipt. Ten masks cover 20 measured
layouts, leaving 22 masks and 44 layouts pending.

### Recall + gated

Mask 10 cost 493,289 main + 14,800 packed + 61,369 fixed = 569,458
bytes with columns on full Calgary. The ordinary layout cost 569,470.
Adding gated state to recall increased the stream by 16 bytes and the
packed component by 21. The 37-byte increase exceeded the 17-byte
gated penalty on posterior by 20 bytes, giving a −20 byte interaction.

Pricing and arithmetic replay used 519.919 CPU seconds (541.913 elapsed).
The losing pair received no separate native replay. The existing
569,371-byte winner retained its verified native receipt. Eleven masks
cover 22 measured layouts, leaving 21 masks and 42 layouts pending.

### Shared + recall

Mask 3 cost 493,226 main + 14,873 packed + 61,369 fixed = 569,468
bytes on full Calgary. Columns cost 569,479. Relative to recall alone,
shared successors saved 47 stream bytes and added 94 packed bytes.
The 47-byte net increase exceeds the shared penalty on posterior by
8 bytes, giving a −8 byte interaction.

Pricing and arithmetic replay used 406.743 CPU seconds (407.179 elapsed).
The losing pair received no separate native replay. The existing
569,371-byte winner retained its verified native receipt. Twelve masks
cover 24 measured layouts, leaving 20 masks and 40 layouts pending.

### Shared + gated

Mask 9 cost 493,578 main + 14,615 packed + 61,369 fixed = 569,562
bytes with columns on full Calgary. The ordinary layout cost 569,569.
Adding shared successors to gated saved 5 stream bytes and added 105
packed bytes. The increase of 100 exceeds the shared penalty on
posterior by 61 bytes, giving a −61 byte interaction.

The [width experiment](../width_tiers/README.md) separates two changes
bundled in the gated switch. Its w64_base trie matches gated and the
generated predictor differs only in the state update. Widening posterior
from 32 to 64 reduced the main stream from 493,602 to 493,456 bytes.
Gating then added 127 bytes, reaching 493,583. Compare streams here
because the width experiment prices four layouts per model. Its
569,278-byte winner is outside this two-layout subset certificate.

Pricing and arithmetic replay used 427.698 CPU seconds (429.088 elapsed).
The losing pair received no separate native replay. The 569,371-byte
subset winner retained its verified native receipt. Thirteen masks
cover 26 measured layouts, leaving 19 masks and 38 layouts pending.
