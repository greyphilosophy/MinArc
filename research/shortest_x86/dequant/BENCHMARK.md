# Calgary benchmark on the MinArc checkpoint

**572,849 bytes** from a 572,864-byte control. The 15 bytes saved are
7 packed bytes, 5 bytes of model data and 3 bytes of instructions. The
497,061-byte arithmetic stream is unchanged. The full breakdown, five
mathematical extensions and exact scope are in [the design notes](README.md).

## Verification

The winning Linux x86-64 ELF completed an independent run using only the
executable in an empty working directory, with no environment and closed
standard input. All 3,141,622 bytes matched the concatenation of the fourteen
independently hashed Calgary files. The checker compared each file boundary,
checked for trailing bytes and checked the exit code. The other 125 new
builds were checked at the common inner executable, without repeating the
full decode. All code, constants, mask delimiters, padding and arithmetic
termination bytes are included in the final file length.

| SHA-256 | Digest |
|---|---|
| Selected ELF | `2bf7ab2536e1bb7208ddba74e08592caae5bd2bf03a2a2eabc62dc22791bfa1a` |
| Calgary output | `3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124` |
| Control | `d54df57ec446c2dd59f9fcd9e530528326b1360ed108ca4544175169a067c36d` |
| Common inner ELF | `320c7b9315e8db240eeab689df8a9eb35afae6c41c530c65caf5a8f5484449f7` |

The Lean kernel checked all 127 table entries, the attained price, coverage
and minimality. This result is conditional on physical measurements and the
tested decoder. The mathematical search bound covers the fixed candidate
list and equivalent tensor schedules. It provides no global program bound.

## Measured seconds

| Phase | User CPU | System CPU | Combined CPU | Elapsed |
|---|---:|---:|---:|---:|
| Setup, proposals, encoding, linking and all diagnostic recoveries | 467.034 | 110.231 | 577.265 | 439.505 |
| Ledger, control and winner checks | 6.523 | 3.018 | 9.540 | 17.603 |
| Independent spectral and sample audit | 5.350 | 1.596 | 6.945 | 10.730 |
| Lean compilation and both concrete certificates | 64.262 | 10.060 | 74.322 | 122.979 |
| Standalone replay and exact comparison | 3,398.976 | 43.282 | 3,442.258 | 3,996.009 |
| **Total** | 3,942.145 | 168.186 | 4,110.331 | — |

The native run within the last row used **3,442.077 CPU seconds**,
3,995.664 elapsed seconds and 757,528 KiB maximum
per-process RSS. The run used an Intel Xeon Platinum 8573C virtual host.
The search used three workers. CPU sums include worker processes and both
successful and losing settings. Elapsed times overlap between phases.
Per-process memory maxima are not aggregate concurrent memory.

The measurement starts at the specified compressed checkpoint. It includes
the complete search and one independent audit, one full Lean pass and one
native replay. The checkpoint itself is an input to the builder. Its prior
training and discovery, experimental compiler runs, trial proofs during
development, regression testing and packaging are outside this benchmark.
No additional checkpoint, trace, proof, runtime library or uncompressed
input is needed by the resulting executable.
