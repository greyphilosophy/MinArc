# Joint rate search in MinArc General

The smallest full Calgary archive in this experiment is **622,250 bytes**.
Canterbury reaches **328,784 bytes**. Both winners use three or four of the
six available context tables. The extra search saved 112 bytes across
the two files and used 111.20 CPU seconds. These are regression inputs.

## What is optimized

On an ordinary group of 32 KiB through 8 MiB, [the encoder](../core/joint.cpp)
keeps every existing offer and passes the best of the legacy mode 17
packets to [the joint rate search](../core/joint_src/geometry.h). Only the
six learning rates are fitted offline. The reader reconstructs all 4,712
offsets causally from the bit stream using the original
[integer learner](DECODED_GRADIENT.md). There are no external weights.

1. **Full curvature.** Use the six derivatives of the smooth recurrence.
   Let z be the log-odds derivative with respect to the rate numerators,
   including cross effects of previous updates. For each event accumulate
   (p−y)z and the whole symmetric matrix p(1−p)zzᵀ. Add 0.05 times
   (1 + diagonal) on each diagonal. Minimize the local quadratic approximately
   with 16 cyclic coordinate sweeps, projecting each coordinate into [0,255].
   Repeat three times, repricing rounded vectors. This is a damped Fisher
   approximation. The adaptive recurrence has additional second derivatives.
2. **Redundant dimensions.** At the last quadratic, solve again for each
   of the 64 subsets with other rates fixed to zero. Refit the surviving
   coordinates. Offer the lowest predicted loss among distinct reduced
   solutions. A zero rate leaves every offset in that bank zero. A dropped
   bank can still be useful on a different file.
3. **Low rank.** View the six rates as a 2 by 3 tensor. Test 64 pairs of
   integer row factors and refit three shared column factors by bounded
   coordinate sweeps. Each generated matrix has rank at most one.
   The dimension here is six rate parameters, not the offset table.
4. **Sensitivity and precision.** Try all 64 assignments of four-bit grid
   indices versus eight-bit literals. Test both neighboring quantizations
   per axis, clipping at endpoints. Score these with the full quadratic
   plus actual descriptor bits after repacking. This gives 4,096 proposals
   before repeated vectors are removed.
5. **Near-equivalent descriptions.** In the union of those three discrete
   families, find the shortest description within eight predicted bits
   of the best surrogate loss. Break ties by predicted loss, then rate
   vector. Also price the four best combined scores. Multiple proposals
   for the same rate vector use one arithmetic replay.

Every proposal selected for replay uses the integer learner and terminated
range coder over the **entire** ordinary group. Strictly smaller groups
replace the current winner. Other regions, the ordinary group header, and
the MNA1 header and frame are fully charged. In these two runs, the
near-equivalent offer repeated a previously priced vector.

## Reader format

JX01 mode 64 is reserved for route zero and width zero. Rebuild the
reader with `bash core/build.sh` to decode new winners. Existing mode 17
packets remain readable, including [legacy raster patches](JX_MODES.md). Mode 64 shares
the existing group mode byte. The rate descriptor begins with one tag.

| Tag | Remaining fields |
| --- | --- |
| 0–63 | Bit i selects an eight-bit literal for rate i. A clear bit selects a four-bit index in [0,1,2,3,4,5,6,7,8,9,10,12,16,24,32,64]. Fields are packed least-significant bits first with zero high padding. |
| 64–127 | Three column bytes u. Set a = (tag / 8) mod 8 with integer division, b = 1 + tag mod 8. Rates are the concatenation of au and bu. Reject products above 255. |
| 128–191 | One nonzero byte in bank order per set bit in the low six bits. Omitted rates are zero. |
| 192–255 | Invalid. |

Choose the shortest exact representation for each vector. Ties retain
the earlier representation in the order mode 17, sparse, rank one,
mixed precision. This is exact because these descriptions reconstruct
the same rates, so their arithmetic bodies are identical.

## Complete archive ledger

| Bytes | Calgary | Canterbury |
| --- | ---: | ---: |
| Source | 3,141,622 | 2,810,784 |
| Header and frame | 88 | 88 |
| JX01 span and group metadata | 83 | 57 |
| Numeric body | 42,086 | 0 |
| Raster patch | 19,511 | 19,714 |
| Ordinary arithmetic body with termination | 560,478 | 308,920 |
| Sparse description including tag | 4 | 5 |
| **Archive** | **622,250** | **328,784** |
| Previous archive | 622,288 | 328,858 |
| **Saved** | **38** | **74** |

