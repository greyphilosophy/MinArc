# Progressive JPEG and bitmap prediction in General

This is a paired rerun of the same 27 byte streams from the
[image competition](IMAGE_MODELS.md). The control is the final tree of
[PR 56](https://github.com/greyphilosophy/MinArc/pull/56) at 06c5a83,
identical to the merge tree on main at daa6ffa. It includes the newer
[decoded-gradient learner](DECODED_GRADIENT.md). See the
[measurement ledger](../evidence/image-refinement.json) and
[Lean proofs](ImageRefinement.lean).

The selected archives total **2,179,010 bytes**. Seven are smaller and
20 match the control byte for byte. All 54 decoded files match the
originals. The paired control measures 2,211,686 bytes, 412 below the
earlier 2,212,098 result. The savings attributed to this change use
the fresh control.

## Default at PR 57 including automatic selection

[PR 57](https://github.com/greyphilosophy/MinArc/pull/57) landed during
the run. We replayed the additional automatic step on all 54 verified
members using the CLI and selector at fea88cb. Every decision retained
the prior member. Repacking produced **identical archives** on both sides.
The decoder path for these packets is unchanged. This preserves the
byte comparisons and finite archive minimum. See the additional
[receipts](../evidence/image-routing.json) and [Lean proof](ImageRouting.lean).

| All 27 with automatic selection | Control | Updated | Saved |
|---|---:|---:|---:|
| Archives alone | 2,211,686 | 2,179,010 | 32,676 |
| Reader for these archives | 189,762 | 202,050 | −12,288 |
| Archives and one reader | 2,401,448 | **2,381,060** | **20,388** |
| Default installation | 836,667 | 889,915 | −53,248 |
| Archives and one installation | **3,048,353** | 3,068,925 | −20,572 |

The larger CLI adds 1,477 bytes on both sides. The default encoder
also needs 36,170 bytes of source across eight Python modules for
automatic selection, including optional packet readers it can select.
These specific archives never call those modules on decode. The
installation includes the reader. All software charges use on-disk
file lengths on top of the same system prerequisites listed below.

The selection step used 1.4693 and 1.2348 CPU seconds respectively.
Adding this once gives **4,079.98 and 4,134.82** encode CPU seconds.
Decode cost remains **870.89 and 830.39** CPU seconds. The separate
replay took 4.61 CPU seconds overall, including the selection time,
setup, digest checks and repeated framing. The second routing audit
took 7.33 seconds, the additional Lean check 31.62 seconds and the
combined 12-test image and automatic selection suite 22.33 seconds.
The following sections isolate the image changes before that shared
CLI and routing update.

## New choices

* Mode 28 follows 8-bit progressive Huffman JPEG (SOF2). Separate first
  and refinement scans can revisit a band. The coder retains the original
  APP, COM, frame, table, restart-interval and scan headers in order. It
  predicts the source Huffman decisions, sign and amplitude bits, and
  correction bits from the current block, its west and north neighbours,
  the band and previous decisions. End-of-band runs and restarts are
  tracked across MCUs. AC correction bits skip zero-run positions.
  DC refinement extends the signed prefix. There is no pixel conversion.
* For 8-bit BI_RGB, mode 29 sorts all 256 index IDs by a brightness key
  from the preserved palette. Stable insertion keeps tied and unused
  entries distinct. The decoder rebuilds the inverse table from the
  header. A bitwise predictor uses earlier ranks, two-pixel and three-pixel
  contexts, neighbour votes and partial prefix matches. Counts for the
  opposite outcome are discounted after a change.
* For 24/32-bit BI_RGB, modes 29 and 30 first try copying the complete
  west or north pixel. An escape encodes the source bytes with forecasts
  from edges, channel differences and the two already decoded channels.
  Mode 30 reverses the order of red and blue, reduces the learning rate
  and ages counts earlier. The alpha byte remains exact. General tries
  these modes when at least one pixel in five repeats its west or north
  neighbour. This screen only uses encoder time. It adds no selector.

The existing mode byte and JX01 group bounds identify the inverse.
Every emitted candidate goes through an inverse and byte comparison
before pricing. The prior member wins ties. The image competition still
requires an eligible member of at most 8 MiB. The progressive route
supports one or three components, at most 128 scans and at most 524,288
blocks, subject to sampling and input-size checks. Arithmetic JPEG,
unsupported marker layouts, extra bytes after EOI and other declined
cases retain ordinary General compression. A new reader is needed only
for the new modes. Slim and the standalone Calgary SFX are unchanged.

## Workload and accounting

Each input is a separate single-frame archive at the default 8 MiB
setting. The two historical streams share a scanned page. The 25 images
include related conversions of the same artwork. The two progressive
JPEGs, palette sample and CAD examples were also used to develop the
models. The numbers describe this regression set. Generalization to new images remains unmeasured.

The 74 ordinary jobs generated all member packets afresh, including
discarded offers. The control evaluated 92 whole-image candidates and
the trial evaluated 105. Each evaluated three one-bit region patches.
The two versions share only the ordinary search and both pay its full
CPU cost. The measurement harness replays the actual packets
through the General member selector, runs the corresponding native
image competition, packs the archive and invokes a fresh public CLI
decoder. For the two longest streams we overlapped the work with
the ordinary search by starting from previous gradient packets.
The collector requires the freshly generated JX01 bytes and framed hashes
to match those packets and the member to win again. Their new reader
also ran concurrently on the newly generated control archives. Each
trial must match its control wire exactly before that decode can count.
Both sides are compared to the original bytes and SHA-256.

The cost of a new whole-image archive is 48 bytes for the MNA1 header,
40 for its frame, 31 for JX01, then the zlib-compressed side stream including
its four-byte length, and the terminated arithmetic stream. The side stream includes
the exact BMP padding, gaps and trailer where applicable. No weights,
training files or separate colour permutation are transmitted. Each row
records the source and archive hashes and all framed alternatives.
The price is the file length. Filesystem allocation, names, directory
entries and the delivery ZIP are outside this measure.

## Complete archives

| Stream set | Raw | Control | Selected | Saved | Wins |
|---|---:|---:|---:|---:|---:|
| Calgary | 3,141,622 | 622,288 | 622,288 | 0 | 0 |
| Canterbury | 2,810,784 | 328,858 | 328,858 | 0 | 0 |
| 13 JPEGs | 1,211,203 | 965,501 | 938,666 | 26,835 | 2 |
| 12 BMPs | 2,217,912 | 295,039 | 289,198 | 5,841 | 5 |
| All images | 3,429,115 | 1,260,540 | 1,227,864 | 32,676 | 7 |
| All 27 | 9,381,521 | 2,211,686 | 2,179,010 | 32,676 | 7 |

Every strict improvement below has 119 bytes of framing in addition to the side and arithmetic columns. All remaining archives retained their exact control bytes.

| Improved file | Mode | Side | Arithmetic | Control | Selected | Saved |
|---|---:|---:|---:|---:|---:|---:|
| 1593K3B.jpg | 28 | 483 | 62,410 | 71,408 | 63,012 | 8,396 |
| chart.bmp | 30 | 39 | 18,640 | 19,116 | 18,798 | 318 |
| impexp.bmp | 30 | 45 | 53,049 | 54,282 | 53,213 | 1,069 |
| nut.bmp | 29 | 39 | 63,992 | 68,328 | 64,150 | 4,178 |
| palette.bmp | 29 | 511 | 6,517 | 7,224 | 7,147 | 77 |
| slide.bmp | 30 | 43 | 3,196 | 3,557 | 3,358 | 199 |
| xfce-blue.jpg | 28 | 484 | 153,076 | 172,118 | 153,679 | 18,439 |

## One-time software charges before automatic selection

| Bytes | Control | Trial | Saved |
|---|---:|---:|---:|
| Native reader | 76,424 | 88,712 | -12,288 |
| Native encoder | 301,792 | 342,752 | -40,960 |
| Default reader | 188,285 | 200,573 | -12,288 |
| Default installation | 799,020 | 852,268 | -53,248 |
| All images and reader | 1,448,825 | 1,428,437 | 20,388 |
| All images and install | 2,059,560 | 2,080,132 | -20,572 |
| All 27 and reader | 2,399,971 | 2,379,583 | 20,388 |
| All 27 and install | 3,010,706 | 3,031,278 | -20,572 |

A negative saving is a cost. The full installation already includes the reader. Both use the same component list as the previous image ledger. The default reader includes joint_read, restore, the CLI and bank support. Linux x86-64, Python 3.12, the loader, zlib, the OpenMP runtime and the standard shared libraries are installed prerequisites. Build tools, research-only scripts and the corpus are outside the installed-program figures.

## CPU seconds before automatic selection

| Stream set | Shared search | Control encode | Trial encode | Control decode | Trial decode |
|---|---:|---:|---:|---:|---:|
| Calgary | 1,134.77 | 1,163.19 | 1,174.46 | 358.31 | 420.97 |
| Canterbury | 918.20 | 951.46 | 964.18 | 256.68 | 353.82 |
| 13 JPEGs | 756.23 | 793.95 | 797.09 | 42.17 | 28.63 |
| 12 BMPs | 1,105.86 | 1,169.92 | 1,197.85 | 213.73 | 26.96 |
| All images | 1,862.09 | 1,963.87 | 1,994.94 | 255.89 | 55.60 |
| All 27 | 3,915.07 | 4,078.52 | 4,133.58 | 870.89 | 830.39 |

The shared search is included once in each encode column. The historical streams use one CPU thread per candidate, as do the images. Independent candidates and files ran concurrently on a shared host. Wall time is recorded per job and is unsuitable for summing across parallel jobs. Decoder times include CLI startup. The underlying user and system CPU figures include child processes. Peak RSS is a process high-water mark in KiB. Host load changes these timings, especially for the unchanged streams.

| Additional detail | Control | Trial |
|---|---:|---:|
| Image search and framing CPU | 163.45 | 218.52 |
| Inverses already charged in search | 80.52 | 101.27 |
| Extra byte and digest checks | 0.48 | 1.11 |
| Peak encode process KiB | 274,560 | 274,560 |
| Peak decode process KiB | 273,024 | 168,672 |
| Changed encoder build CPU | 127.50 | 170.43 |
| Changed reader build CPU | 40.75 | 45.61 |

## Additional validation costs

The paired run used 5,999.90 CPU seconds for the shared search once,
both image searches, framing, both decodes and extra byte checks. The
25 images alone took 31.07 more CPU seconds to encode. Their decoder
time fell by 200.30 seconds, including 141.64 seconds on impexp.bmp.
The two unchanged historical streams varied by 159.80 CPU seconds in
the opposite direction. These are single observations under load.

Separate work is listed below in user plus system CPU seconds. The
changed helper builds above used GCC 14.2 with C++17, OpenMP, stripped
symbols, disabled floating point contraction, -O3 for the encoder and
-Os for the reader. The tests used Python 3.12.16.

| Check | CPU seconds |
|---|---:|
| Lean dependency and final certificate | 62.73 |
| 16 regression tests | 354.75 |
| 24 additional progressive JPEG round trips | 13.20 |
| Three independent full CLI encodes and decodes | 204.36 |
| Ledger collection and file audit, including retries | 16.06 |
| Timed development probes and earlier proof attempts, including failures | 388.87 |

The full CLI runs for 1593K3B.jpg, palette.bmp and nut.bmp regenerated
the staged archives byte for byte and restored the same originals.
The separate matrix used Pillow 13.0.0 to generate grayscale and colour
images, including 4:4:4, 4:2:2 and 4:2:0 sampling, odd dimensions and
restart intervals. All 24 passed native decoding. These extra tests are
outside the certified set. The CPU ledger covers codec and validation
work. It excludes preparing the fixtures, installing dependencies,
editing, packaging and repository operations.

## Certificate scope and reproduction

Lean checks segment interleaving, signed DC and AC refinement, plane
ordering, zero runs, end-of-band and grid bounds, exact palette ranking
even under duplicate colours, neighbour selection, channel order and
byte prefixes. It checks the measured complete archive minima for the
three sets and their Cartesian product and compares the two shared-reader
and installation prices. Rejected candidates, other segmentations, new
predictors and arbitrary programs are outside that finite claim.
Native parser and range coder behavior, hashes, timings and measured
lengths are empirical inputs. The checker ties the table to the receipts.

Use Lean 4.19 and a Linux x86-64 build. For exact reproduction use the measured tree at
`80e7fb5bfc9aacc660038b2b813274fc2df852c4` in a separate checkout.
Later CLI, controller and image changes affect installed sizes, routes and candidate lists. The ordinary receipt and proof
checks do not require the corpus.

```sh
build=$(mktemp -d)
mkdir "$build/proofs"
export LEAN_PATH="$build"
lean -DwarningAsError=true -o "$build/proofs/ImageModels.olean" proofs/ImageModels.lean
lean -DwarningAsError=true -o "$build/proofs/ImageRefinement.olean" proofs/ImageRefinement.lean
lean -DwarningAsError=true proofs/ImageRouting.lean
python3 research/check_refinement.py
python3 research/check_image_routing.py
bash core/build.sh
python3 -m unittest -v test_image_refinement test_image_models test_gradient test_joint_general test_general_weights test_arithmetic_fit test_automatic
python3 research/refinement_matrix.py
```

The final, optional interoperability matrix uses Pillow to generate
synthetic progressive test streams. For the paired corpus run, place
the [two historical streams](FLEX_FEEDBACK.md) beside a fresh lab
directory. The [fixture script](../research/image_fixtures.sh) requires
the listed package samples and ImageMagick and checks all 25 hashes.
The pinned control commit must be available locally. A fresh reproduction
can compute the ordinary stage first and skip the concurrency shortcut.

```sh
bash research/run_image_refinement.sh ../refinement-lab 2
```

This also replays the automatic selector on every measured member.
It checks the actual files, so compiler sizes and wire hashes must
match the reference environment. In a separate working copy,
`python3 -m research.collect_refinement ../refinement-lab` regenerates
the ledger and the Lean suffix. Recheck both afterwards.
