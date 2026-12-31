# General search controller

General runs the [controller](../optimization/controller.py) after the
previous automatic offers on chunks longer than 4096 bytes with a current
member larger than two bytes. This keeps the previous winner available.
Use `--no-auto` to disable both layers. As before, explicit codec switches
select their own experiments. No new format, decoder dependency, model
file, header field or selector is required.

## How the decision works

1. Sample up to eight evenly spaced pages. On each, price identity and
   the 22 portable V operations on at most 512 bytes. Record the winning
   path, page index and normalized price. A small final page can bias
   this forecast.
2. Scale mean normalized price to member length, include the V tag, and
   subtract from the existing member price. This signed gain is an estimate.
3. If forecast savings exceed one byte per page, run the existing bounded
   depth-three beam on the distinct probe pages. At most 8 × 198 extra
   beam proposals are visited. Learn multi-operation paths from the winners
   and offer them on every page, including pages seen earlier. The one-byte
   margin is a scheduling choice, not a stored charge or timing guarantee.
4. For equal transformed bytes on a page, keep the shortest description.
   Within a beam, equal intermediate bytes allow equivalent continuations.
   Up to 64 exact source pages can share priced records within one member.
   Only paths transfer across different data. An equally priced signature
   cannot establish equivalence. This learning resets for each member.
5. When the beam is skipped, independently bound the shallow family.
   For every page take the cheapest descriptor plus prefix quote over
   identity and each single opcode. The quote uses up to 1024 transformed
   bytes and the full page length. The sum plus the V tag can stop the
   search as soon as it reaches the incumbent. Otherwise price complete
   pages until the packet loses or finishes. Replay any strict winner.

The receipt's `auto.controller` entries separate `deeper_skipped` from
`shallow_floor` (proved for the stated terminal family), `exact_prefix`
(already paid bytes) and `verified` (a replayed winner). `lower` is
the partial bound for the shallow family. `evaluated` counts beam work
only. All controller CPU including signature and bound work is included
in the outer automatic selector timer.

## Certificate scope

[Lean](Controller.lean) uses [causal transform proofs](TransformBytes.lean)
to bound terminal quotes, preserve continuations under exact equivalence,
and combine independent page prices. The numerical theorems check the
reported inequalities. Python and native execution, source hashes and
measured prices remain external evidence. Run `bash proofs/check-v1.sh`.

Each certificate in the [ledger](../evidence/controller.json) covers
one 8 MiB chunk with six realized members (literal, packet, online,
expert, joint and image), all legal prefix alphabet splits, and **every
independent combination** of identity or one of 22 operations per V page.
The original auto pass kept the image member on both inputs.
The separate checker prices every allowed page option using its own
width and exception calculation, serializes each page minimum, then
reverses the resulting entire V member. It also enumerates all legal
splice cuts. Fixed page boundaries and additive costs justify combining
the local minima. The aggregate lower bound may be much less than the
actual shallow optimum.

The certificate excludes arbitrary executables, other chunkings, untried
native parameters and unrestricted multi-instruction paths. A poor STOP
quote may become a good predictor after another instruction. The projected
gain and the decision to skip deeper work provide no lower bound there.

## Reproduction

Use Python 3.11+ with assertions enabled, the General build and trusted
local corpus caches. NumPy is needed only for the trace diagnostic.
The Calgary trace contains one little-endian 32-bit event per forecast
bit of the ordinary group, excluding two specialized regions. Compare all
labels with those group bytes before interpreting forecast loss. The
ideal bit cost omits model and termination costs and is used only for
screening. No trace is needed to compress or decode.

```sh
python3 screen_controller.py Calgary Calgary.events
export OMP_NUM_THREADS=1 OMP_STACKSIZE=32M
for src in Calgary Canterbury; do
  python3 benchmark_controller.py "$src" "$src-fit" "$src-out"
  python3 check_controller.py "$src" "$src-out/encode.json"
done
```

The cache directory contains raw `packet`, `online`, `expert` and `joint`
members, the framed image control `wire`, native timing records
`packet.json`, `online.json`, `joint.json` (each with sizes and CPU),
and `result.json` with the control's input hash, archive hash and image
encode timings. Hashes and sizes are recorded in the ledger. No corpus
data is shipped. The harness substitutes only the native offers and runs
the actual General packing, automatic search and recovery code. Its
assertions deliberately fail if these two regression cases stop taking
the certified branch or change their winner. The explicit
`--encode-only` option permits a second run against the same cache for
byte comparison with the freshly decoded wire.

## Full-stream results

Both recovered files matched byte for byte and by SHA-256. Both wires
also matched the prior cached control. These are regression inputs.

| Quantity | Calgary | Canterbury |
| --- | ---: | ---: |
| Original bytes | 3,141,622 | 2,810,784 |
| Winning image-patched JX01 member | 622,200 | 328,770 |
| Header plus frame | 88 | 88 |
| Certified archive bytes | 622,288 | 328,858 |
| Saved against control | 0 | 0 |
| Shallow V member lower bound at stop | 623,481 | 329,576 |
| Independent exact shallow V member | 2,413,109 | 1,898,396 |
| Cheapest splice member | 2,955,364 | 2,771,290 |
| Cached native encode CPU, s | 1,163.192 | 951.458 |
| Final replay CPU including checks and framing, s | 7.690 | 2.694 |
| Automatic selection inside replay, s | 2.680 | 0.653 |
| Fresh decode CPU, s | 251.982 | 190.161 |
| Byte comparison CPU, s | 0.052 | 0.083 |
| Independent price audit CPU, s | 20.201 | 18.325 |
| Largest individual native encode RSS, KiB | 274,560 | 274,176 |
| Decoder child RSS, KiB | 169,048 | 167,992 |

The trace diagnostic matched all 20,202,864 labels in the Calgary main
group and took 2.779 CPU seconds. The combined single-pass charge with
both audits and that diagnostic is 2,608.62 CPU seconds. This is a sum
of stage measurements. The native offers came from the earlier paired
image-control run. Their native tools matched this checkout byte for byte.
No cold end-to-end wall time is inferred. The ledger includes individual
wall measurements and the separate initial replay timings (4.33 CPU
seconds together) used for the fresh decode. After refining equivalence
handling we repeated selection and compared both archives byte for byte.
Only the final replay is charged in the single-pass figure. Engineering
iterations, compilation, proof checks and unit tests are outside the
benchmark. Shared-host timings should not be used to claim a speedup.

The measured default component set totals 841,092 bytes including the
189,762-byte shared JX01 reader set. The controller adds 4,425 encoder
source bytes and zero decoder or archive bytes. The two archives together
use 951,146 bytes, or 1,140,908 with that reader counted once. These are
installed-file sizes, excluding Python, operating system, loader, shared
libraries, bytecode caches, research utilities and optional packages.
The archives require a compatible reader and are not self-extracting.
