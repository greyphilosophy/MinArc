# Standalone predictor synthesis

Run either command from the repository root with a fresh output directory
on Linux x86-64 with GCC and GNU binutils supporting -z nosectionheader.

    python3 -m optimization.x86 shtuka --generator CALGARY_DIR OUT
    python3 -m optimization.x86 generate-predictor PROFILE/predictor.json OUT
    lean -DwarningAsError=true OUT/Prices.lean
    OUT/generator.run > machine.bin

Both entries accept the 14-file manifest directory or a canonical recursive
futures checkpoint. The directory path first trains the predictor. Only
the standalone generator is priced. It takes no input and writes little-endian
u32 state count, row count and start ID, then 256 u32 counts per row, then
257 u16 values per state (row ID and one successor per byte), padded to four
bytes. Divide each count by its row sum. Training representatives are redundant.
This executable emits a machine. Encoding the corpus with that machine would
also require a coder and a residual stream.

## Grammar and Calgary result

The 3,141,622-byte manifest stream produced 990 states and 934 distributions.
Each form maps all 65,536 histories to IDs. Tree nodes split on successive
low bits until constant. Forecast forms recover states by interning the
current row paired with the vector of next forecasts. Two bytes erase the
initial history, so this captures every future. The explicit form stores a
row ID per state. Every form derives edges from shifted histories.

| Form | Best complete ELF bytes |
| --- | ---: |
| 0 flat forecast IDs | 120682 |
| 1 recursive forecast IDs with fresh IDs and references | 39733 |
| 2 recursive state IDs | 42032 |

Cross these with dense presence bits, sparse gaps or recursive occupied
intervals, four gamma count contexts (shared, column, previous count,
column with coarse previous count), two frequency limits (63 and 4095)
and GCC -Oz or -Os. Sparse mode uses the previous occupied count.
Every trial runs in a fresh directory with empty environment and closed
input and must match the canonical 1,465,288 bytes. The winner uses
recursive support, previous count, limit 63 and -Oz. Its 38,517-byte
packet and 1,216 other ELF bytes include all decoding logic and headers.
The local report records timings including compilation and execution from
the checkpoint, excluding training. Keep generated files private.

Generator.lean proves the recursive representation, consistency of shared
edge writes and preservation of forecasts under exact reconstruction.
Prices.lean proves an attained minimum for the measured charges. Tests bind
those charges to the ordered Cartesian ledger in calgary.json. Compiler,
linker, native execution and measurements are empirical. Different tools,
tree grammars or probability laws may produce smaller programs.

## Shared distribution rules

    python3 -m optimization.x86 shtuka --shared-rules CALGARY_DIR OUT
    python3 -m optimization.x86 generate-predictor --shared-rules PROFILE/predictor.json OUT

Both commands synthesize the same standalone format. The search uses the
winning history representation and adaptation limit above. It recursively
partitions the rows using the bit lengths of all 256 counts, including zero
for absent bytes. At each fork, two farthest-point seeds initialize up to
12 rounds of nearest-centroid assignment with fixed-point coordinates.
A constant or singleton group stops early. Prefixes of the five-bit labels
give four nested partitions. Only the arithmetic-coded labels travel in
the executable. Centroids, training data and discovery code stay on the host.

For each depth from 2 through 5, try dense and recursive support and six
laws for coding positive counts. The feature IDs in shared.json mean

* 2 uses the preceding count, capped at 16.
* 4 pools all positive counts in the group.
* 5 combines the group and preceding count capped at seven.
* 6 separates each group and byte.
* 7 selects a shared law by the running mean bit length of prior positive
  counts for that group and byte. Zero means unseen.
* 8 combines that mean with the preceding count capped at seven.

Every support decision learns separately by group and byte or interval.
Two compiler settings give 96 builds plus two recompiled baseline trials.
The search prices the whole ELF, including group choices and all remaining
count information. It does not optimize over arbitrary row partitions.
Rules.lean proves bounded updates, separation of dense support keys,
valid probability splits, replay given correctly nested arithmetic decisions,
and bounds on the learned mean. The row discovery heuristic and native
implementation are checked by execution. SharedPrices.lean covers the
measured ledger only.

