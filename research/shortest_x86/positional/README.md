# Positional discovery for the Calgary mask reader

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
