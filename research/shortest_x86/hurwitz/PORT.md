# Adaptive Hurwitz predictors on two readers

## Compact x86-64 neural experiment

The [cross4096 compact control](../predictive/COMPACT.md) uses the
unpartitioned model, rows, a single initializer and section collection.
The rebuilt 569,148-byte ELF has the same hash as the published executable.
Every trial uses this exact layout. The teacher receives the original
outcomes, including 8,064 implied bits, in the same order. Only the final
15-bit probability sent to the arithmetic coder changes.

For each byte the prefix list, previous matching continuation and run
survival models from [rank.h](rank.h) vote down the binary prefix tree.
At each node subtract the zero-child votes from the one-child votes.
Bit 3 optionally adds a signed high-bit vote at the root. Its weight
starts at zero, trains on the completed byte and is indexed by the previous
byte. Its magnitude is 32 times the estimated probability of its zigzag
rank rounded down. The post-mixer adds this signed vote difference times
the distance to the nearer probability endpoint, divided by 1024 with
truncation toward zero. The neural program transmits no weight vector.
The transformed-byte history is zero-initialized storage bound to the
fixed cross4096 trace length. It is never used by General.

| Mask | Features | Stream | Packed reader | Total ELF |
|---:|---|---:|---:|---:|
| 0 | Original | 493761 | 14018 | 569148 |
| 1 | Word prefix | 493759 | 14581 | 569709 |
| 2 | Distance | 493756 | 14584 | 569709 |
| 3 | Word prefix and distance | 493755 | 14663 | 569787 |
| 4 | Runs | 493764 | 14554 | 569687 |
| 7 | All byte votes | 493759 | 14735 | 569863 |
| 8 | Online weights | 493761 | 14484 | 569614 |
| 15 | All votes | 493759 | 14844 | 569972 |

Every row includes 61,369 additional fixed bytes under the compact
reader convention. The [full Calgary sweep](neural.json) used the pinned
forecast and checked arithmetic recovery of all 18,014,432 coded bits
plus implied outcomes and each packed-to-inner handoff. Pricing took
56.210 CPU seconds, 51.010 wall seconds and 173,952 KiB peak process RSS.
This excludes generating the existing checkpoint, standalone execution,
development builds, tests, and proofs. Only mask 3 is selected for a new
standalone check. It had the smallest arithmetic stream. Running the
other challengers as native programs is outside this measurement.

From the repository root on Linux x86-64, use GCC 14.2 and the pinned
[partition checkpoint](../neural_groups/inputs.sha256). BENCH is its
directory. OUT must be a new directory. CALGARY is the manifest-order
concatenation. No private corpus or forecast goes into the repository.

```sh
python3 -m optimization.x86 hurwitz-neural OUT BENCH
python3 -m research.shortest_x86.hurwitz.native OUT/3.run CALGARY
bash research/shortest_x86/hurwitz/check.sh
```

[Port.lean](Port.lean) bounds the votes, signed product and adjusted
probability. It distinguishes the neural coder's low interval for one
from General's low interval for zero. Given valid code points and shared
implied bits, decoder and teacher advance together. Lean checks complete
prices over the eight measured rows. The theorem assumes the recorded
sizes, valid frame sequence and deterministic transitions. It does not
verify the compiler, native range renormalization or other masks.

## MinArc General

The exhaustive `--hurwitz` search runs after ordinary member competition. Each
candidate uses the existing binary context reader with the same rank
tables, a 16-bit history and no delta. General uses bit 3 to send
256 pre-trained three-bit zigzag ranks in the arithmetic stream using
the existing adaptive weight splits. The decoder does not train on
future bytes. No Calgary data or neural checkpoint is needed.

MNAC inherits MNAB. Tag 0x03, a one-byte mask and the terminated stream
occupy the existing checksummed member. The archive header stays 48
bytes and each frame 40 bytes. Masks are 1, 2, 3, 4, 7, 8 and 15.
The reader checks the mode, member size, bounded reads, final code and
exact stream consumption. The encoder reconstructs every prospective
winner before replacing the old member. Ties keep the original bytes.
Larger members bypass the search. Earlier revisions reject the new tag.
The [automatic shortlist](AUTOMATIC.md) and the exhaustive menu both leave Slim unchanged.

Run `python3 -m research.shortest_x86.hurwitz.general_bench` after
`bash core/build.sh`. The [paired CLI receipts](general.json) include
both complete archives and both decodes on one thread with 8 MiB chunks.
These are illustrative checks on a periodic development sample and five
additional inputs, not an estimate of expected compression on new data.

| Input | Default | With search |
|---|---:|---:|
| Periodic, 75 bytes | 164 | 102 |
| CONTRIBUTING.md | 1074 | 1055 |
| Binary ramp | 97 | 97 |
| Mixed records | 1245 | 1245 |
| Byte runs | 368 | 272 |
| Seeded noise | 2137 | 2137 |

The six separate archives total 5,085 and 4,908 bytes. Compression CPU
increased from 7.680 to 9.946 seconds. Decode CPU was 2.561 and 1.218
seconds respectively. Peak process RSS reached 273,920 KiB in both
sweeps. The shared helper adds 18,752 installed bytes on this build
in addition to Python dispatch. Its cost exceeds these sample savings
if shipped once with this batch. The non-regression theorem covers
archive bytes under an installed reader. It does not bound CPU costs.
