# Comparing the two editions

Use General when the on-disk archive size matters most for arbitrary inputs. Slim trades some space for a cheaper encoder and has a separate exact enwik9 path. This repository contains General only; Slim appears here for historical comparison. This comparison uses independent inputs, including three 256 KiB excerpts. None invoke the billion-byte preset. One measured run per file and edition, verified by byte comparison. Both produced identical archives to their own preliminary runs. CPU time fluctuated with machine load.

| Input | Raw bytes | General bytes | Slim bytes | General CPU s, encode / decode | Slim CPU s, encode / decode |
|---|---:|---:|---:|---:|---:|
| enwik9@0 | 262,144 | 79,095 | 85,388 | 5.202 / 1.694 | 1.677 / 0.825 |
| enwik9@500000000 | 262,144 | 33,031 | 39,959 | 4.484 / 1.058 | 1.094 / 0.960 |
| enwik9@999737856 | 262,144 | 80,683 | 86,812 | 4.957 / 1.270 | 1.782 / 1.668 |
| mixed binaries | 131,072 | 47,313 | 50,011 | 3.909 / 0.739 | 0.911 / 0.500 |
| noise | 131,072 | 131,161 | 131,161 | 1.674 / 0.107 | 1.308 / 0.066 |
| repeated XML | 163,840 | 308 | 357 | 1.450 / 0.443 | 0.545 / 0.271 |
| periodic binary | 131,072 | 533 | 1,377 | 1.230 / 0.308 | 0.632 / 0.290 |
| **Total** | **1,343,488** | **372,124** | **395,065** | **22.906 / 5.619** | **7.948 / 4.581** |

Peak individual process RSS was 273,920 KiB for General and 61,888 KiB for Slim across these files. This is not simultaneous process-tree memory. Archives include all per-file framing and model bytes. A reusable installation is charged separately. The native General reader is 76,512 bytes, the combined Slim engine is 97,128 bytes, and Slim ships with a 12,373,714-byte encoder model. Both depend on shared system libraries. The General reader can also read Slim files, including the reference archive.

The benchmark script wraps each command with process-tree CPU and elapsed clocks, including Python, child processes, temp file I/O and digest checks. Generating inputs, external byte comparison, compilation and packaging are outside the timings. Measurements used Python 3.12, GCC 14, Linux x86-64, Xeon Platinum 8573C and up to four threads. Other tasks ran concurrently. The binary sample is the first 131,072 bytes of this host's Bash executable and may vary by installation. See evidence/benchmark.jsonl for wall times, hashes and per-file RSS. The preliminary run in previous.jsonl used the same algorithms before adding the cache option. It is included to show variability.

## Historical MinArc experiments

These sizes are prior whole-corpus research archives. They exclude the reader, outer MNA1 framing and distribution. This is a record of different experiments, not an additive chain of improvements.

| Tested approach | enwik9 bytes | Decision |
|---|---:|---|
| Per-region history and temporal lifespan | 218,439,613 | Retain variable-depth and time decisions |
| PT02 shared dyadic tree | 189,417,740 | Keep explicit tree option |
| MS5 sharing | 181,586,064 | General can encode the model using sharing |
| Flex refitting | 179,694,731 | General can reprice a tree using observed size |
| Local repricing | 179,326,376 | No extra local refit in the default search |
| MR03 | 172,371,161 | Keep the adaptive correction in General |
| MX01 | 171,980,642 | Keep as a prior experiment |
| Flex Joint | 172,298,835 | Keep static versus dynamic competition in General |
| Flex Joint 2 | 168,610,780 | General core, with bounded independent inputs in this release |
| Joint 2 with adaptive feedback | 167,465,290 | Slim preset for the exact source |

A shared tree cost 189,417,740 bytes with dyadic coding versus 195,083,607 with the Jeffreys grid in the PT experiment. The adaptive feedback tree reduced stored model bytes by 1,198,784 while increasing arithmetic bytes by 53,294 versus Joint 2. The net improvement was 1,145,490 bytes. The original Joint 2 extension beat its Joint predecessor on 29 of 32 small-suite files and tied on three, with four further edge cases. Those results are for the predecessor tools and native formats. The new CLI comparison above measures the packaged equivalents on different inputs.

The historical Joint 2 full decode took 7,948.78 CPU seconds. The feedback reader logged 11,930.1 CPU seconds in a different run under contention. They cannot establish a speed ratio. No full-corpus speedup or contest qualification is claimed for the new builds.

