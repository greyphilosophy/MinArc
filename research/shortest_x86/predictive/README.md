# Learning partitions of neural predictions

This opt-in x86-64 search starts from the pinned 569,579-byte cross4096
checkpoint used in [PR 157](../neural_groups/README.md). It changes the
probability at the arithmetic coder while keeping teacher predictions,
neural updates, file order and dictionary fixed. These partitions group
similar prediction contexts across positions. They do not identify
semantic topics or reorder the input.

## Discovery

For an integer teacher forecast p, the probability of one is (2p+1)/65536.
Set v = floor(p (32767-p) / 32768). The correction adds trunc(v s / 128)
to p. The folded variant reverses the sign when p is at least 16384.
The menu for s contains zero and both signs of 1, 2, 4, 8, 16, 32, 64,
96 and 128. The teacher still learns from the original prediction.
Context updates consume all 18,022,496 outcomes including the 8,064
structurally inferred ones. Only the 18,014,432 coded outcomes score.

For each of 24 causal features in context.h, accumulate integer microbits
of gain by key and action. Each event contributes the rounded base-two
log of the ratio of corrected to original probability of the observed
outcome, multiplied by one million. This is a proxy for arithmetic length.
For each feature, sign policy and region count from one to six, maximize
gain over contiguous nonempty intervals of the 256 possible key values.
An interval may contain unused keys. Prefix sums give its best action.
The dynamic program maximizes the sum of the preceding optimum and the
last interval's gain over every possible preceding endpoint.

Fit twice, once on all data and once excluding every eighth block of
32,768 events. The latter also selects features using training scores
only, separately for each region count. Held-out blocks share the online
teacher and corpus with training. No independent-corpus claim follows.

| Training regions | Total ideal bytes saved | Held-out ideal bytes saved |
|---:|---:|---:|
| 2 | 9.03 | 0.63 |
| 3 | 28.24 | 2.43 |
| 4 | 32.36 | 2.72 |
| 5 | 36.00 | 4.01 |
| 6 | 39.24 | 4.08 |

From 288 feature, sign and depth combinations per fit, build the training
and all-data winners at depths 2 through 6 plus the best single exceptional
key. Deduplicate identical rules. Add the unchanged teacher and build
both table layouts for each choice. Thresholds and actions are compiled
into the decoder, with no external model or per-event tags. The previous
byte comes from the teacher's existing history, shifted by the current
bit index. The cheapest learned rule uses folded steps 8, 0, 64 and 2
with exclusive endpoints 6, 239, 240 and 256. These values are outputs
of discovery.

## Complete prices on full Calgary

| Candidate | Main stream | Packed region | Fixed | ELF bytes |
|---|---:|---:|---:|---:|
| Control, columns | 493,761 | 14,449 | 61,369 | 569,579 |
| Best partition, full4 columns | 493,728 | 14,506 | 61,369 | 569,603 |
| Best estimated gain, full6 rows | 493,722 | 14,523 | 61,369 | 569,614 |

The 37,467 remaining geo bytes, 4,573 side bytes, 18,249 raster bytes
and 1,080 outer bytes are fixed. Packing includes the first 4,800 geo
bytes with the reader. Four trailing zero bytes are implicit. Every
total is checked against the complete file length. The four-region
variant saves 33 stream bytes while adding 57 packed bytes. It would
need another 25 bytes of savings for a strict win.

[Discovery.lean](Discovery.lean) proves correction bounds and the Bellman
upper-bound criterion for every interval path. An attaining path certifies
optimality. Python checks the actual inequalities using a second recurrence
that takes a running maximum by action, then checks each recovered path.
[Gains.lean](Gains.lean) proves the six-region gain of 316,611,190
microbits on the recorded band totals and that no pooled step helps.
[Prices.lean](Prices.lean) proves both attained minima over the published
[measurements](results.json). The score grid, trace, compiler, measurements
and replay are empirical inputs. The price certificate covers 24 built
ELFs, without extrapolating to unsampled byte costs or all x86 programs.

## Reproduction

Use Linux x86-64 with GCC 14.2, binutils, Python 3, NumPy and the pinned
Lean toolchain. Start with the [vocabulary build](../vocabulary/README.md)
matching [these hashes](../neural_groups/inputs.sha256). Use fresh output
directories. Keep the corpus, trace, binaries and other build inputs private.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" predictive-partitions bench BENCH BUILD/cross4096
python3 "$cli" predictive-partitions audit BENCH
python3 "$cli" predictive-partitions replay REPLAY BENCH CALGARY
python3 "$cli" predictive-partitions native BENCH CALGARY
python3 "$cli" predictive-partitions native-rule BENCH CALGARY
python3 "$cli" predictive-partitions audit
python3 -m unittest research.shortest_x86.predictive.test_predictive
for proof in research/shortest_x86/predictive/*.lean; do
    lean -DwarningAsError=true "$proof" || exit 1
done
```

The public audit checks the archived prices, replay identities and
control recovery evidence. With BENCH it also checks the private score
digest, reruns both fits and verifies all executable hashes and band
sums. Reproduction of the archived hashes requires matching build tools.

## Verification and computing cost

The benchmark re-encodes and checks every coded bit for each plan,
unpacks each ELF and checks its complete inner image. The separate
[cached replay](replay.json) rebuilds that image before substituting
the pinned teacher predictions. It retains causal history for the rule
and checks the file index and outcome at every event. The unchanged
geo and pic outputs are reused after checking their payloads and shared
decoder suffix. All 24 checks recovered the 14 manifest-verified files
in order, totaling 3,141,622 bytes. These checks require the trace.

The control matches the SHA-256 of the [standalone recovery
receipt](../vocabulary/native.json). The native commands execute the
pinned ELF in an empty temporary directory with empty environment and
standard input disconnected, checking status, stderr and all output bytes.

| Stage | CPU seconds | Wall seconds | Peak process KiB |
|---|---:|---:|---:|
| Fit, re-encode, link and unpack | 131.332 | 135.281 | 96,812 |
| Full cached replay checks | 333.743 | 341.108 | 263,244 |
| Independent DP recheck after adding the bound | 3.022 | | |
| Metered exploratory probes | 27.690 | | |

The first two rows include setup, parent CPU and child user and system
CPU. Fit accounts for 25.385 CPU seconds within the first row.
Each pair of layouts shares one recode charged to the columns entry.
The independent bound check was added after the measured build and
reproduced all plans. It now runs during fitting too. The two main stages
used 465.076 CPU seconds. The metered subtotal including probes and
the recheck is 495.788 CPU seconds before native runs. Wall times can
overlap. These incremental figures exclude unmetered exploratory work,
development, tests, proof compilation, CI and inherited checkpoint
creation. The [vocabulary ledger](../vocabulary/README.md) reports the
prior search and forecast work separately.
