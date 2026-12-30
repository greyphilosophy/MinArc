# OCM4 and Adaptive5 in General

The following benchmark predates [local switching](SWITCH.md). The current benchmark script also tests that candidate.

Build with `bash core/build.sh`, then use `python3 minarc.py compress input archive --bank`.
The two additional candidates port the MinArc OCM4 joint study (allpw, numeric mask 8, flags 7) and MinArc General Adaptive5 combined study (OC5A, mask 31). The encoder fits on the current chunk. It does not repeat the earlier sweep over feature subsets. Both candidates restart each chunk. The six persistent predictors observe the restored bytes regardless of the winner. The reader recognizes MNA4 when the encoder selects a new packet. Its four-byte tag occupies the existing magic field.

## What Lean checks

[Outcome.lean](Outcome.lean) models fixed-point scoring, residual and guidance stages, adaptive precision, radix choice costs, counter scaling, gap buckets and mixer updates. It proves score and precision bounds, a conditional counter bound, byte partitioning, recovery of four packed guidance decisions, and synchronized probability traces given identical deterministic state transitions and recovered bits. The baseline state projects out of the combined transition. The menu minimum uses complete sizes supplied by the encoder. Saving one arithmetic byte only ties OCM4 because the Adaptive5 mask costs one byte.

These results assume the model lookups and transition functions supplied to the trace. They do not verify C++ arithmetic coding, table implementations, fitting, or Python framing. The search does not certify an optimal sequence of guidance decisions or a globally shortest program. Run `bash proofs/check-v1.sh` and `python3 -m unittest -v test_outcomes test_bank` for proof checks and native regression fixtures. Use trusted inputs and allow substantial memory for context tables and fitting.

## Calgary

Use Python 3.10 or newer and a directory containing only the 14 files. Output directories must be new.

```
python3 calgary_outcomes.py benchmark calgary results
python3 calgary_outcomes.py unpack results/Bank.mfd restored
```

The input is 3,141,622 bytes in sorted lowercase filename order, SHA-256 `3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`. All data fit in one 8 MiB chunk. Each row includes a 143-byte MFD1 directory with names, lengths and CRC, 48-byte archive header and 40-byte frame including both SHA-256 digests. The fixed installed software and runtime are outside the transmitted-byte score.

| Candidate | Packet bytes | Complete folder bytes |
| --- | ---: | ---: |
| Previous residual search | 803,952 | 804,183 |
| Previous bank including residual | 786,068 | 786,299 |
| OCM4 | 632,940 | 633,171 |
| Adaptive5 | 623,482 | 623,713 |
| Expanded bank | 623,482 | 623,713 |

The earlier menus are priced by the same run. OCM4 spends 12 bytes on tag, size and CRC, 2 on options, 10 on fitted coefficients, 1 on rate, and 96 on 384 two-bit decisions for regions of up to 8,192 bytes. Adaptive5 adds one mask byte. The arithmetic streams including termination and padding occupy 632,819 and 623,360 bytes respectively. There is no separate winner index. No fitted tables or training data are required at decode time.

The benchmark checks both historical folder hashes after normalizing only MNA4 to MNA1 for that comparison, and decodes each actual MNA4 folder to compare filenames and contents. The expanded bank reproduces Adaptive5 exactly on this corpus. Both profiles were developed using Calgary, so this measures reproduction and integration on familiar data.
