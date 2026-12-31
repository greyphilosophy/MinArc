# Positional discovery for the Calgary mask reader

See [parallel forecasts](Speed.md) for SIMD and worker options.

See the [joint hidden-unit and positional search](Joint.md) for the 571,248-byte program.

**Follow-up minimum: 571304 bytes.** See the joint layout experiment below. The first experiment holds the predictor table layout fixed.

The optional frontier changes the 32 unsigned predictor masks in one pinned
Linux x86-64 executable. It re-encodes the same mask values and changes
the instructions that reconstruct them. The predictor and arithmetic
payload stay fixed. No selector or dictionary is supplied at decode time.

| Stored bytes | Control | Best base 129 | Winner |
|---|---:|---:|---:|
| Remaining ELF, including headers, packet and constants | 571207 | 571207 | 571207 |
| Reader loop including radix and rank parameters | 28 | 31 | 22 |
| Digits including mask ends and escapes | 85 | 102 | 85 |
| Complete file | 571320 | 571340 | **571314** |

The winner keeps base 256. The reader shifts the current mask by eight,
reads an unsigned seven-bit rank and uses carry for the end flag.
A zero rank reads a full rank byte. LEA adds 185 modulo 256 without
changing carry. The loop stores the low byte. Of 76 digits, nine escape.
Signed ranks with offset 249 tie. Traversal order picks the unsigned form.
Four trailing zeros come from the existing ELF mapping and cost no file
bytes. The changed pointers and cursor displacements retain their widths.

## Search and certificate

For each base 128 through 256, decompose n by trying every byte x with
x ≤ n and x congruent to n modulo the base. Recurse on (n − x) / base.
Zero has one explicit digit. Cache the cheapest prefix per quotient and
end state. The decoder uses Horner evaluation. Bytes can exceed the
radix, so a greedy remainder alone could miss a cheaper spelling.

* Bases 128–255 use a 31-byte multiply/add loop with saved flags. Both
  signed and unsigned ranks use the identity map. Base 256 uses a shift
  loop, four odd scales (1, 3, 5, 9), all 256 offsets and both rank modes.
  The scale and offset apply to the digit modulo 256.
* The screen checks exact inverse values for all 2,304 rows. 583 fit both
  signed-byte cursor adjustments (at most 107 token bytes). Complete
  length is additive here because the rest of the ELF has fixed length.
  The original reader remains available. No pruning by estimated entropy.
* Positional.lean proves the inverse step, descending recursion, finite
  choice minimum and attainment, and dominance with a common continuation.
  It independently computes the base-256 minimum using native_decide.
  The capacity proof bounds every nonempty byte expansion in any smaller
  base by its base-256 width from below. The 32 words require at least
  76 digits. Even with no escapes, 571207 + 31 + 76 = 571314.
  This proves the bounded minimum under the stated instruction costs.
  Assembly semantics, extraction, manifests and timings are empirical.
  The proof does not cover other reader instruction sequences, variable
  radices, recursive basis programs or the full predictor space.

## Reproduction

From research/shortest_x86 using Python 3.11, g++, Lean 4.19 and Linux
with /proc and memfd support, use a fresh output directory.

```sh
lean -DwarningAsError=true positional/Positional.lean
python3 -m unittest positional.test_search
python3 frontier_cli.py positional "$CONTROL" "$CACHE" "$OUT"
python3 -m positional.replay "$OUT/winner.run" "$CALGARY"
```

CONTROL is the 571320-byte hidden-projection checkpoint, SHA-256
`3c884a51b8c2975df7ae4877b38f8524ca3b1f0bfc3652eac42f5a650d7ee393`.
CACHE contains the five .run and .trace pairs from
classes/intermediate_inputs.json. CALGARY contains the 14 raw files in
research/calgary.sha256. External inputs are not checked in. The unit
tests regenerate the complete price ledger without these artifacts.
The full command emits ledger.json, result.json and winner.run.

Each cached path has exactly the same masks as CONTROL. The screen
recovers and re-encodes each original main stream and compares all
18,022,496 file/bit events per path. This justifies sharing one mask
search across those traces. The older traces do not establish the output
of the new predictor. The native handoff check compares the actual inner
ELF against CONTROL for the winner and each best radix-class/rank-mode
combination. The separate replay checks the entire winning executable.

## What changed relative to weighted masks

The affine map is the same z − 71 as PR #82, now selected on the
571320-byte checkpoint. The six bytes are relative to that input and
cannot be added to #82's gain again. This experiment broadens the
positional bases and supports redundant representations. Its base-256
scale menu is narrower than the two-step arithmetic grammar of #82.

The winning fixed cost breaks down as 973 other loader bytes, 13218
packed prefix bytes (including the first 4800 geo bytes), 37781 seismic,
496391 main, 4573 side, 18275 picture and a subtraction of four implicit
zero bytes. The stored packet suffix matches the checkpoint exactly.

## Timing scope

Times are seconds. CPU includes parent process and waited children.
The screen includes C++ compilation, control handoffs, trace validation
and arithmetic round trips. Search includes every failed cursor test,
the winning build and price verification. Handoff includes the control,
the winner and four rank-mode checks. Timings are incremental from the
supplied caches, excluding historic predictor fitting and cache creation,
GitHub CI, source editing, file transfer and unmetered development work.
Independent phases can overlap, so summed wall times are not elapsed
time for the overall project.

