# Packed plan-23 readers

The measured minimum is **571,232 bytes** on Calgary (14 files, 3,141,622
bytes in manifest order). The control is the 571,239-byte shared reader.
This command is opt-in. It does not change the General archive format.

| Stored part | Control | Selected |
|---|---:|---:|
| Loader, including ELF headers and digits | 1,080 | 1,076 |
| Packed inner reader and prefix | 13,233 | 13,230 |
| Main | 496,323 | 496,323 |
| Seismic | 37,781 | 37,781 |
| Side | 4,573 | 4,573 |
| Picture, net of four implicit zeros | 18,249 | 18,249 |
| Complete x86-64 file | 571,239 | 571,232 |

## Search and proof boundary

The frozen groups in order are cheap, fold, fields, attrs and jointcheap.
They vary state widths, offsets, stored references, the two probability
calculations, member layout and GCC inlining choices. This is an empirical
search on the target. The inputs are not held out. The winning mask 20480
only forces forecast inlining. Its forecast and learn expressions are
unchanged. A different compiler can select different code.

Each of 55 masks has a complete linked price before and after the mask stride
change. Some builds are identical. The two smallest shortened builds
(20480 and 21760) tie at 571,235. We kept the first, then shortened the
filter in that image and the control (mask 0). The 112 measured entries
are 110 initial entries and those two final builds. Only the two finalists
received full trace replays. A lower bound on every measured price also
bounds the subset that reconstructs correctly. An exact winner attains it.

SCASQ advances eight bytes at the mask. In the filter SCASD and SCASB
advance four bytes and one byte respectively. The original CLD keeps DF
clear. The patch path already accessed five bytes and the ordinary path
already read four. LOOP ignores flags, the next shift or subtraction
overwrites them, and the filter compares the cursor before branching.
The patch adjusts five absolute fields and four branch displacements.
Both loaders are checked against the complete inner ELF at handoff.
No selector, cache or separate decoder ships.

Packed.lean checks abstract call expansion, both cursor steps under bounds,
the branch offsets, stable retention, the measured minimum and the lower
bound for any of these reader sizes with a loader of at least 1,076 bytes.
The Python audit binds its price list to the stored runs. The bound does
not assert that unbuilt combinations work. Lean trusts the prices,
compilation, x86 semantics and verification measurements.

## Reproduce

Use a trusted Linux x86-64 environment and trusted inputs. The search
executes generated machine code. The recorded build used GCC 14.2.0 on
a Xeon Platinum 8573C. Each decoder is single-threaded. The five search
batches partly overlapped. From the repository root run

    python3 -m unittest research.shortest_x86.sharing.test_packed
    lean -DwarningAsError=true research/shortest_x86/sharing/Packed.lean
    python3 -m research.shortest_x86.sharing.packed_audit

To rebuild the two finalists, supply a fresh work directory, the plan-23
control, a directory with the pinned signals and levels, and the solid
Calgary bytes in research/calgary.sha256 order.

    python3 -m research.shortest_x86.sharing.cheap WORK CONTROL CACHE SOLID 0 20480
    python3 -m research.shortest_x86.sharing.packed_audit WORK/final.run CALGARY receipt.json

CALGARY holds the original 14 files. For the whole search replace the two
masks in the first command with

    0 1 2 4 8 16 5 9 13 17 20 21 24 29 31 32 96 128 36 100 132 48 112 144 256 512 768 1024 1280 1536 1792 2048 4096 8192 12288 20480 24576 28672 36864 40960 45056 53248 57344 61440 20736 20992 21248 21504 21760 22016 22272 22528 20482 20484 20608

## CPU accounting

The five warm searches took 564.052 CPU seconds. The control and winner
filter builds and trace-assisted checks took 173.699 and 147.895 CPU
seconds. Both regenerated all 18,022,496 forecasts, matched the main
stream and checked reconstructed bytes. The combined 885.646 CPU seconds
include compilation, packing, linking, handoff, hashing and cached replay.
Use the outer cost per batch and the all field per finalist. Adding nested
timings again double counts. These measurements exclude historical
checkpoint and cache preparation, orchestration outside the timers,
CI, and file packaging. The previous run did not record warm peak RSS.

## Standalone attempts

The first two runs used an independently hash-checked solid reference.
The last two read the 14 original files and verified their hashes directly.
Each used the same pinned ELF in an empty working directory with empty
environment and no input. No trace or side files were passed to it.

| Attempt | CPU seconds | Wall seconds | Peak KiB | Exit |
|---|---:|---:|---:|---:|
| 1 | 97.040 | 98.259 | 571416 | −9 |
| 2 | 267.676 | 268.447 | 606016 | −9 |
| 3 | 64.225 | 78.000 | 536344 | −9 |
| 4 | 618.294 | 618.931 | 663448 | −9 |

All four processes were killed before output. Host OOM counts rose
during the experiment without identifying the affected PIDs. The four
attempts used 1,047.235 CPU seconds including user and system time.
The subtotal including warm work is 1,932.881 CPU seconds. These failed
attempts do not establish a standalone decode time or output.

## Manual standalone verification

Standalone verification remains pending. Regular CI checks the saved
measurements, Lean bounds and synthetic receipt cases without running
the private executable. To skip the search and replay the existing image
on an isolated x86-64 Linux host, run from the repository root.

    python3 -m research.shortest_x86.sharing.packed_audit IMAGE CALGARY NEW_RECEIPT.json

Use the 571,232-byte finalist and the directory with 14 original files.
Use a new private receipt path outside the checkout for each attempt.
The verifier hashes the executable and all inputs, runs a private copy
with empty environment and closed input, then compares every byte.
Require successful exit and exact output. Failed child runs can also
produce receipts. Keep all private inputs, executables and receipts local.
Record host, CPU and any emulation separately. Emulated timing cannot
establish native performance.
