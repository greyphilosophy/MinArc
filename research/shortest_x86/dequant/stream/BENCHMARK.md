# Calgary result and measured cost

**572,771 bytes**, down 78 bytes from 572,849. That is 1.458536
bits per original byte. The winner saved 35 bytes on the arithmetic stream
and 43 on the packed reader and headers. The runner-up is 572,775 bytes.
See [the experiment](README.md) for the sequence of changes and reproduction
instructions. [The ledger](evidence/search.json) lists all 140 physical
measurements, SHA-256 digests and the exact input manifest.

| Contents charged in the executable | Previous | Winner | Difference |
|---|---:|---:|---:|
| ELF header and three program headers | 232 | 232 | 0 |
| Outer reader instructions | 704 | 704 | 0 |
| Name and constants | 50 | 50 | 0 |
| Encoded masks and delimiters | 100 | 100 | 0 |
| Packed inner reader and 4,800 seismic header bytes | 12,944 | 12,901 | −43 |
| Seismic samples | 37,781 | 37,781 | 0 |
| Main arithmetic stream | 497,061 | 497,026 | −35 |
| Side stream | 5,702 | 5,702 | 0 |
| Picture stream | 18,275 | 18,275 | 0 |
| **Total** | **572,849** | **572,771** | **−78** |

The uncompressed inner reader shrank from 24,744 to 24,680 bytes. This
difference is already reflected in the packed price. The complete physical
file includes all model choices, alignment, arithmetic termination and padding.
Only the program must be sent. Build-time source, test inputs, cache and
proofs are outside its length. The 612,764,864 bytes of cached signals and
backoff predictions are regenerated from the checkpoint on the cold path.

## Exact reconstruction

The standalone executable ran in a fresh empty working directory with no
environment variables, standard input from /dev/null and output collected
through a pipe. It exited successfully, with no extra files or trailing bytes.
Every byte matched the 3,141,622-byte reference. The checker also verified all
14 file boundaries and per-file hashes. The [native receipt](evidence/verified.json)
is independent of the search. The other builds were checked at the inner image
and arithmetic trace boundaries. They did not receive full native replays.

| SHA-256 | Digest |
|---|---|
| Original checkpoint | `2bf7ab2536e1bb7208ddba74e08592caae5bd2bf03a2a2eabc62dc22791bfa1a` |
| Winning ELF | `65df374b44e096adeef5de080cd5f7e80ffd280674f15429f01a448c3e672b71` |
| Recovered inner ELF | `a42726c6e7a0d44ad273ce086f817af142b54bf52c767cd6371b883fda6d96ee` |
| Arithmetic stream | `f532345d8038e2c8f9375c9586c19fe4eab0a869de5d12b76dd5f0d76be44d9c` |
| Full Calgary output | `3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124` |

## Seconds measured on the shared Intel Xeon Platinum 8573C host

| Phase | User CPU | System CPU | Combined CPU | Elapsed |
|---|---:|---:|---:|---:|
| Control, corpus, trace hashes and reader recovery | 3.653 | 1.437 | 5.090 | 8.287 |
| First 8 predictors × 6 laws, with readback | 395.027 | 28.336 | 423.363 | 188.889 |
| Residual table, Walsh transform and proposals | 0.601 | 1.345 | 1.946 | 2.044 |
| Next 12 predictors × 6 laws, with readback | 547.060 | 40.334 | 587.394 | 246.238 |
| First 48 builds and outer recoveries | 387.707 | 64.462 | 452.168 | 149.220 |
| Next 72 builds and outer recoveries | 580.233 | 93.476 | 673.709 | 215.356 |
| 20 wide-reader builds and outer recoveries | 165.505 | 27.269 | 192.773 | 123.161 |
| Selection, remeasurement and winner relink | 1.841 | 2.266 | 4.107 | 4.254 |
| Direct spectrum check, ledger and Lean | 28.839 | 3.732 | 32.571 | 25.552 |
| Standalone run and full comparison | 1,661.426 | 21.077 | 1,682.503 | 2,135.864 |
| Separate cache regeneration and check | 1,682.822 | 53.515 | 1,736.337 | 2,152.041 |

| Accounting scope | CPU seconds |
|---|---:|
| Search, all encodes, all builds, diagnostics and certificates | 2,373.122 |
| Full benchmark from the pinned cache, including native verification | 4,055.624 |
| Full benchmark with one measured cache regeneration added | 5,791.961 |
| Additional timed development checks, including three separate rebuilds | 164.254 |
| **All these timed phases together** | **5,956.215** |

Standalone execution used **1,682.341 CPU seconds** and
2,135.561 elapsed seconds. Peak child RSS was
757,400 KiB. This time is included in the full comparison row.
Peak memory refers to a single process. There is no calibrated dollar price
or CPU-to-byte conversion in this objective.

The main benchmark used two encoder batches of three workers and overlapping
build batches with four, four and two workers. The fresh trace regeneration ran
alongside the experiment. It decoded the prior checkpoint and reproduced both
pinned trace files and the complete reference output. The cold figure sums
measured CPU for those phases. It is not an elapsed time for a sequential
cold run. Reported CPU includes work by the parent and waited-for children,
including losing trials. The [meter readings](evidence/summary.json) record
wall-clock time separately. Timing starts inside the phase functions. Shell
startup, idle gaps, earlier checkpoint discovery, unmetered development and
packaging fall outside the benchmark. The control was measured in an earlier
session with different load. This experiment establishes a size reduction
without drawing a speed conclusion from those separate sessions.

The [one-rule rebuild](evidence/rebuild.json) took 24.491
CPU seconds with the cache and reproduced the exact winning ELF. Two earlier
six-rule rebuilds took 40.401 and
41.729 CPU seconds. An additional
57.632 CPU seconds verified the original
checkpoint, the six baseline streams, two baseline builds and a second Lean
check. These repeated checks are listed separately to avoid charging an
ordinary search for duplicate work.

Lean checked that no row in the declared grid has a lower measured price.
This is a finite minimum for this input, program family and toolchain.
Only the native comparison establishes that the winning binary reconstructs
this particular corpus. No general-purpose lossless or speed claim follows.