## External baseline comparison

To place current **MinArc General** (`4f812ca`, default `minarc.py compress -j 4`, 8 MiB chunk) alongside standard production compressors, all 27 files below were compressed and decompressed end to end with exact SHA-256 round-trip verification. Full per-file hashes, timings, CPU seconds, peak RSS, and format tags are recorded in [evidence/external-baselines.jsonl](evidence/external-baselines.jsonl).

Environment: Linux 6.18.65 x86-64, Intel Xeon @ 2.30 GHz (4 vCPUs), GCC 13.3.0, Python 3.12.16, `gzip 1.12`, `bzip2 1.0.8`, `xz 5.4.5`, `zstd 1.5.5`, `brotli 1.1.0`. One measured run per file and codec.

**Scope caveats:**
- Heavy context-mixing compressors (`paq8px`, `cmix`) were not installed and are not compared here.
- Silesia entries are **262,144-byte slices** taken from the midpoint of each file, not full-corpus runs (at ~10 KB/s encode, full 212 MB Silesia would take roughly 5–6 hours).
- Canterbury `ptt5` is byte-identical to Calgary `pic` and is called out separately below.

### Suite totals

| Suite (raw bytes) | `gzip-9` | `bzip2-9` | `xz-9e` | `zstd-19` | `brotli-11` | **MinArc** | MinArc vs best baseline | MinArc enc / dec |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Canterbury — 11 files (`2,810,784`) | 730,625 (2.079) | 542,710 (1.545) | 493,080 (1.403) | 521,273 (1.484) | 490,662 (1.397) | **334,174 (0.951)** | **-31.9%** | 203.78s / 53.73s |
| Canterbury excl. `ptt5` (`2,297,568`) | 678,248 (2.362) | 492,951 (1.716) | 453,220 (1.578) | 477,811 (1.664) | 449,723 (1.566) | **315,071 (1.097)** | **-29.9%** | — |
| Silesia mid-256 KiB — 12 files (`3,145,728`) | 1,189,186 (3.024) | 965,194 (2.455) | 957,456 (2.435) | 1,080,467 (2.748) | 969,063 (2.464) | **766,029 (1.948)** | **-20.0%** | 300.21s / 66.44s |
| Misc — 4 files (`1,292,951`) | 556,598 (3.444) | 514,697 (3.185) | 511,008 (3.162) | 504,280 (3.120) | 498,466 (3.084) | **478,553 (2.961)** | **-4.0%** | 95.17s / 6.61s |

Numbers in parentheses are bits per byte (bpb). MinArc produced the smallest output on **25 of 27 files** (`9/11` Canterbury, `12/12` Silesia slices, `4/4` misc), with strong results outside Calgary — e.g., `pi.txt` (`3.324 bpb`, within `0.002 bpb` of $\log_2 10 \approx 3.322$), `kennedy.xls` (`13,534 B`, `0.105 bpb`), and `samba@mid256k` (`8,644 B`, `0.264 bpb`).

For wall-time context on Canterbury (`2.81 MB`): `gzip-9` `0.92s / 0.06s`, `bzip2-9` `0.27s / 0.13s`, `zstd-19` `1.93s / 0.07s`, `xz-9e` `3.19s / 0.09s`, `brotli-11` `9.01s / 0.06s`, vs. MinArc `203.78s / 53.73s` (`~0.01 MB/s` encode, `~0.05 MB/s` decode).

### Per-file results

