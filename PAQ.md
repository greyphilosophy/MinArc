# PAQ-inspired General candidates

Compared [PAQ8PX at 397df34](https://github.com/hxim/paq8px/tree/397df34707fc33a6522038c611ed306484616ea4/src)
with MinArc f70745c. These are independent MIT implementations of selected
ideas. No GPL source, trained parameters, or PAQ archive compatibility.

| PAQ8PX area | MinArc overlap or addition |
|---|---|
| Normal, word, character group, sparse, match, record | Existing online_model.h and general_experts.h cover suffixes, words, classes, skips, matches and exact periods. Added masked byte history and lag scoring by smoothed absolute error over 1–128 bytes. |
| DMC forest | Added one bounded dynamic Markov graph. Split frequent edges of shared successors, with a 262144-node cap. |
| Nest, XML, table | Added a 63-level bounded delimiter stack, quoted-string escapes, parent word, field number and column contexts. No XML parser. |
| Chart, indirect | Added successor histories indexed by a previous byte or byte pair. |
| Linear prediction, similarity | Added slope and neighboring-column estimates. These are short integer predictors, not PAQ's full regression or similarity search. |
| Mixing and calibration | Existing outcome/experts.h, outcome/refine.h and joint_src/predict.h supply related mechanisms. OCP1 learns a correction using bit position, prefix, confidence, match and context depth. |
| Audio, executable, EOL, Base64, Base85 | OCF1 tries byte deltas at three strides on RIFF/WAVE, relative branch normalization on ELF/MZ, CRLF folding and canonical unwrapped encodings. |
| Image and JPEG | Existing joint_src/image_* handles raster and JPEG cases. No new pixel model. |
| Remaining gaps | Full DMC forest, sparse match continuation, dedicated audio predictors, LSTM, architecture-specific instruction models, recursive block segmentation and CD, DEC Alpha, GIF/LZW, MRB, PNG, RLE, TAR and embedded DEFLATE reconstruction remain outside this change. |

## Format and cost boundary

General only, opt-in, ordinary framed chunks from 4096 through 67108864 bytes.
The existing 48-byte header and 40-byte frame stay unchanged. Each candidate
competes after the existing member searches. A winning packet needs a new reader.

* OCP1 uses the OCM1 layout with a distinct magic, little-endian raw length and
  CRC32, then a terminated arithmetic stream. No weights are transmitted. The
  original teacher learns independently from the decoded bits. The encoder also
  computes a discarded teacher stream. Both native readers restart per member.
* OCF1 stores four magic bytes, one mode byte and one complete zlib stream.
  Modes 0 through 7 are CRLF, Base64, RFC 1924-style Base85, Ascii85, x86
  branches, and deltas at strides 1, 2 and 4. Armor requires canonical replay
  and at most 1 MiB. The outer frame provides lengths and integrity checks.
* The Lean theorem covers local selection with unchanged framing. It does not
  certify the predictors, global optimality or a self-extracting executable.
  The General reader is shared. With GCC 14.2 and core/build.sh flags, stripped
  joint_read grew from 92808 to 96904 bytes and online from 51776 to 80448.
  The Python filter module and dispatch are also shared distribution costs.

## Smoke benchmark

Linux x86-64, GCC 14.2, one thread, 8 MiB chunks, separate files, no tuning.
Compared `compress -j 1 --no-joint` with the same command plus `--paq`.
The joint search is isolated out of both arms. These small samples do not
establish gains against the full default search or on Calgary. Each decompression
was checked against its source. CPU and elapsed seconds are noisy under shared
load. Peak RSS is in KiB, as measured by wait4 for each CLI process tree.

| Input | Before | With flag | Encode CPU/wall/RSS before → after | Decode CPU/wall/RSS before → after |
|---|---:|---:|---|---|
| text | 5413 | 5412 | 6.494/6.536/273920 → 7.169/7.400/273920 | 1.175/1.181/158492 → 0.773/0.863/157724 |
| binary | 5317 | 5280 | 8.945/8.990/273920 → 5.307/5.316/273920 | 1.620/1.634/158608 → 0.555/0.574/157596 |
| mixed | 4231 | 4216 | 4.224/4.248/273920 → 9.933/10.011/273920 | 1.850/1.854/158492 → 0.726/0.729/157724 |
| repeat | 122 | 122 | 5.212/5.352/273920 → 3.371/3.421/273920 | 0.960/0.967/158492 → 1.414/1.426/158492 |
| noise | 16473 | 16473 | 2.572/2.590/273920 → 3.172/3.196/273920 | 0.404/0.405/15100 → 0.257/0.260/15104 |
| records | 1363 | 1363 | 6.111/6.139/273920 → 9.786/9.841/273920 | 1.964/1.976/158492 → 2.068/2.076/158492 |
| nest | 568 | 401 | 7.070/7.136/273920 → 5.606/5.632/273920 | 0.568/0.584/158364 → 0.953/0.958/157596 |
| armor | 6242 | 6104 | 4.557/4.684/273920 → 4.445/4.472/273920 | 0.823/0.848/158492 → 0.191/0.195/15104 |

Input label, bytes and SHA-256

```
text 16384 abc35252962a8918c2264d0743c4112e6f95bc34419d5e4e261bb11cc12a1f6d
binary 16384 8e57e8fa97ad9c41526a9624942534c024319c3954dc492feec5e342ab4d4f50
mixed 16384 de5021ddbcb76eba81b88a918c356fc499ea9b4a1d01953216b8f2709ade76db
repeat 16384 04c3e1f9deec6287302dc7162006174cddfa2431fbbc83d9b23312782da1dc9e
noise 16384 c7a9d93f578038051e316d81e041558ce08fc28c0f34f9e77e680d6783fcb465
records 16377 b12dc7766cbe14c1be5854dadf2afa5cb1f3df6e1c580da77f79ca3f447864a5
nest 14820 095655600416e80f7adf1b423dfb91395f1d19215d0701ca5e3c53074dbc6a4f
armor 8000 43570e60584e7800762e8229a66c2ef7fa6dbfddcd3958a4b5a63167215004af
```