| Recorded stage | CPU seconds | Wall seconds |
|---|---:|---:|
| Five cached paths with compilation | 65.310 | 65.406 |
| Basis search, winner emission and pricing | 4.240 | 4.246 |
| Native loader comparisons | 11.956 | 11.235 |
| Independent hidden reader build and forecast regeneration | 70.023 | 70.513 |
| Trace-assisted full Calgary decode and manifest check | 38.445 | 38.564 |
| Lean certificate | 25.638 | 19.586 |
| Regression tests | 5.388 | 5.878 |

The screen/search/handoff command consumed 81.507 CPU seconds, with
193276 KiB peak child RSS. The independent replay measured 108.468
CPU seconds internally, 111.254 including interpreter startup and
cleanup. See result.json and cached.json. Metered development repeats
include a preliminary screen/search/handoff (46.440 CPU seconds),
two standalone search probes (0.391 and 5.850), three earlier Lean
checks (7.830, 10.999 and 14.771) and one failed cached verification
build (6.896, corrected include path). Native standalone timing is
separate from these measurements.

## Independent full reconstruction

From the repository root, with the checkpoint build inputs listed in
sources.sha256 (including the oriented-magnitude projection scan.cpp)
and the cached signals and levels used by the hidden-projection search:

```sh
python3 -m research.shortest_x86.positional.cached "$OUT/winner.run" "$SOURCES" "$SIGNALS_CACHE" "$CALGARY"
```

The check rebuilds the unmodified inner reader from the pinned source
and packet and requires byte equality with the loader handoff. It then
regenerates the hidden forecast, verifies its pinned digest and uses
the existing precision replay to check file IDs and decoded bits.
The trace-assisted output matched all 3141622 bytes and 14 file hashes.
The forecast is verification input only. This test and the direct
standalone process have distinct timing and evidence.

### Standalone replay accounting

The first direct execution of the 571314-byte image ended with SIGKILL
after approximately 19 minutes. Its original check_output wrapper
discarded the child CPU and peak memory counters on error. Those costs
are unknown and excluded from sums. The cause of the signal was not
established. The revised command prints a JSON receipt even for a
signalled child, then exits unsuccessfully unless the child exited zero
and output matched exactly. The failure-path regression test uses a mock
child and took 2.640 CPU seconds including interpreter startup. The
second attempt uses the same image after all replay helpers have exited.
Its status and timing are reported on PR #88.

## Joint layout experiment

The 224-entry dictionary contains lowercase letters and one zero per
word. Encoding five base-27 digits in three bytes removed 451 raw bytes,
but the packed decoder grew by 260 bytes. The measured winner instead
changes the place value of the state and field indices. For state s and
field f, offset 4s+f becomes 256f+s. Accesses are transposed too. This
puts related transition and count bytes next to one another for the
existing prefix compressor without a runtime unpack loop.

| Representation | Packed prefix | Complete executable |
|---|---:|---:|
| Original state layout | 13218 | 571314 |
| State columns | 13208 | **571304** |
| Five base-27 digits | 13478 | 571574 |
| Three base-27 digits | 13442 | 571538 |
| Three base-32 digits | 13403 | 571499 |

Each row includes its decoder. The unchanged packet costs 557016 bytes
after zero elision. The loader costs 973 fixed bytes plus the previously
certified minimum of 107 reader and token bytes. The winning overhead
outside the 496391-byte main stream is 74913 bytes. Lean checks the
minimum for these measured layouts and the common reader lower bound.
Every loader reached its own byte-identical compiled inner image.
Only the winning layout and control were selected for full trace-assisted
replay. The minimum excludes untested joint dictionary/table changes.

The preliminary block screen tried 24 layouts per target with a one-byte
selector and two bytes per block, including an origin and radix minus
one. Block width, stride and differencing are selected once per target.
All 72 streams round-tripped. Even before adding inverse instructions
the main stream grew from 496391 to 500250 and the side stream from 4573
to 4608 bytes. The state table fell from 1024 to 738 raw bytes, motivating
the separate compiler experiment above. These block estimates are not
credited as executable savings.

Run from the repository root using the same sources and caches as above.

```sh
python3 -m research.shortest_x86.positional.screen "$SOURCES"
python3 -m research.shortest_x86.positional.align "$CONTROL" "$SOURCES" "$NEW_DIR"
python3 -m research.shortest_x86.positional.cached "$NEW_DIR/columns.run" "$SOURCES" "$SIGNALS_CACHE" "$CALGARY"
```

Including process startup the screen took 12.243 CPU seconds, a first
prefix pricing pass 22.045, and full layout builds with handoffs 41.264.
The failed standalone retry on the original layout used 907.399 child
CPU seconds, 942.603 wall seconds and 671640 KiB peak RSS (native.json).
No standalone success is claimed for either layout.

The column winner's trace-assisted replay matched all 14 files and
3141622 bytes. It used 170.519 CPU seconds including startup, with
167.423 inside the instrumented check (columns.json). The updated Lean
check took 57.654 CPU seconds. No previous measurement is subtracted.
The six-test local regression run used 3.838 CPU seconds.