| Suite | File (raw B) | `gzip-9` | `bzip2-9` | `xz-9e` | `zstd-19` | `brotli-11` | **MinArc** | Enc / Dec (s) | Fmt |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Canterbury | `alice29.txt` (152,089) | 54,179 | 43,202 | 48,528 | 49,215 | 46,487 | **35,898** (1.888) | 16.13 / 3.33 | `MNA1` |
| Canterbury | `asyoulik.txt` (125,179) | 48,816 | 39,569 | 44,592 | 45,141 | 42,712 | **33,758** (2.157) | 13.61 / 2.88 | `MNA1` |
| Canterbury | `cp.html` (24,603) | 7,973 | 7,624 | 7,652 | 7,716 | 6,894 | **6,168** (2.006) | 1.93 / 0.43 | `MNA1` |
| Canterbury | `fields.c` (11,150) | 3,127 | 3,039 | 3,032 | 3,019 | 2,717 | **2,400** (1.722) | 1.73 / 0.29 | `MNA1` |
| Canterbury | `grammar.lsp` (3,721) | 1,234 | 1,283 | 1,292 | 1,214 | **1,124** | 1,661 (3.571) | 1.66 / 0.02 | `MNAC` |
| Canterbury | `kennedy.xls` (1,029,744) | 209,721 | 130,280 | 51,868 | 69,728 | 61,498 | **13,534** (0.105) | 57.43 / 20.54 | `MNA1` |
| Canterbury | `lcet10.txt` (426,754) | 144,418 | 107,706 | 119,488 | 121,374 | 113,416 | **86,698** (1.625) | 33.49 / 11.09 | `MNA1` |
| Canterbury | `plrabn12.txt` (481,861) | 194,264 | 145,577 | 165,456 | 167,442 | 163,267 | **124,738** (2.071) | 34.84 / 10.42 | `MNA1` |
| Canterbury | `ptt5` (513,216, dup `calgary/pic`) | 52,377 | 49,759 | 39,860 | 43,462 | 40,939 | **19,103** (0.298) | 34.11 / 3.62 | `MNA1` |
| Canterbury | `sum` (38,240) | 12,768 | 12,909 | 9,500 | 11,234 | 10,144 | **8,695** (1.819) | 6.92 / 0.91 | `MNA1` |
| Canterbury | `xargs.1` (4,227) | 1,748 | 1,762 | 1,812 | 1,728 | **1,464** | 1,521 (2.879) | 1.93 / 0.20 | `MNA1` |
| Silesia | `dickens@mid256k` (262,144) | 100,276 | 77,855 | 88,020 | 89,014 | 84,731 | **65,865** (2.010) | 22.43 / 5.62 | `MNA1` |
| Silesia | `mozilla@mid256k` (262,144) | 114,614 | 104,171 | 83,636 | 99,027 | 88,664 | **67,401** (2.057) | 25.73 / 5.07 | `MNA1` |
| Silesia | `mr@mid256k` (262,144) | 111,613 | 74,325 | 85,796 | 106,913 | 88,307 | **67,591** (2.063) | 23.87 / 5.09 | `MNA1` |
| Silesia | `nci@mid256k` (262,144) | 25,771 | 18,165 | 18,056 | 19,428 | 18,054 | **13,235** (0.404) | 24.16 / 4.34 | `MNA1` |
| Silesia | `ooffice@mid256k` (262,144) | 146,223 | 138,032 | 127,264 | 134,719 | 129,800 | **104,532** (3.190) | 24.21 / 5.75 | `MNA1` |
| Silesia | `osdb@mid256k` (262,144) | 99,127 | 82,344 | 84,260 | 91,038 | 83,476 | **67,420** (2.058) | 27.23 / 6.08 | `MNA1` |
| Silesia | `reymont@mid256k` (262,144) | 71,659 | 51,613 | 61,112 | 62,376 | 61,303 | **42,073** (1.284) | 20.43 / 5.63 | `MNA1` |
| Silesia | `samba@mid256k` (262,144) | 41,467 | 30,131 | 15,948 | 23,243 | 19,459 | **8,644** (0.264) | 28.19 / 6.91 | `MNA1` |
| Silesia | `sao@mid256k` (262,144) | 194,844 | 184,867 | 170,188 | 186,457 | 173,154 | **152,078** (4.641) | 30.34 / 6.33 | `MNA1` |
| Silesia | `webster@mid256k` (262,144) | 79,074 | 60,832 | 69,432 | 70,262 | 65,401 | **49,500** (1.511) | 24.95 / 5.93 | `MNA1` |
| Silesia | `xml@mid256k` (262,144) | 11,475 | 7,682 | 7,756 | 8,163 | 7,480 | **6,337** (0.193) | 22.98 / 4.72 | `MNA1` |
| Silesia | `x-ray@mid256k` (262,144) | 193,043 | 135,177 | 145,988 | 189,827 | 149,234 | **121,353** (3.703) | 25.69 / 4.97 | `MNA1` |
| Misc | `pi.txt` (1,000,000) | 470,433 | 431,671 | 436,080 | 426,122 | 424,914 | **415,497** (3.324) | 59.48 / 0.50 | `MNA1` |
| Misc | `minarc.py` (50,773) | 12,448 | 11,472 | 11,656 | 11,838 | 10,916 | **8,894** (1.401) | 9.10 / 1.14 | `MNA1` |
| Misc | `image-refinement.json` (133,322) | 18,192 | 17,196 | 14,840 | 14,828 | 13,811 | **12,692** (0.762) | 12.74 / 2.54 | `MNA1` |
| Misc | `joint_read.elf` (108,856) | 55,525 | 54,358 | 48,432 | 51,492 | 48,825 | **41,470** (3.048) | 13.86 / 2.43 | `MNA1` |

