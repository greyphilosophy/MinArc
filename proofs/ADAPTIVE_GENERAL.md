# Adaptive General search

This revision extends [JX01](JOINT_GENERAL.md). It needs no filenames, known
image widths, pretrained models or outside dictionary. Rebuild the native
programs before use. Old readers reject route 7. Old routes are unchanged.
Use `--no-joint` to retain the earlier OCX1 competition alone.

## Three changes

* The move-to-front dictionary caches the last 255 distinct eligible words,
  exact runs of 4–48 ASCII letters. A reference is ESC followed by a one-based
  index into the pre-update list. ESC zero quotes a literal escape. New words
  are emitted literally. Both sides move each eligible word to the front
  and evict the tail. The existing route byte signals the dictionary. The
  actual transformed length and arithmetic stream include all escaping and
  references. New groups start empty.
* A content scan bridges identical raster strides across gaps of at most
  32 KiB when at least half of the gap is 00 or FF. It extends the edges
  in 1 KiB blocks under the same criterion without crossing another seed.
  Partial rows return to ordinary data. All ordinary bytes retain their
  original relative order. The 17-span limit still applies.
* The first 16 KiB of each group (or the whole group if smaller) are encoded
  with OCX1, PPM and the hybrid. For long groups, either challenger must
  improve on OCX1 by **more than 1%** to enable all three full prices.
  Otherwise only OCX1 runs at full length alongside literal and eligible
  raster alternatives. The same decision applies to the transformed finalist.
  Groups of at least 4 KiB also screen alternative representations where
  applicable. Numeric variants compete by sample PPM size. Ordinary variants
  compete by sample OCX1 size. Only the best strict improvement advances
  beside identity. A full transformed finalist must invert exactly.

The [Lean model](AdaptiveGeneral.lean) proves lookup, bounded state,
one-byte slots, distinct escape codes and synchronized word reconstruction.
It also proves row trimming, lossless split/reassembly, the 26-byte
break-even condition for eliminating two spans and one group, the prefix
screen inequality and a retained-cost fallback. Byte tokenization, native
arithmetic and the assumption that samples are representative remain outside
the proof. Screening can miss a full-stream winner. General retains the
original Joint 2, OCM1, OCX1 and literal alternatives, but does not run
the full previous JX01 search as an additional fallback.

## Benchmark protocol

Use the same raw concatenations as [the prior test](JOINT_GENERAL.md).
The Calgary and Canterbury streams share one image. Treat these as two
tests of context and alignment, with only one distinct picture. Directory
metadata is outside both comparisons.

```sh
bash core/build.sh
lean -DwarningAsError=true proofs/AdaptiveGeneral.lean
python3 -m unittest -v test_joint_general
mkdir ../adaptive-run
for n in Calgary Canterbury; do
    python3 research/bench_general_experts.py "../$n" "../adaptive-run/$n-old"
    python3 -m research.bench_joint "../$n" "../adaptive-run/$n-final"
done
python3 -m research.check_adaptive .. ../adaptive-run
```

The [receipts](../evidence/adaptive-general.json) include complete group
prices, screen decisions, installed bytes, CPU seconds, wall seconds,
peak process KiB and SHA-256 digests. The baseline is the merged #49
benchmark. Both unchanged control searches were rerun. The current estimate
adds the actual control CLI encode, the complete adaptive search including
pruned sample work and a second framing pass. Searches ran concurrently
under variable load. The CPU sum includes duplicate framing and is not
a single CLI wall measurement. Selector replay and independent comparisons
are separate from production CPU. The selector replay uses actual OCX1
and JX01 bytes and measured losing packet sizes. It must reproduce the
selected archive exactly. Both archives for each input are decoded by
the public CLI and compared externally with every source byte.

A clean build of the two changed programs took 94.17 CPU s, 101.63 wall s
and 324,416 KiB peak. Lean took 15.52 CPU s, 14.67 wall s and 464,576 KiB
peak. These are one-time costs. Unchanged dependencies and development
iterations are outside the benchmark. Python, system libraries, filesystem
allocation and optional tools are excluded from both installation counts.

## Results

| Bytes | Calgary | Canterbury |
|---|---:|---:|
| Input | 3,141,622 | 2,810,784 |
| #49 wire | 624,552 | 330,145 |
| Ordinary stream | 561,259 | 309,532 |
| Numeric stream | 42,086 | 0 |
| Raster stream | 20,009 | 20,213 |
| MNA1 header + frame | 88 | 88 |
| JX01 fixed fields including CRC | 13 | 13 |
| Span records | 40 | 24 |
| Group descriptors | 30 | 20 |
| New complete wire | 623,525 | 329,890 |
| Saved | 1,027 | 255 |

All arithmetic endings are counted. Both new wires and both controls passed
independent byte comparisons and SHA-256 checks. Both control archives were
identical to the prior OCX1 controls. Production selection reproduced both
new wires exactly.

The ordinary groups kept untransformed OCX1. Word references cost 365 and
316 extra bytes on the respective samples and did not advance. Hybrid sample
savings of 26/4,453 and 38/5,216 missed the threshold. Both raster groups
advanced all models and selected raster. The numeric group retained 16-tap
residuals with OCX1. Thus the gains came from changing the partition.
Combining the fragments saved 78 and 52 routing bytes. Ordinary streams
shrunk by 1,418 and 783 bytes while raster grew by 469 and 580 bytes.

| Installed bytes | #49 | New |
|---|---:|---:|
| Online reader including CLI and bank import | 80,920 | 85,056 |
| Default reader with Joint 2 support | 157,432 | 161,568 |
| Default encoder plus reader | 608,311 | 637,055 |
| Two archives plus one online reader | 1,035,617 | 1,038,471 |
| Two archives plus full installation | 1,563,008 | 1,590,470 |

The 1,282 archive bytes saved do not offset the 4,136-byte reader increase
or 28,744-byte installation increase for this pair. Neither winning packet
uses route 7, but the general reader is charged for supporting it.

| CPU seconds | Calgary | Canterbury |
|---|---:|---:|
| #49 staged encode | 1,436.90 | 1,215.22 |
| Rerun of nonregional alternatives | 496.78 | 446.34 |
| New native regional search | 263.31 | 231.99 |
| New extra framing | 0.04 | 0.02 |
| New staged encode | 760.13 | 678.35 |
| #49 decode | 160.17 | 207.93 |
| New decode | 220.99 | 147.36 |

The previous measurements come from the archived #49 run. Timing differences
are descriptive single-run observations. In particular there is no consistent
decode speedup across both inputs.
