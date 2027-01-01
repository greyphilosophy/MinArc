# Automatic Hurwitz selection in General

General runs this screen after its previous member comparison. The
existing automatic policy controls eligibility. Use `--no-hurwitz` for
the previous default, `--no-auto` to disable automatic searches, or
`--hurwitz` for the full seven-mode menu. The explicit menu bypasses the
screen. No changes to the decoder, default chunk size or Slim are needed.

## Decision and safety

1. Skip when the member is shorter than 16 bytes, exceeds 8 MiB, or
   already fits in six bytes or at most one sixteenth of the input size.
2. Examine up to 4,096 initial bytes. Count adjacent pairs beyond their
   first occurrence. Skip unless at least one eighth are repeats.
3. If at least half the adjacent pairs consist of equal bytes, try
   modes 7 and 4 (all byte votes and run only). Otherwise try modes 2
   and 3 (distance and distance with vocabulary).
4. For larger members encode only the prefix with both modes. Extend
   just the smaller probe, and only when the projected bytes beat the
   incumbent. Ties between probes favor the first. For smaller members
   measure both complete packets directly.
5. Keep the incumbent unless the complete tagged packet is strictly
   smaller and decodes exactly. A replay mismatch stops encoding.

The one-eighth, one-half and one-sixteenth cutoffs are heuristics.
A change of content after the prefix, a strong incumbent, or a winning
mode outside the shortlist can hide savings. The measured search is
not exhaustive. [Automatic.lean](Automatic.lean) bounds the encoder
calls, proves the menu restriction and conditional selection safety,
and proves archive non-increase for a fixed member partition with shared
48-byte header and 40-byte frames. It checks the recorded fixture sizes.
Replay correctness is established by byte comparisons in the encoder
and benchmark. Lean takes the verification flag and measured sizes as
inputs. No theorem claims that the prefix predicts the suffix.

## Reproduction and costs

Build with `bash core/build.sh`. From the repository root run

```sh
python3 -m research.shortest_x86.hurwitz.auto_bench
python3 -m research.shortest_x86.hurwitz.auto_bench CALGARY
python3 -m unittest research.shortest_x86.hurwitz.test_auto test_automatic
bash research/shortest_x86/hurwitz/check.sh
```

CALGARY is the manifest-order concatenation. The second command also
accepts a directory of existing base, auto and full CLI outputs and JSON
receipts as its last argument. See the [full Calgary receipts](auto-calgary.json). [Fixture receipts](automatic.json) give input and
output hashes, helper size, per-case CPU, wall time, peak process RSS,
and trial sizes. All counts below include full independent archives.

| Inputs | Previous | Automatic | All seven |
|---|---:|---:|---:|
| Six development cases from PR 193 | 5,085 | 4,908 | 4,908 |
| Six held-out cases | 8,066 | 7,854 | 7,837 |
| Total bytes | 13,151 | 12,762 | 12,745 |
| Encode CPU seconds | 17.210 | 15.226 | 15.096 |
| Encode wall seconds | 15.751 | 14.157 | 13.870 |
| Decode CPU seconds | 3.835 | 3.026 | 1.970 |
| Decode wall seconds | 2.439 | 1.517 | 0.623 |

The screen ran 14 complete encodes versus 84 for the full menu.
Six wins included replay. Screen CPU was 0.134 seconds including child
processes, nested in the totals. Peak process RSS reached 273,920 KiB
for each policy. One thread, default 8 MiB chunks, GCC 14.2. These
single runs under concurrent load do not establish a speedup.
The 18,752-byte installed helper already ships with PR 193. No model
or decision metadata is added beyond each winning MNAC member's
one-byte tag, one-byte mask and terminated payload. The savings would
not cover shipping that helper separately for this batch.

Automatic search captured 389 of 406 available bytes on these cases.
It missed 12 on the held-out C header and 5 on sparse input. These
held-out results were measured after fixing the thresholds. No tuning
was done on them. The screen does not charge a forecast as a real win.

The CLI's `hurwitz_screen` list reports each final comparison separately
from the earlier `auto` stages. It includes raw, prior and selected sizes
excluding shared framing, mode/size pairs for probes and full trials,
reason, CPU and elapsed nanoseconds. `hurwitz_saved` is the sum of actual
member savings. Top-level timing includes this stage.

## Calgary

All three runs recovered all 3,141,622 bytes. The previous default
and both search policies produced byte-identical 621,806-byte archives.
The 621,718-byte incumbent already beat the two 4,096-byte prefix
projections (2,358 and 2,498 bytes on the prefix). The automatic stage
spent 0.0104 CPU seconds including probes and no full Hurwitz trials.

| One thread, concurrent jobs | Encode CPU s | Encode wall s | Decode CPU s | Decode wall s | Peak KiB |
|---|---:|---:|---:|---:|---:|
| Previous default | 310.899 | 314.996 | 92.283 | 92.359 | 274688 |
| Automatic | 333.074 | 336.387 | 90.596 | 90.618 | 274560 |
| All seven | 333.472 | 335.126 | 90.284 | 90.287 | 274560 |

The baseline started on the parent revision before the screen was
enabled. To reproduce it from this branch use `--no-hurwitz`. All
measurements precede the reporting fix for winning member-offer rows.
That fix does not change encoding or decoding. Timings exclude the
build, proof checks and CI. Receipts report peak process RSS, not
the sum across simultaneous processes.
