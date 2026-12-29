# Comparing the two editions

Use General when the on-disk archive size matters most for arbitrary inputs. Slim trades some space for a cheaper encoder and has a separate exact enwik9 path. This comparison uses independent inputs, including three 256 KiB excerpts. None invoke the billion-byte preset. One measured run per file and edition, verified by byte comparison. Both produced identical archives to their own preliminary runs. CPU time fluctuated with machine load.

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