On the same 3,141,622-byte Calgary stream the winning depth-four dense
feature 7 build (-Oz) used 35,711 packet bytes plus 1,251 other bytes.
The 16 groups contained 3,589 distinct occupied (group, byte) pairs over
38,175 positive cells. Thus 34,586 decisions could use an earlier positive
observation. All 98 outputs matched the original machine digest and replay
of the winner matched every transition over the stream. Search took 112.13
wall seconds and 49.09 CPU seconds including builds and checks, excluding
training. This saves 2,771 bytes of predictor description. No residual
stream was encoded.

## Relabeling and complete Calgary archives

    python3 -m optimization.x86 shtuka --relabel CALGARY_DIR OUT
    python3 -m optimization.x86 generate-predictor --relabel CALGARY_DIR OUT
    lean -DwarningAsError=true OUT/Witness.lean
    lean -DwarningAsError=true OUT/generator.lean
    lean -DwarningAsError=true OUT/archive.lean
    OUT/archive.run > joined.bin

Use either command with a fresh directory. A predictor.json checkpoint
instead of CALGARY_DIR runs only the generator search. Witness.lean is
emitted for the 990-state, 934-row format and requires old.hex and new.hex
beside it. Check the Lean files explicitly. Keep these local outputs private.

Start with the depth-four shared feature 7 plan. Reassign each row in order
to maximize the sum of log(group size + 1) and the independent smoothed
presence log likelihood across 256 bytes, less a penalty on absolute
bit-length error for occupied cells. Statistics include the current row
until reassignment. Update affected groups immediately. Restart from the
original partition for each of three penalty weights (0, 0.5, 1). Price
the initial partition and every one of 12 sweeps under both compiler flags.
Each ledger contains 74 slots, including any repeated assignments. The
smallest verified ELF wins independently for each task. The search does
not enumerate all assignments or compare arbitrary decoder programs.

For the manifest run, train on the joined bytes and encode a common rANS
residual once. The first two bytes are literal. A five-byte state precedes
the remaining stream. Scale cumulative count endpoints to 24 bits. The
reader regenerates the exact count model before decoding symbols. Each
archive contains the complete packet, stream, executable headers, output
length and decoding code. It emits the concatenation in research/calgary.sha256
order. The file names and split points are external to this benchmark.
The generator and archive are separate alternatives. Never add their sizes.

Relabel.lean proves the strict comparison criterion and the inverse rANS
symbol step before refill. The generated witness uses native_decide to
compare all count cells and history labels in the two packets. Price proofs
certify measured lists. Native compilation, arithmetic implementation,
normalization, verification and timing remain empirical. report.json includes
trial details, timings and hashes. Total search costs include training,
assignment updates, encoding, compilation and all native replays. The elapsed
times for those phases overlap the total. They exclude writing reports and
running Lean. Peak RSS is reported separately for parent and largest child.

### Full manifest measurement (GCC 14.2, binutils 2.44)

Both minima used sweep nine with zero magnitude penalty and -Oz. Of 934
rows, 286 changed assignment. Sweep six reproduced the earlier 36,192-byte
executable by SHA-256. Each set of 74 slots produced 38 distinct images.

| Component in bytes | Initial | Selected |
| --- | ---: | ---: |
| Predictor packet including labels | 35711 | 34916 |
| Generator overhead | 1251 | 1251 |
| Complete generator | 36962 | 36167 |
| Common rANS stream including bootstrap | 1254931 | 1254931 |
| Combined reader and ELF overhead | 1601 | 1601 |
| Complete joined-stream archive | 1292243 | 1291448 |

All outputs matched the original machine or 3,141,622 joined corpus bytes.
Search used 91.86 s wall, 18.51 s parent CPU and 71.04 s child CPU. Peak
RSS was 113,688 KiB for both parent and largest child. Winner archive replay
used 0.407 child CPU seconds. This experimental archive tests a static
predictor. It remains substantially larger than the neural compressor.
