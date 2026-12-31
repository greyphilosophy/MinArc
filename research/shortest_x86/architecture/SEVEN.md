# Seven banks with shared row dispatch

The smallest of 24 linked Linux x86-64 Calgary builds is **571,243 bytes**.
This saves 16 bytes relative to the 571,259-byte branches incumbent and
43 relative to the prior seven-bank reader with the same unsigned loader.
Both controls were regenerated from the earlier linked images using
classes/branch_search.py positional and checked at the loader handoff.

| Reader with unsigned loop | Main | Packed reader | Total |
|---|---:|---:|---:|
| Single bank (branches) | 496335 | 13241 | 571259 |
| Original seven-bank routes | 496255 | 13348 | 571286 |
| Best new stream (8) | 496250 | 13318 | 571251 |
| First on prefix (5) | 496273 | 13290 | 571246 |
| Second by file size (4) | 496287 | 13275 | 571245 |
| Winner (11) | 496269 | 13291 | **571243** |

All totals include the 1,080-byte loader and mask representation, 37,781
seismic bytes, 4,573 side bytes, and 18,249 stored raster bytes. The mapped
segment supplies four more zeros. The packed region includes the compiled
predictor and constants, alignment and 4,800 raw seismic header bytes before
packing. No external weights, tags or trace are needed. At the same routing
and rate, switching from 8 to 11 spends 19 main bytes and saves 27 packed
bytes. The shortest arithmetic stream alone would have lost eight bytes.

## What the search chooses

Keep all 16 first-layer dot products. Instead of storing seven extra
pointers and computing a second set of keys, each selected upstream row
also has 16 residual slots after the original 18. Try rows 0 through 6 or
rows 0, 2, 4, 6, 8, 10 and 12. The latter specialize on a constant, byte
prefix, order with failures, prefix with file, recent history, confidence
with order, and history with order. The row stride applies to lookup
indices, not to the history values. The new routes change model semantics.
This is not a byte-preserving rewrite of the old seven-bank predictor.

Choose between two learning rules. Separate errors preserve the original
clamped upstream prediction and apply a second activation after the
residual. Shared error adds the residual before the single clamp and
activation and updates both stages using the final probability. In either
case, try 1/512, 1/256 and 1/128 for the residual step. Plan 11 uses the
even indices, shared error and 1/128. Only the grammar is specified in
advance. The optimizer selects the actual combination by complete ELF size.

This trades storage on disk for RAM. The zero-initialized weight table
grows by 24,064 × 16 × 4 = 1,540,096 bytes versus the upstream table.
It removes the previous seven-bank array of 114,688 bytes. Untouched
zero pages need not become resident. The compiled source shares the row
pointers in both forecast and update. All weights start at zero.

## Checks and scope

Screen all 12 on the first 262,144 cached decisions (book1) using
inclusive interval bits before termination. The ordering is a heuristic.
The eventual winner ranked fourth. Recompute each model across all
18,022,496 events, check 8,064 implied bits, and read back every arithmetic
stream against the cached probabilities. Link both loader forms and
compare all expanded inner images byte for byte. The shared raster rule
is unit 2 throughout. Only the selected ELF is replayed end to end.

Seven.lean checks index bounds, row separation, projection under the
stated layout relation, shared-error equality and loader costs. These
are mathematical models. SevenLedger.lean checks enumeration, score order,
coverage and minimum from the measured prices. The certificate is bounded
to this grammar, seed and toolchain. It assumes the measurements. It does
not verify the compiler, floating point arithmetic or the native decoder.

## Reproduction

Use the same GCC 14.2, Linux x86-64, Python 3.11+, Lean 4.19.0, hidden
control, lowercase corpus and #65 cache as in [architecture](README.md).
Only the final line below runs the full benchmark and executes generated
native code. Use trusted inputs and a fresh directory.

```sh
cd research/shortest_x86
python3 frontier_cli.py architecture --seven
(cd architecture && python3 test_seven.py && lean -o Seven.olean Seven.lean && LEAN_PATH=. lean SevenLedger.lean)
python3 frontier_cli.py architecture --seven CONTROL CALGARY CACHE NEW_DIRECTORY
```

The winning file is 11/2/compact under the work directory. SHA-256
`b2a43a5780d88dadf1ef00b4e3aa9a4c7e006f800f8f9cd5bbff32d17a745387`.
The generated ledger can be checked with LEAN_PATH pointing at the
directory containing Seven.olean.

## Costs

The JSON clocks are [elapsed, user, system] seconds including children.
Stage wall times are summed. The 12 forecast and packing subclocks are
already included in build. The screen was run in a single batch, then
all plans were priced in screen order. The offline checks below report
CPU seconds separately.

| Warm stage | CPU seconds |
|---|---:|
| Bootstrap and cache validation | 1.241 |
| Compilation and screen | 28.960 |
| Raster production (reused, charged once) | 38.452 |
| Full forecasts and interval checks | 497.929 |
| Linking and packing | 80.279 |
| Original handoffs and remaining build work | 14.616 |
| Unsigned conversion and handoffs | 5.326 |
| Total | **666.802** |

Summed elapsed time was 797.992 s. The first eight complete rows were
retained after a compiler temporary-space failure. The remaining four
ran with TMPDIR on workspace storage. The incomplete attempt on plan 0
has no CPU receipt. Setup experiments, historical checkpoint production,
development, CI and transfer are excluded. The external cache's previous
recapture cost was 3,565.372 CPU s. The two baseline transformations and
handoffs used 2.971 CPU s. Checking both Lean files used 12.625 CPU s.

A separate reconstruction with cached probabilities verified every source
byte and the digest of the concatenation. It regenerated the winning
forecast and checked its hash, substituted its probabilities into an
instrumented decoder, then checked each recovered bit and file index
against the trace. It also checked side-stream consumption and the
complete output. It took 111.031 CPU s, 112.581 wall. Reproduce with
`python3 architecture/seven_trace.py NEW_DIRECTORY CACHE CALGARY` after
the benchmark. This extra check is independent of the standalone replay.

**Verification status.** The published audit uses the trace receipt.
The unmodified standalone reader remains unverified. Three attempts
ended in SIGKILL during memory pressure. The first used approximately
129.824 CPU s after subtracting the completed build stages from the
combined process clock. The others used 110.279 and 670.885 CPU s.
The rebuild command still requires a successful native replay to return
a native result. The 571,239-byte design in PR #99 is outside this grid.
