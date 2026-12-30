# Optimal local predictor switching

Build with `bash core/build.sh`, then run `python3 minarc.py compress input output --bank`. The previous menu, including uninterrupted OCM4 and Adaptive5, wins ties against the new candidate. Its cost on identical boundaries is reported as `bank.unswitched_bytes`. A winning OCSW packet requires MNA5. Existing members retain their original tags and earlier archives are readable.

## Scope of optimality

The four forecasts are Adaptive5, OCM4, and two Adaptive5 variants with final log odds multiplied by 15/16 or 17/16, truncated toward zero and clipped before quantization. Fitting and guidance use the previous algorithm. Every predictor observes the same restored bits. The choice never feeds back into learning. The six persistent bank predictors remain whole-member alternatives.

Fix a grid width and the header. Each region starts a fresh arithmetic interval with full predictor history. For each of the four predictors, the encoder counts actual renormalizations and adds two closing bits. The first selector takes two bits. A repeat takes one zero bit. A change takes one set bit followed by the new two-bit ID. Starting at the last region with zero future cost, the encoder finds the minimum of region cost, selector cost and optimal suffix cost for each previous ID. Backpointers emit one minimizing schedule. This takes linear time in the number of regions for this fixed menu.

[Switch.lean](Switch.lean) proves a minimizing path exists, lower-bounds every valid schedule by its cost, proves selector recovery and length, and lifts the minimum through shared guard bits, byte rounding and the fallback menu. The assumptions are fixed, path-independent region costs and the specified selector format. The proof does not optimize arbitrary region boundaries, different fits, arbitrary encodings or an unbroken arithmetic state. It does not verify C++ or Python.

## Packet format

OCSW uses the OC5A header fields including mask 31 and adds one byte indexing widths 64, 256, 1024, 4096 and 16384 in that order. Each selector immediately precedes its interval. Region count and final length follow from input length and width. No boundary table is needed. The decoder reads 32 bits ahead, so after the final renormalization it advances back 30 bits to land immediately after the two termination bits. The last interval shares one 32-bit zero guard with the entire stream, followed by zero padding to the byte boundary.

## Calgary

One default 8 MiB member holds the 14 files, 3,141,622 bytes in sorted lowercase name order. Each size below includes 143 directory bytes, 88 framing bytes and 123 native header bytes. Installed code, runtime and diagnostic logs are excluded.

| Width in bytes | Regions | Selector bits | Closing bits | Complete folder bytes |
| ---: | ---: | ---: | ---: | ---: |
| 64 | 49,088 | 57,351 | 98,176 | 635,330 |
| 256 | 12,272 | 15,491 | 24,544 | 626,047 |
| 1,024 | 3,068 | 4,141 | 6,136 | 623,886 |
| 4,096 | 767 | 1,076 | 1,534 | 623,415 |
| 16,384 | 192 | 261 | 384 | 623,315 |

At 16 KiB, 34 changes select 77 Adaptive5 regions, 9 OCM4, 101 softened and 5 sharpened. The stream contains 4,983,009 renormalization bits, 261 selector bits, 384 closing bits, 32 guard bits and 2 padding bits. The total saves 398 bytes relative to the 623,713-byte unswitched bank. Calgary is familiar development data.

Run `python3 calgary_outcomes.py benchmark calgary results` with the 14 input files and a new output directory. The benchmark generates a cost log using MINARC_SWITCH_COSTS, checks the wire schedule against an independent forward dynamic program, compares historical hashes and round-trips the archives. The two fixed confidence diagnostic lengths measure uninterrupted arithmetic streams only. To extract the result run `python3 calgary_outcomes.py unpack results/Bank.mfd restored`. Use trusted inputs. Trying all grids increases encoder memory.
