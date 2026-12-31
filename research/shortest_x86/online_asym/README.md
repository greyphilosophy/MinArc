# Online asymmetric correction

This opt-in search uses the frozen 570,198-byte suffix reader from the
asymmetric experiment. It isolates the effect of learning at the output
of that expert. Other neural readers are outside this comparison.

The reader starts at zero. Fold a forecast p around 16383.5 to x, keeping
the high/low side. Select a cell by confidence bucket and context, with
either independent sides or shared weights. Apply a signed correction
to x, clamp to 0 through 32767 and unfold. Only after the bit is recovered,
add 65536 times the miss indicator minus (2q + 1) to that weight, where q
is the corrected folded forecast. Saturate at ±2^27. The original expert
still updates from its own probability. Inferred bits train both machines
without contributing to code length. No fitted weights, warmup samples,
side flags or external tables are shipped.

The five context choices are confidence alone, declining folded value,
position modulo eight, previous three bits, and previous three misses.
Bucket shifts are 10, 12 and 14. Rates are 22, 25, 28 and 31. The correction
is either weight divided by 2^(rate−14) or weight times (x+1) divided by
2^rate, rounded to nearest with ties toward positive infinity. All products
fit signed 64 bits. Signed right shift uses arithmetic shift on the target.
The screen evaluates all 240 combinations including tied and separate sides
on 18,022,496 events, 18,014,432 coded. Each bank advances its best separate
setting and the matched folded setting. Both layouts compete with the
control by complete image size, breaking ties by first occurrence.

## Full Calgary

| Context | Separate ideal bits saved | Folded ideal bits saved | Separate ELF bytes | Folded ELF bytes |
|---|---:|---:|---:|---:|
| Confidence | 6.41 | 10.83 | 570296 | 570276 |
| Direction | 50.90 | 65.28 | 570293 | 570276 |
| Phase | 18.48 | 14.62 | 570306 | 570311 |
| Bit history | 17.75 | 4.29 | 570310 | 570315 |
| Miss history | 2.12 | 1.68 | 570317 | 570312 |

The control is 495559 main + 13270 packed + 61369 fixed = 570198.
Direction with separate sides is 495553 + 13371 + 61369 = 570293.
The fixed charge covers 37467 seismic bytes, 4573 side bytes, 18249
other payload bytes after overlap and 1080 loader and framing bytes.
The packed region includes 4800 seismic bytes alongside the reader.
These are actual linked lengths. The 84-byte direction object includes
64 bytes of weights and 20 bytes of counters and scratch before compiler
optimization. State sizes for every trial are in evidence/screen.json.

Lean checks range, saturation, update direction, separation, locality and
prefix replay. CI compares Lean and C++ on 5120 steps and checks the
minimum and separate minimum over the measured ledger. This assumes the
recorded sizes. It proves no lower bound for unlinked settings, other
readers or arbitrary x86 programs. Selection uses the benchmark itself.

## Reproduction

Run from the repository root with a fresh work path, the pinned suffix
control, its cached four-byte forecasts and the matching suffix signals.
Use the existing x86 build dependencies and NumPy.

    python -m optimization.x86 online-asym WORK CONTROL FORECAST SIGNALS
    python -m research.shortest_x86.online_asym.rebuild SECOND_WORK CONTROL FORECAST CALGARY_DIRECTORY
    python -m optimization.x86 online-asym audit

The first command checks the original executable byte for byte, compares
524288 real expert records for each selected plan against the filter,
and checks arithmetic streams and inner images. The second independently
rebuilds the best separate image and executes it only after digest matching.
The audit uses committed receipts without requiring corpus data.

For the control use the same pinned native verifier from the repository root.

    python - <<'PY'
    from pathlib import Path
    from research.shortest_x86.recurrence.search import BASE
    from research.shortest_x86.champions.native import verify_pinned
    verify_pinned(Path('WORK/winner.run'), Path('CALGARY_DIRECTORY'),
                  Path('WORK/control.json'), 570198, BASE['sha'])
    PY

## Resource ledger

From existing cached inputs, screening took 61.83 s wall and 61.69 s CPU.
This is included in the 197.11 s wall and 200.64 s CPU search, including
compilation, probes, encoding, both layouts and checks. Parent and maximum
child RSS were 116436 and 239624 KiB respectively. The independent build
took another 9.90 s wall and 9.87 s CPU. Per-image timings are nested.
CPU includes parent and child user and system time within each recorded
stage. Historical cache production, tool installation and CI are excluded.

The winning executable matches the previously verified control at every
byte. Its existing recurrence receipt covers all 14 files and 3141622
output bytes (1150.884 CPU s and 1166.754 wall s for decoding).
The new separate reader rebuilt to the same digest independently.
The standalone learned reader reproduced all 3141622 bytes in an empty
directory with empty environment and null input (1006.84 wall s,
937.26 CPU s, 757656 KiB peak RSS). Seven interrupted runs
including the supplemental static comparison and fresh control consumed
3471.43 CPU s. All returned signal 9 with no output. These attempts are
recorded separately and provide no evidence of reconstruction.
The measured search, rebuild and all new native attempts total 4619.20 CPU s.
