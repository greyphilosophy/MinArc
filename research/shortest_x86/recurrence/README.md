# Learning periodic corrections from Calgary residuals

The opt-in x86-64 search starts from the [overlapping suffix reader](../suffix/README.md).
Its control must rebuild byte for byte. It preserves the ordinary archive
format, the existing raw machine search and the unmodified incumbent option.

The incumbent remains smallest at **570,198 bytes**. The closest new
reader added 25 main bytes and 11 packed bytes. Even the best prefix gain
among mixer routes was only 1.316 bits. That ranking could not predict
the sign of the full-file change.

| Model | Main | Packed, columns | Total, columns | Total, alternate |
|---|---:|---:|---:|---:|
| Unmodified control | 495559 | 13270 | 570198 | 570208 |
| Residual, word 100 | 495559 | 13428 | 570356 | 570377 |
| Residual, word 240 | 495559 | 13426 | 570354 | 570377 |
| Residual, word 96 | 495559 | 13428 | 570356 | 570377 |
| Joint route, word 96 | 495584 | 13281 | 570234 | 570245 |
| Joint route, word 100 | 495584 | 13281 | 570234 | 570244 |

All totals include 61,369 fixed bytes. The accounting assigns 4,800
seismic bytes to the packed region, leaving 37,467 seismic bytes, 4,573
side bytes, 18,249 other payload bytes after overlap and 1,080 bytes
of framing and loader. The learned words, tables, initialization and
reader logic are charged through the linked and packed image. No selector,
external model or shared decoder is required. Arrays allocated at runtime
are distinct from stored bytes. Each selected filter uses 4,096 bytes
of weight storage and the joint routes add 512 bytes to the correction
bank. Every build checked the loader handoff. Each distinct main stream
underwent arithmetic readback. Only the winner has standalone evidence.

## Discovery and limits

1. On the first 131,072 decisions, sum signed errors separately for each
   phase of an eight-decision cycle. Repeat with signs reflected to the
   predicted minority symbol. Split the phases by sign and canonicalize
   each partition by assigning phase zero to bank zero.
2. Find the shortest repeating root of each routing word. The encoder
   expands a productive loop into eight bank choices at a time. The reader
   advances one phase for every decision, including implied bits. Equal
   cyclic futures merge. A matching current bit alone cannot justify a merge.
3. Project earlier outcomes or prediction misses onto their last zero,
   three or seven bits. Combine these suffixes with the phase and one,
   four or sixteen confidence bins. The low history register is closed
   under the update. Confidence binning is a modeling hypothesis.
4. Predict the minority probability as q + w q (1 - q). After decoding,
   adjust the weight by the residual divided by 128, 1024 or 8192 and
   clip it to ±7/8. One variant reflects both the weight and update for
   predicted ones. The original teacher learns from its own probabilities
   and the actual decoded bit. No corrections travel in a side file.
5. Synthesize C++ specializations and compile the x86-64 reader. A second
   family uses the learned phase directly in the hidden correction bank,
   crossing two learned words with five index expressions. These change
   mixer learning, so they require fresh causal forecasts from the cached
   inputs. Both families compete in two physical layouts by exact ELF size.

This is a finite grammar for phase generators and residual predictors.
It does not infer arbitrary x86 loops or merge general machine states.
Training and selection use Calgary. There is no held-out compression claim.

## Screening

The 576,719,872-byte input cache and regenerated 72,089,984-byte forecast
match the prior SHA-256 pins. The prefix screen ranks 432 filters on 524,288
decisions. Its best estimated saving was 4.058 bytes. Of the 24 finalists
scored on 18,022,496 decisions, the best estimated saving was 0.449 bytes.
These ideal scores include 8,064 implied decisions. Full arithmetic readback
omits them from coding and checks the other 18,014,432 decisions. The three
selected filters matched independent generated reader forecasts on the prefix.
All six filter images retained the same main stream length. The cheapest
added 156 packed bytes. Ten mixer routes were screened against the control
on the same prefix. The two best routed variants advanced to full pricing.

## Reproduction

Use a fresh directory on Linux x86-64 with GCC 14.2, Python 3.12 and Lean
4.19. INCUMBENT is the 570,198-byte PR 126 ELF, SIGNALS is the original
teacher cache and CALGARY holds the 14 files in research/calgary.sha256.
The bench command runs the pinned seed and locally built executables.
Only the final ELF is needed for extraction. Keep the work directory private.

```sh
python3 -m optimization.x86 recurrence bench NEW_DIRECTORY INCUMBENT SIGNALS CALGARY
python3 -m optimization.x86 recurrence audit
python3 -m unittest research.shortest_x86.recurrence.test_search
lean -DwarningAsError=true research/shortest_x86/recurrence/Recurrence.lean
lean -DwarningAsError=true research/shortest_x86/recurrence/Prices.lean
```

[Recurrence.lean](Recurrence.lean) proves loop expansion under a return
condition, state equivalence under matching observations and transitions,
modular phase and history projection, table bounds, XOR inversion, adaptive
round-trip given a local inverse, and attained non-regressing selection.
The executable audit regenerates the [Lean price table](Prices.lean) from
both ledgers and checks the screen selections and replay receipt. The
certificate covers the twelve fully priced images only. Floating point,
compiler behavior, trace provenance and Linux execution remain empirical.

## Costs and replay

| Stage | CPU seconds | Wall seconds |
|---|---:|---:|
| Extract cache, check inputs and regenerate forecasts | 178.303 | 181.578 |
| Two filter screens | 31.013 | 32.059 |
| Control and filter builds with arithmetic checks | 55.371 | 56.177 |
| Mixer prefix screen | 45.742 | 46.302 |
| Mixer builds with arithmetic checks | 326.170 | 335.117 |
| Filter differential test | 13.575 | 15.420 |
| Standalone replay | 1150.884 | 1166.754 |
| Compare output and rebuilt ELF | 0.083 | 0.085 |

The [receipts](evidence) sum to **1801.141 CPU seconds**. Tasks overlapped.
The setup and isolated replay used shell user and system times. Other
stages include parent CPU and waited children. The two price ledgers
include setup, stream generation, compilation, packing and handoff. Their
component costs are nested. Peak child RSS during those batches was
73,620 and 145,280 KiB respectively. This replay did not capture peak RSS.
The [prior replay](../suffix/native.json) of the identical image measured
757,656 KiB. The costs exclude producing the preexisting trace and seed,
downloads, development, ordinary tests, Lean checking and CI.

The pinned executable ran in an empty working directory with empty
environment and closed input via /dev/null, concurrently with search.
The rebuilt winner matched that executable byte for byte. Status was
zero with empty stderr. All 3,141,622 output bytes matched an independent
[Calgary copy](https://github.com/nabcouwer/calgary/tree/7b3c830357ea58c6a84731f3efccdcc2311882cf)
in manifest order after checking all 14 file hashes. The bench entry
point performs the same checks sequentially and writes a fresh price
proof to the work directory.