### Observed gaps

- **Sub-4 KiB fallback cliff:** `grammar.lsp` (`3,721 B`) falls just below the `4,096`-byte cutoff for `OCM1`/`OCX1`, selected `MNAC`, and compressed to `1,661 B` (`3.571 bpb`) — losing to every baseline (`+47.8%` vs. `brotli-11`, `+34.6%` vs. `gzip-9`). `xargs.1` (`4,227 B`) lost narrowly only to `brotli-11` (`1,521` vs. `1,464 B`).
- **Low default format utilization:** 26 of 27 files emitted plain `MNA1`; only `grammar.lsp` emitted `MNAC`. None selected `MNA7`–`MNA9` or `MNAB`.
- **Fixed memory floor:** Every encode peaked at `273,920–274,048 KiB` (~267.6 MiB) regardless of input size (`3.7 KB` to `1.03 MB`), driven by unconditional `1<<25` `Cell` (128 MiB) and `1<<21` `U` (8 MiB) allocations in `core/online.cpp`.
- **Archival throughput:** ~`10 KB/s` encode and ~`50 KB/s` decode across Canterbury and Silesia slices (`pi.txt` decoded in `0.50s` at `273,200 KiB` peak RSS).

### Canterbury update (`cf47193`)

Following the `ONLINE_MIN_BYTES` reduction to `128` (`87a037f`) and the opt-in `OCA1` candidate (`--apm`, `aad20bb`/`aad29b8`), all 11 Canterbury files (`2,810,784 B`) were re-benchmarked end to end with exact SHA-256 round-trip verification (`Linux 6.18.65` x86-64, Intel Xeon Platinum 8581C @ 2.10 GHz, 4 vCPUs, GCC `13.3.0`, Python `3.12.16`). Full per-file offers, hashes, timings, and peak RSS are recorded in [evidence/canterbury-latest.jsonl](evidence/canterbury-latest.jsonl).

| Mode (Canterbury, `2,810,784 B`) | Total bytes (bpb) | Excl. `ptt5` (`2,297,568 B`) | vs. `brotli-11` | vs. `4f812ca` | Enc / Dec wall (s) | Wins vs. ext. |
|---|---:|---:|---:|---:|---:|---:|
| MinArc `4f812ca` default | 334,174 (0.951) | 315,071 (1.097) | -31.9% | 0 B | 203.78 / 53.73 | 9 / 11 |
| **MinArc `cf47193` default (`-j 4`)** | **333,587 (0.949)** | **314,484 (1.095)** | **-32.0%** | **-587 B** | **117.73 / 27.87** | **10 / 11** |
| **MinArc `cf47193` `--apm` (`-j 4`)** | **333,315 (0.949)** | **314,212 (1.094)** | **-32.1%** | **-859 B** | **230.11 / 33.82** | **10 / 11** |

- **Sub-4 KiB cliff resolved:** `grammar.lsp` (`3,721 B`) dropped from `1,661 B` (`MNAC`) to **`1,074 B`** (`MNA1`/`OCX1`, `-587 B`), beating `brotli-11` (`1,124 B`) and bringing default Canterbury wins to **10 of 11** (only `xargs.1` trails `brotli-11` at `1,521` vs. `1,464 B`, narrowing to `1,486 B` under `--apm`, where `88 B` is `MNA1` framing).
- **Opt-in `OCA1` (`--apm`):** Saved an additional **`272 B`** across 6 of 11 files (`sum` `-94 B`, `cp.html` `-57 B`, `fields.c` `-40 B`, `grammar.lsp` `-36 B`, `xargs.1` `-35 B`, `asyoulik.txt` `-10 B`), while `joint` or `images` remained smaller on the 5 largest files (`alice29.txt`, `kennedy.xls`, `lcet10.txt`, `plrabn12.txt`, `ptt5`). Peak RSS remained `273,920 KiB` encode and `163,380 KiB` decode.
- **Note on `--apm` measurement:** The 11-file `--apm` sweep on `cf47193` was run with `--no-auto` because `apm_saved` was not yet credited before the automatic price check in `minarc.py` (fixed in this branch; automatic selection chose `prior` on all 11 Canterbury files).