| Ordinary group | Calgary | Canterbury |
| --- | --- | --- |
| Previous rates | 3, 0, 11, 10, 1, 26 | 0, 5, 13, 8, 7, 57 |
| Selected rates | 0, 0, 11, 14, 0, 37 | 0, 0, 15, 8, 5, 70 |
| Descriptor in hex | ac 0b 0e 25 | bc 0f 08 05 46 |
| Full trace events | 20,202,864 | 18,366,720 |
| Distinct vectors in the last local pool | 287 | 203 |
| New packets priced, including compact seed | 10 | 10 |

The first three coordinated continuous updates all lost to the compact
seed on Calgary. A neighboring vector chosen by the description-length
score won. On Canterbury the reduced subset won. The best rank-one offer
saved two bytes on each corpus compared with the old archive. Both
winners disabled the first two banks, which track bit position and the
teacher probability bin. The data support this choice on these two traces
only. The new arithmetic streams account for 109 bytes of the combined
gain and shorter descriptors for three.

## Verification and scope

[The Lean development](WeightGeometry.lean) covers the full Fisher
quadratic form and nonnegativity, projected coordinate descent under its
stated condition, disabled dimensions, rank-one minors and safe products,
field recovery and mixed precision pricing, shortest description inside
a loss band, and the attained minimum over the measured finalist prices.
The new root selection cannot increase its incumbent given those offers.
The integers in the algebraic lemmas represent quantities after clearing
denominators. The certificate takes the measured packet sizes as inputs.
It does not verify the C++ compiler, floating-point arithmetic, coder,
benchmark execution, or global optimality over the six-byte rate space.

[The experiment](../research/bench_geometry.py) authenticates the original
bytes, baseline wire and trace hashes against committed receipts, checks
every ordinary label, and reproduces the original arithmetic body with
the seed rates. It preserves all specialized groups, reruns the public
packer with the actual automatic selector, and decodes each selected
archive using the normal CLI. [An independent checker](../research/verify_geometry.cpp)
expands descriptors and reimplements the integer prediction and learning
steps. It shares the arithmetic coder, compares every body byte for byte,
and checks the winning group against the selected archive. The existing
controller checker enumerates every prefix split and every identity or
one-op page alternative, then decodes the composed V member.

The numerical certificate covers the six prior member prices, all such
splice and single-op page alternatives, and each fully priced additional
weight offer listed in [the ledger](../evidence/weight-geometry.json).
It excludes unpriced surrogate candidates, other groupings, alternative
chunkings and unrestricted programs.

## Reproduction

Use the [controller cache](CONTROLLER.md) for each corpus and the raw
mode 8 traces from [the calibration run](ARITHMETIC_FIT.md). The benchmark
directory must contain Calgary, Canterbury, their .events files, and
the two -fit directories with their original wire files. Use GCC 14.2,
Python 3.12 with NumPy, and the pinned Lean 4.19.0 on little-endian Linux.

```sh
bash core/build.sh
export OMP_NUM_THREADS=1 OMP_STACKSIZE=32M OPENBLAS_NUM_THREADS=1
d=../bench
g++ -std=c++17 -O3 -ffp-contract=off -fopenmp -s research/geometry_replay.cpp -lz -o "$d/replay"
g++ -std=c++17 -O3 -ffp-contract=off -fopenmp -s research/verify_geometry.cpp -lz -o "$d/verify"
for n in Calgary Canterbury
do
  python3 -m research.bench_geometry "$d" "$n"
  python3 -m research.check_geometry "$d" "$n"
done
python3 -m research.check_geometry "$d"
lean -DwarningAsError=true proofs/WeightGeometry.lean
python3 -m unittest -v test_geometry
```
## Costs and reconstruction

Both selected archives decoded byte for byte and matched the original
SHA-256 digests. All 20 independent rate replays and 33,442 individual
page alternatives passed. The ledger records hashes and per-stage wall
times, CPU seconds and high-water memory. Both the original controls
and the new searches used the complete concatenations, one 8 MiB chunk
and one thread per job on shared Linux x86-64 hardware.

