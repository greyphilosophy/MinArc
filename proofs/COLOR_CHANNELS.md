# Predicting across color channels in General

General can now use an already decoded channel as a predictor for the next one.
The image stage keeps the original byte stream and header semantics. It uses
the existing one-byte JX01 mode field to choose the inverse. The candidates
are optional and the previous winner retains ties. Rebuild the native tools
with `bash core/build.sh` before reading new modes.

| Mode | Input | Additional prediction |
|---|---|---|
| 31 | Baseline JPEG | Use the signed size of the second component's AC coefficient to predict the third at the same frequency. |
| 32 | Baseline JPEG | Add MCU activity from the first component and occupancy of the second to the Huffman contexts. |
| 33 | Baseline JPEG | Give the 14 non-DC coefficients on the horizontal and vertical axes separate amplitude weights. |
| 34 | Progressive JPEG | Condition on the first component's current coefficient grid. |
| 35 | Progressive JPEG | Use both the first component and the other color component as they stand at that point in the scan history. |
| 36 | Indexed BI_RGB | Start from stable brightness order and chain palette IDs by nearest unused RGB color. Preserve equal colors as distinct IDs. |
| 37–38 | 24-bit BI_RGB | Visit green, blue minus green and red minus green as planes. Use either activity from the preceding plane or local residual activity. |
| 39–40 | 24-bit BI_RGB | Start from red or blue and code two successive differences with the preceding plane available. |

Baseline cross-component modes require three components and one block per
MCU in each of the last two components. The progressive contexts require
three equally sampled 1×1 grids. They use zeros for coefficients the
decoder has yet to visit. Component order comes from the source frame.
The encoder still preserves the exact Huffman decisions, alignment bits,
stuffing, restart markers and opaque metadata. There is no pixel conversion.

For indexed input, mode 36 requires space for all 256 entries. Its decoder
can recover the complete permutation from the unchanged header. True-color
planes use one terminated arithmetic stream and a signed residual byte per
input byte during prediction. Right and lower neighbors are used only from
a completed plane. The encoder keeps the cheaper screen search on graphics
where at least one pixel in five repeats a west or north neighbor. The
remaining 24-bit inputs get the new plane competition. The existing 32-bit
and monochrome paths keep their prior candidates.

## Measured results

| Input set | Previous bytes | Selected bytes | Saved | Wins |
|---|---:|---:|---:|---:|
| Baseline JPEG (11) | 721,975 | 717,363 | 4,612 | 11 |
| Progressive JPEG (2) | 216,691 | 216,419 | 272 | 2 |
| 24-bit BMP with plane offers (4) | 133,842 | 132,129 | 1,713 | 4 |
| Indexed BMP (1) | 7,147 | 7,056 | 91 | 1 |
| Other BMPs (7) | 148,209 | 148,209 | 0 | 0 |
| All images (25) | 1,227,864 | 1,221,176 | 6,688 | 18 |

| Image | Mode | Previous bytes | Selected bytes | Saved |
|---|---:|---:|---:|---:|
| 1593K3B.jpg | 34 | 63,012 | 63,007 | 5 |
| beamer2thesis.jpg | 32 | 16,362 | 15,638 | 724 |
| china.jpg | 31 | 168,496 | 167,947 | 549 |
| d12.jpg | 31 | 19,279 | 19,226 | 53 |
| flower.jpg | 31 | 116,090 | 115,830 | 260 |
| grace_hopper.jpg | 32 | 52,914 | 52,716 | 198 |
| logopolito.jpg | 33 | 210,468 | 209,901 | 567 |
| palette.bmp | 36 | 7,147 | 7,056 | 91 |
| salome_interface04.jpg | 33 | 108,658 | 106,523 | 2,135 |
| texture.bmp | 39 | 79,976 | 79,169 | 807 |
| texture.jpg | 31 | 18,823 | 18,816 | 7 |
| texture1.bmp | 37 | 22,882 | 22,517 | 365 |
| texture1.jpg | 32 | 3,824 | 3,799 | 25 |
| texture2.jpg | 32 | 4,183 | 4,091 | 92 |
| texture3.bmp | 39 | 12,999 | 12,716 | 283 |
| texture3.jpg | 31 | 2,878 | 2,876 | 2 |
| tiny.bmp | 40 | 17,985 | 17,727 | 258 |
| xfce-blue.jpg | 35 | 153,679 | 153,412 | 267 |

