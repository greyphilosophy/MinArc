# JX01 gradient and raster identifiers

The two branches forked at `25254e5`. PR #55 used 17 for decoded-gradient
learning. PR #56 originally used 17 for raster patches and reconciled the
two formats in `06c5a83` by looking at each group's width. Both PRs are
on main. This change reserves a distinct ID for new raster streams.

## Wire contract

| Group mode | Span width | Decoder |
|---|---|---|
| 0–4 | Existing constraints | Original streams, literal or basic raster |
| 5–16 | 0 | Previous calibration models |
| 17 | 0 | Six rate bytes and the decoded-gradient stream |
| 17 (legacy) or 41 | 8–1024, dividing the group length | Raster patch predictor |
| 18–40 | 0 | Whole-image models |
| 64 or 65 | 0 | Rate geometry or confidence dynamics |

For modes above 4 the route must be zero and the declared length must
equal the group length. Width one denotes numeric data and admits none
of these extended modes. Values 42–63 and 66–255 remain invalid.
The plan contains the widths. Each nonzero span has its own group, then
one final group gathers all ordinary spans when present.

The [mode definitions](../core/joint_src/modes.h) normalize legacy raster
17 before decoder selection. No payload sniffing or retry is needed.
Each new patch replaces one mode byte in the ten-byte group header.
The compressed data and raw CRC stay unchanged. The MNA1 member digest
covers the mode byte and must be recomputed by the writer. A tie keeps
the prior packet byte for byte, even if it contains legacy 17. Existing
archives need no migration. Older readers reject 41, so rebuild both
helpers with `bash core/build.sh` before distributing new archives.
Slim and standalone executables are unaffected.

## Checked properties

[Lean](JXModes.lean) models extended dispatch after common size checks.
It proves agreement on every previous ID, exact conditions for selecting
either algorithm, preservation of mixed group order and payloads, and
reconstruction conditional on the prior inverses. It also proves constant
framing cost and the minimum over four fixed-plan combinations. Native
parsing, arithmetic coding, measured sizes and hashes are tested externally.

```sh
bash core/build.sh
lean -DwarningAsError=true proofs/JXModes.lean
OMP_NUM_THREADS=1 python3 -m unittest -v test_gradient test_image_models \
  test_image_refinement test_color_channels test_geometry.WeightGeometry.test_invalid \
  test_geometry.WeightGeometry.test_integrated test_dynamics.LearningDynamics.test_public_reader_rejects_malformed
```

## Full-corpus comparison

| Archive bytes | #53 | Gradient only | Patch only | Both on main | Both with 41 |
|---|---:|---:|---:|---:|---:|
| Calgary | 622,922 | 622,786 | 622,424 | 622,288 | 622,288 |
| Canterbury | 329,470 | 329,357 | 328,971 | 328,858 | 328,858 |

The fixed plans let the two groups improve independently. Relative to #53
the savings are 634 and 612 bytes. The ID change itself saves zero bytes.
These are development inputs. The comparison isolates #55 and #56.
[Later mode 65 results](LEARNING_DYNAMICS.md) remain smaller at 621,806
and 328,243 bytes. Those searches are outside this four-choice minimum.

| Included bytes | Calgary | Canterbury |
|---|---:|---:|
| MNA1 header and frame | 88 | 88 |
| JX01 header, plan and group headers | 83 | 57 |
| Unchanged numeric payload | 42,086 | 0 |
| Raster patch stream | 19,511 | 19,714 |
| Rate descriptor | 6 | 6 |
| Ordinary arithmetic stream | 560,514 | 308,993 |

## Measurement method

The [receipts](../evidence/jx-modes.json) compare unmodified `c5c9ea6` with
this patch. The General sources were identical at `0dd4040`. Both builds
used x86-64 Linux, GCC 14.2.0 and the flags in `core/build.sh`. Each file
used one 8 MiB chunk, one thread and no external dictionary. Concurrent
jobs shared the machine. These single measurements cannot establish a
speed difference.

The staged run starts from the [#55 winners](../evidence/decoded-gradient.json).
It verifies the input and archive SHA-256 values before charging the recorded
search, framing and outer selection costs once. The added cost covers a
fresh raster search, its inverse check, selection and MNA1 packaging. The
unchanged ordinary group was checked byte for byte. Substituting #53's
ordinary group and reframing reproduced the [#56 hashes](../evidence/image-models.json).

With the original raw file and matching #55 MNA1 archive, run this in
each built checkout, using a fresh output directory per file and build.

```sh
OMP_NUM_THREADS=1 python3 -m research.bench_images "$raw" "$gradient_archive" "$out"
```

For timing, the encoding portion of that harness and the public CLI
decode ran separately. The decoder received independently assembled
bytes from the hash-checked gradient and later raster streams. Both
the native image search and the full staged pack had to reproduce those
bytes. The extra native cross-check and byte-comparison CPU are reported
separately. No compilation, setup, historical validation reruns or test
suite costs are charged to the codec.

The stripped reader helper measured 92,808 bytes in both builds.
Including the CLI, bank module and restore helper gives a 208,222-byte
reader and 1,159,368 bytes with the two archives. The stripped encoder
helper grew from 400,112 to 404,208 bytes. Using the same component list
as #56, the default installation grew from 917,277 to 921,373 bytes.
Charging that installation once gives 1,872,519 bytes with both archives.

## CPU seconds

| Corpus and build | Inherited encode | Added encode | Staged encode | Decode |
|---|---:|---:|---:|---:|
| Calgary, main | 1040.744 | 58.269 | 1099.012 | 101.751 |
| Calgary, patched | 1040.744 | 47.770 | 1088.513 | 287.844 |
| Canterbury, main | 885.383 | 68.740 | 954.123 | 141.754 |
| Canterbury, patched | 885.383 | 33.861 | 919.244 | 305.742 |

All four outputs matched the full input bytes and SHA-256. The only
differences between each pair of archives were the mode byte and
the corresponding member digest. Wall times and peak memory are in
the receipts.