| CPU seconds | Calgary | Canterbury |
| --- | ---: | ---: |
| Prior native competition, including region patches | 1,163.192 | 951.458 |
| New proposals, including trace reads and candidate output | 60.752 | 50.452 |
| Packet assembly, automatic selection and framing | 1.685 | 0.965 |
| **Staged encode** | 1,225.629 | 1,002.875 |
| Public CLI decode | 480.739 | 414.093 |
| Byte comparison and restored digest | 0.086 | 0.120 |
| **Encode, decode and compare** | 1,706.455 | 1,417.087 |
| Trace validation | 1.661 | 2.392 |
| Independent model replay | 45.355 | 31.103 |
| Splice and shallow page audit | 30.914 | 17.018 |
| **Including audits** | 1,784.385 | 1,467.600 |
| Encode with the later image-stage timing substituted | 1,236.899 | 1,015.597 |

The staged runs use the measured native offers from the [controller](CONTROLLER.md)
at 9b696ea. They replay only the new work, keep the unchanged regional
payloads, and run fresh CLI decodes. All losing fits are charged in
their respective stages. The final row substitutes the observed
CPU time for the byte-identical image stage from [the progressive
image update](IMAGE_REFINEMENT.md). It is a separate estimate. Wall times
from overlapping jobs cannot be summed into a cold encode time.

| Resource | Calgary | Canterbury |
| --- | ---: | ---: |
| New search wall seconds | 300.223 | 167.397 |
| Fresh decode wall seconds | 1310.712 | 1228.668 |
| Largest encode process RSS, KiB | 274,560 | 274,176 |
| New search RSS, KiB | 82,160 | 74,140 |
| Largest decoder child RSS, KiB | 169,348 | 168,912 |

During measurement, the image update landed on main at e5e3c48. Both
control wires retained their hashes. The benchmark binaries before that
integration measured 342,760 encoder bytes and 76,424 reader bytes.
The integrated build below includes progressive image support on both
sides. Its ordinary learner and mode 64 format are unchanged.

| Installed bytes | Integrated baseline | With joint rate search | Change |
| --- | ---: | ---: | ---: |
| Native encoder | 342,752 | 375,528 | +32,776 |
| Native reader | 88,712 | 88,712 | +0 |
| Reader including shared CLI files | 203,033 | 203,033 | +0 |
| Default installation including encoder | 895,323 | 928,099 | +32,776 |

The two archives total 951,034 bytes. Charging one installed reader gives
1,154,067 bytes, compared with 1,154,179 previously.
Charging the full installation once gives 1,879,133 versus
1,846,469 bytes. The archives shrink while the encoder
distribution grows. The controller ledger used an earlier CLI. Both installed totals
include the same extra 983 bytes for the optional Walsh switch in the
current CLI. Installed costs follow the controller file list and
exclude the operating system, interpreter, compiler, loader, shared
libraries, bytecode caches, optional packages and research tools. Build,
proof checks and unit tests are development costs outside the codec timings.

## Reproduction

Use the [controller cache](CONTROLLER.md) for each corpus and the raw
mode 8 traces from [the calibration run](ARITHMETIC_FIT.md). The benchmark
directory must contain Calgary, Canterbury, their .events files, and
the two -fit directories with their original wire files. Use GCC 14.2,
Python 3.12 with NumPy, and the pinned Lean 4.19.0 on little-endian Linux.

```sh
bash core/build.sh
export OMP_NUM_THREADS=1 OMP_STACKSIZE=32M OPENBLAS_NUM_THREADS=1
d=../bench
g++ -std=c++17 -O3 -ffp-contract=off -fopenmp -s research/geometry_replay.cpp -lz -o "$d/replay"
g++ -std=c++17 -O3 -ffp-contract=off -fopenmp -s research/verify_geometry.cpp -lz -o "$d/verify"
for n in Calgary Canterbury
do
  python3 -m research.bench_geometry "$d" "$n"
  python3 -m research.check_geometry "$d" "$n"
done
python3 -m research.check_geometry "$d"
lean -DwarningAsError=true proofs/WeightGeometry.lean
python3 -m unittest -v test_geometry
```