## Software and CPU

On this Linux x86-64 build the stripped native encoder grew from 342,752
to 350,944 bytes. The native reader stayed at 88,712 bytes. The assembly
changed, so an updated reader is still required. The component list uses
the previous image ledger plus the current CLI and the nine automatic
selection modules including the controller.

| Charge in bytes | Previous | Updated | Saved |
|---|---:|---:|---:|
| Reader for these files | 203,033 | 203,033 | 0 |
| Default installation | 895,323 | 903,515 | −8,192 |
| 25 archives and one reader | 1,430,897 | 1,424,209 | 6,688 |
| 25 archives and one full installation | 2,123,187 | 2,124,691 | -1,504 |

The installed-program measure counts files on disk. It excludes Linux,
Python, zlib, OpenMP, shared system libraries and optional research code.
It charges the reader once when distributing a batch. The full installation
already includes the reader.

The new stage consumed **198.99 CPU seconds** including candidate inverses,
ordinary packet replay, automatic selection and framing. The new decoder
used **52.84 CPU seconds** for the selected archives and **49.63**
for their predecessors. The latter is a compatibility test using the
new reader. User and system CPU include child processes. Independent
jobs ran concurrently on a shared host. The changed helper builds used
242.11 CPU seconds with GCC 14.2, -O3 for joint and -Os for joint_read.

The ordinary packets came from the previous image benchmark. Their
recorded CPU charge was 1,862.09 seconds.
Including that charge once gives **2,061.08**
encode CPU seconds on a staged basis. This is a cost estimate using
measurements from two runs. It excludes the separate legacy replay,
fixture verification, build and test work. There is no wall-time
speedup claim.

## Scope

The [ledger](../evidence/color-channels.json) lists every additional offer
as mode, member length including JX01, compressed side length with its
prefix, and terminated arithmetic length. Whole-image overhead is 48 bytes
for MNA1, 40 for the frame and 31 for JX01. No weights or palette map are
stored separately. The encoder runs the inverse before pricing each
candidate. The test also decodes the final archive and the previous
archive through the updated CLI and compares both outputs with each
source and its SHA-256.

The [Lean file](ColorChannels.lean) covers centered difference chains,
plane order, grid bounds, chroma order, palette swaps, frequency banks
and the finite minimum over these image choices. The native C++ code,
file hashes, measurements and completeness of the candidate logs are
checked empirically. This sample was used to develop the models. It
contains two progressive JPEGs, one palette sample and related images.
The search result only applies to the recorded inputs and model choices.

## Validation and replay

Build the repo with GCC 14.2 on Linux x86-64. Run from the project root.
Pillow is only used for the extra JPEG matrix. The standard tests use
synthetic byte streams and exercise malformed data and fallback paths.

```sh
bash core/build.sh
python3 -m unittest -v test_image_models test_image_refinement test_color_channels
python3 research/refinement_matrix.py
python3 research/check_color.py
bash proofs/check-v1.sh
```

For a fresh bench, first prepare a separate copy of the
[PR 58 benchmark](IMAGE_REFINEMENT.md) at commit
`80e7fb5bfc9aacc660038b2b813274fc2df852c4` and follow its instructions
to create the lab. Keep the underlying sources, ordinary packets and
selected archives. Then from this revision run the following commands
with a fresh output directory on the same filesystem as the lab.

```sh
python3 -m research.bench_color ../refinement-lab ../color-run 4
python3 research/check_color.py --lab ../refinement-lab --run ../color-run
```

The first command checks retained ordinary packets against all recorded
digests. It feeds them to the normal member selector, runs the production
image search and automatic controller, then records the measurements in
`../color-run/rows.json`. The second checks the recorded wires, sources,
legacy round trips and price logs. Processor times vary by run.
