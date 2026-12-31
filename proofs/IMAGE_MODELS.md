# Image models in MinArc General

New raster patches use [mode 41](JX_MODES.md). The reader still dispatches
historical mode 17 by span width. Width zero selects
the [six-rate learner](DECODED_GRADIENT.md), while a valid raster width
selects the image patch. Both groups can occur in the same JX01 packet.
The measurements below use the indicated pre-integration baseline.

General saved **156,804 bytes on 25 images** and 997 more on the two
historical streams. On all 27 archives, the saving is **140,196 bytes with
one shared default reader**. If the two historical streams are the entire
workload, the smaller parent reader still wins by 16,608 bytes.

The baseline is General at [25254e5](https://github.com/greyphilosophy/MinArc/commit/25254e510192a2562d74224b60ddfdd1a876f583).
Each source gets its own default 8 MiB MNA1 archive with a single frame.
See the [full measurements](../evidence/image-models.json) and
[Lean certificate](ImageModels.lean). These results apply to General.
The separate self-extracting Calgary program is unchanged.

## Complete archive bytes

| Input | Raw | Parent | Selected | Saved | Improved |
|---|---:|---:|---:|---:|---:|
| Calgary | 3,141,622 | 622,922 | 622,424 | 498 | 1/1 |
| Canterbury | 2,810,784 | 329,470 | 328,971 | 499 | 1/1 |
| JPEG | 1,211,203 | 1,085,069 | 965,511 | 119,558 | 11/13 |
| BMP | 2,217,912 | 332,438 | 295,192 | 37,246 | 6/12 |
| **All images** | **3,429,115** | **1,417,507** | **1,260,703** | **156,804** | **17/25** |
| **All inputs** | **9,381,521** | **2,369,899** | **2,212,098** | **157,801** | **19/27** |

All 27 selected archives passed public CLI decompression, byte comparison
and SHA-256 verification. The eight ties retained the parent wire exactly.
Both progressive JPEGs, two CAD bitmaps, a chart, a palette image, the
padded sample and a slide kept their previous packets. The 11 baseline
JPEGs selected mode 27. Four texture BMPs selected mode 23 and both
one-bit BMPs selected mode 24.

The two historical streams include the same 513,216-byte scanned page.
Their gains reflect different boundaries around that page. Calgary's
216-byte-wide region went from 20,009 to 19,511 bytes, Canterbury's from
20,213 to 19,714. Their other compressed groups retained their prices.
The two distinct one-bit BMPs saved 1,541 and 188 bytes including headers.

The image sample contains package examples and deterministic conversions.
It includes the ten exploratory files and fifteen additional files.
The latter went from 569,650 to 504,510 bytes with ten wins. Some images
are related encodings of the same artwork. Treat the figures as measured
engineering results on a small sample. They do not estimate performance on
independent camera collections.

## Five extensions and their limits

1. General uses file signatures and validated BMP geometry or JPEG syntax
   on complete members up to 8 MiB. It also reads widths from the winning
   regional plan. It preserves opaque metadata, gaps, padding, palette,
   unused bits, fourth channel and trailing BMP bytes. A file crossing a
   chunk boundary has no guaranteed specialized offer. Unsupported
   encodings can still use the ordinary General competition.
2. For uncompressed BI_RGB, modes 18–20 encode 8-bit indices or 24/32-bit
   channels in stored order. Modes 21–23 decorrelate the first three
   channels into green and two centered modular differences. Predict from
   the left, upper and upper-left samples with a clamped gradient. Fold
   modular errors and model their bits with gradient and channel contexts.
3. Modes 25–27 track the original baseline Huffman scan with one or three
   components in frame order. Mode 27 also uses nonzero counts and
   neighboring quantized coefficients to predict code paths and amplitude
   bits. Keep stuffing, alignment and restart behavior. No pixel conversion
   or requantization enters the JPEG path. Progressive and multiple scans,
   extra bytes after EOI and unsupported marker layouts decline.
4. Fixed weights serve as controls. Modes 20, 23, 26 and 27 learn online
   with deterministic integer log odds, a sigmoid table and bounded
   updates after the decoded bit. Both sides recreate the same weights.
   There is no transmitted network or training set.
5. Mode 41 (originally 17) replaces a packed raster group only on a strict win.
   A 13-bit key indexes up to 256 past eight-row strips. Weighted Hamming
   distance supplies two extra features to the raster mixer. Mode 24 uses
   the model on one-bit BI_RGB rows with stride at least eight bytes.
   Dictionary history resets with each group and costs no archive bytes.

General runs the new competition after selecting the ordinary member.
The existing literal fallback always remains eligible. An old reader
cannot decode the new modes. Rebuild both helpers. The existing
`--no-joint`, `--no-experts` and `--general-only` options disable this search.

## What the online learner contributed

The following cumulative comparison reuses measured packet sizes. Each
row retains every previous choice. The attribution depends on the order.
The last row adds whole one-bit BMPs, whose mode includes patch matching.
The independent mode 17 patch on a BMP was also priced and lost to mode 24.

| Choices available for the 25 images | Complete bytes | Additional saving |
|---|---:|---:|
| Parent | 1,417,507 | |
| Fixed BMP modes 18, 19, 21, 22 and fixed JPEG mode 25 | 1,317,780 | 99,727 |
| Add learned modes 20, 23 and 26 | 1,292,857 | 24,923 |
| Add learned coefficient and amplitude contexts in mode 27 | 1,262,432 | 30,425 |
| Add one-bit mode 24 | 1,260,703 | 1,729 |

## Overhead and CPU

Every price includes the 48-byte header and 40-byte frame with digests.
The total outer framing is 2,376 bytes. Each new whole-image JX01 member
adds 31 bytes for its header, CRC, plan and group record. For the 17
whole-image wins this gives 2,023 framing bytes including MNA1, 33,440
side bytes including length fields and zlib streams, and 828,696 arithmetic
bytes including termination. The remaining eight archives retain all
their original bytes. Calgary has 171 total framing bytes plus streams
42,086, 19,511 and 560,656. Canterbury has 145 plus 19,714 and 309,112.
There is no extra selector byte when the incumbent wins.

| Linux x86-64 installation or workload | Parent | Current | Saved |
|---|---:|---:|---:|
| Native joint reader alone | 60,024 | 76,424 | −16,400 |
| Default reader including CLI, bank support and legacy restore | 169,760 | 187,365 | −17,605 |
| Full default encoder and reader installation | 719,007 | 793,996 | −74,989 |
| Historical streams and one reader | 1,122,152 | 1,138,760 | −16,608 |
| 25 images and one reader | 1,587,267 | 1,448,068 | 139,199 |
| All archives and one reader | 2,539,659 | 2,399,463 | 140,196 |
| All archives and one full installation | 3,088,906 | 3,006,094 | 82,812 |

Reader and full installation are alternative charges. Both use the same
[component policy as the parent](ARITHMETIC_FIT.md). The full install
already includes the reader. Installed Python 3.12, the OS, loader,
standard shared libraries, OpenMP and zlib are assumed available. The
ledger excludes those shared prerequisites, filesystem allocation, file
names and directory metadata, development tools and benchmark evidence.
No static executable is implied.

| CPU seconds | Parent encode | Image stage | Staged encode | Parent decode | Selected decode |
|---|---:|---:|---:|---:|---:|
| Calgary | 997.74 | 32.65 | 1,030.40 | 173.65 | 305.82 |
| Canterbury | 847.52 | 33.30 | 880.82 | 206.34 | 295.69 |
| JPEG | 479.45 | 24.21 | 503.66 | 75.46 | 33.21 |
| BMP | 762.73 | 54.65 | 817.38 | 169.33 | 174.99 |
| All images | 1,242.18 | 78.86 | 1,321.04 | 244.79 | 208.20 |
| **All inputs** | **3,087.44** | **144.81** | **3,232.26** | **624.78** | **809.70** |

The parent CLI encoded and decoded the 25 image controls from scratch.
For Calgary and Canterbury we reused the parent packets and charged the
[recorded parent CPU](../evidence/arithmetic-fit.json) after matching
source and wire hashes. All 27 new stages ran on the real winning parent
packets. The harness calls the production image competition and framing
code, then starts a fresh public decoder. Both passes through framing are
charged conservatively. The new stage includes 71.63 CPU seconds checking
92 whole-image and three regional inverse operations before selection.
Final byte comparison and hashing used another 0.216 CPU seconds. Peak
reported process RSS was 274,432 KiB for parent encoding and 273,024 KiB
for selected decoding. Per-file receipts record process peaks and elapsed
times. Concurrent jobs shared the host. Summing wall times would overstate
elapsed time.

The historical CPU figures come from different runs. In particular, the
new reader also decoded the unchanged historical parent archives exactly
in 319.47 and 242.18 CPU seconds during a fallback run started before the
encoder build finished. That run is recorded only as a compatibility
check. Its outputs were excluded from selection. The timing differences
are too variable to attribute to the new modes alone.

Separate one-time costs in CPU seconds were 97.37 and 32.66 for the
changed native encoder and reader builds (GCC 14.2), 38.55 for Lean 4.19,
1.56 for receipt assembly and checking, 6.69 for regenerating the image
fixtures, 14.03 for four image tests and 221.46 for seven regression tests.
Two additional uncached CLI round trips used 49.17 CPU seconds. They
matched the staged archives exactly for texture3.jpg and texture1.bmp.
These validation jobs are outside normal compression and decompression.

## Certificate and reproduction

Lean proves BMP row bounds and padding inversion, color and residual
inversion, JPEG amplitude, DC and stuffing identities, causal block
references, mixer clipping, update direction and synchronization, patch
history, directory and distance properties, and finite selection.
Each measured row includes the parent and all distinct complete prices.
The theorem proves attainability and a lower bound for the sum over any
combination of those rows. The checker compares Lean inputs to the ledger,
recomputes overhead, and can recheck the actual archives. The formal model
takes measured sizes as inputs. C++ parsing, zlib, the entropy coder and
timing are outside the proof. Untried partitions, different file groupings,
other architectures and arbitrary programs are outside the minimum.

From the repository root, the receipt check and proof need no source images.

```sh
python3 research/check_images.py
lean -DwarningAsError=true proofs/ImageModels.lean
bash core/build.sh
python3 -m unittest -v test_image_models test_joint_general test_general_weights test_arithmetic_fit
```

For a fresh run prepare Calgary and Canterbury in the order defined in
[the corpus experiment](FLEX_FEEDBACK.md). Use a fresh lab directory,
a parent checkout, and the installed samples named in the fixture script
(ImageMagick 7.1.1-43). Regeneration checks all 25 hashes. Use the recorded
source hashes if package versions differ. These commands recompute the
parent streams too. The collector keeps historical CPU charges for the
two standard streams to match the published comparison.

```sh
lab=../image-lab
mkdir -p "$lab/base" "$lab/trial"
bash research/image_fixtures.sh "$lab/sources"
git worktree add --detach "$lab/control" 25254e510192a2562d74224b60ddfdd1a876f583
bash "$lab/control/core/build.sh"
for src in ../Calgary ../Canterbury "$lab"/sources/*; do
    name=$(basename "$src")
    dest="$lab/base/$name"
    mkdir "$dest"
    python3 "$lab/control/minarc.py" compress "$src" "$dest/wire" -j1 > "$dest/compress.json"
    python3 "$lab/control/minarc.py" decompress "$dest/wire" "$dest/out" -j1 > "$dest/decompress.json"
    cmp "$src" "$dest/out"
    python3 -m research.bench_images "$src" "$dest/wire" "$lab/trial/$name" 2> "$lab/$name.trial.log"
done
python3 research/check_images.py --lab "$lab"
```

The last check requires matching the recorded native build sizes and
wire hashes. The optional `python3 research/collect_images.py "$lab"`
rewrites the measurement JSON and the generated Lean table. Run it only
in a working copy where you intend to regenerate both, then check Lean
again. The checked-in results exclude the source images.
