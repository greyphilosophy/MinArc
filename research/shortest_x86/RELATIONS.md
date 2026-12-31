# Round 12 · causal transformations

The target is the complete self-extracting ELF for the 14-file Calgary
manifest. The prediction layer sits after the round 11 Expert. Its original
learning state still receives the original probability and decoded label.
The correction has its own zero-initialized state and observes a label only
after the arithmetic decision. There is no serialized transform map.

## Search

[relation.h](relation.h) supplies five alternatives on the transformed
main-stream bytes. They are hypotheses about that stream, which has already
undergone preprocessing. In particular, occurrences of digit runs in raw
Calgary do not directly measure template opportunities here.

1. Match a six-byte anchor ending two symbols back. Bridge one substitution,
   insertion or deletion and predict from the adjusted reference.
2. Bucket decimal digits in a six-byte suffix, keeping every other literal.
   Predict the continuation from the last occurrence of that template.
3. Hash six modular byte differences. Translate the matched continuation
   by the difference between the two most recent bytes in the two contexts.
4. Model sparse bit errors relative to the incumbent, then the error of
   predicting the last error again. Index the correction by five error bits,
   three second-order bits and a confidence class.
5. Combine character class, recent exact bytes and modular differences
   into a common six-position context.

For the four reference models, use the predicted bit only while the decoded
prefix agrees. The reference table has 131,072 slots. A collision may hurt
prediction quality, but cannot change which prior labels the decoder sees.
The fifth, third and second alternatives can reuse a hashed continuation without
an exact key check. The correction is a bounded signed adjustment scaled by
the original probability times its complement. The reader computes the
indices itself. [Relations.lean](Relations.lean) proves reference bounds,
template classification, translation identities, second-order inversion,
joint-context projections, integer bounds and learning synchronization
conditional on exact arithmetic decoding. It does not verify the compiler
or prove the correctness of the entire machine-code decoder.

## Reproduction

Use the same dependencies as rounds 10 and 11 and the pinned 576,719,872-byte
teacher signal file from frontier.capture. The candidate inputs are the
reference cc580.zip, Calgary directory, and round 10 ELF. The build first
reproduces round 11 via the alignment optimization.

```sh
python relations.py bench cc580.zip calgary round10.run signals --receipt local.json --output round12.run
python relations.py check --receipt local.json
python relations.py check --history
python verify_frontier.py 12 round12.run calgary
python -m unittest test_families test_relations
```

The short proof checks the actual screen tie rule, all twelve complete prices
and an extension theorem given the earlier minimum. The history flag
regenerates the preceding Lean chain as well. The separate verifier forces
fresh native execution even if the optimizer found a previously verified
identical file.

## Measured search

A 262,144-decision prefix screened shifts 8, 11 and 14 per family.
The control and the best setting of each family took 11,976 bytes.
On ties we retained the larger shift, which makes smaller corrections.
Only the five screen survivors and the control are priced over the full
corpus. The other ten settings remain unclassified at full scale.

Every full stream was encoded and independently arithmetic-decoded
against 18,022,496 decisions. The recoder recomputes the relation from
decoded labels, with the unchanged Expert probability supplied from the
cache. The base payload had to match round 10 byte-for-byte. Each of
the twelve bootstrap CHECK builds reproduced the expected inner ELF,
including its entire packet. The aligned loader measures 1,648 bytes.
The depth-three loader serializes the 32 masks as big-endian digits
terminated by 66, which the builder rejects inside a mask. This loader
occupies 1,580 bytes. The repack checks that the coded suffix stays
byte-identical for every pair. The other fixed payloads occupy 61,760
bytes (37,783 seismic, 18,275 picture and 5,702 side information).

The winner reuses the depth-three replay recorded in [digit_replay.json](digit_replay.json).
It matches the executable SHA-256, original inner ELF digest, full output
digest and length. The benchmark also checks all 14 manifest entries
against the supplied corpus. No new full ELF execution is claimed for
losing alternatives. The minimum covers the measured finite menu and
the earlier certified frontier only.

| Predictor | Shift | Main | Packed reader and headers | Aligned ELF | Compact ELF | Delta |
|---|---:|---:|---:|---:|---:|---:|
| control | 0 | 497,190 | 12,968 | 573,566 | 573,498 | +0 |
| edits | 14 | 497,187 | 13,312 | 573,907 | 573,839 | +341 |
| templates | 11 | 497,281 | 13,230 | 573,919 | 573,851 | +353 |
| permutation | 11 | 497,262 | 13,256 | 573,926 | 573,858 | +360 |
| exceptions | 14 | 497,224 | 13,104 | 573,736 | 573,668 | +170 |
| joint | 14 | 497,195 | 13,287 | 573,890 | 573,822 | +324 |

Only the approximate match reduced the arithmetic stream. Three bytes
saved there cost 344 additional packed reader bytes. The best extension
was the error model, still 170 bytes behind the control.

The [receipt](round12.json) records 340.423 CPU seconds for the new work.
Screening cost 5.638, full trace validation and prediction 151.484,
recoding, checking and both reader builds 159.498, the round 12 Lean
proof 23.721 and final identity checks 0.082. The totals include child
user and system CPU and all losing trials. The repack reuses the recorded
recode statistics from its matching aligned row. Count the recode once.
The run used the previously captured teacher signals (1,721.868 CPU
seconds) and the previously completed winner replay (3,278.022 CPU seconds,
3,552.722 wall seconds, 757,532 KiB high-water RSS). Including those two
prior operations gives 5,340.313 CPU seconds. This excludes older frontier
searches, development and unit tests. The round 11 proof previously passed
separately. The history command reruns the combined proof from scratch.
