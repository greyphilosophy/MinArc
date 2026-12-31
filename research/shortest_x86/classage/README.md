# Combining predecessor classes and age/use priors

The opt-in classage experiment combines the [cross4096 control](../vocabulary/README.md)
with [SIL-style contextual vocabulary](../sil/README.md). It keeps the
4096-slot FIFO, softsign network, word spellings and all other streams fixed.
Each live word records the predecessor at its latest occurrence. That key
changes after training, including on replacement. A context match always
means a hash match. Even a 32-bit predecessor hash can collide.

* **affinity** adds a 64×64 bias table indexed by current and stored
  six-bit classes. Its gradient uses the same residual as the word bias.
* **shared** appends a class-match bit to the existing age/use address,
  sharing both the prediction and training code. The bit selects a
  second 1024-entry bank. Slot zero keeps its single novelty address.
* **exact** uses the same two banks with the full 32-bit predecessor hash.

All three add a 32-bit field per slot including slot zero (16388 bytes).
Affinity adds 16384 bytes of floats. Shared and exact add 4096 bytes of
floats. These are decoder working memory, initialized online. No external
dictionary or learned table is needed for standalone reconstruction.

## Full Calgary

The control pair reuses vocabulary/cross4096.json. Fresh full builds
for all three challengers include 18022496 decisions, 8064 inferred
updates and both layouts. Each complete price is the main stream plus
the packed portion plus 61369 bytes. The latter includes GEO (42267
less 4800 overlap), break data (4573), PIC (18253 less 4 overlap) and
1080 outer bytes. A uses columns and B omits them.

| Plan | Main | Packed A | Packed B | ELF A | ELF B | CPU s | Wall s |
|---|---:|---:|---:|---:|---:|---:|---:|
| cross4096 | 493761 | 14449 | 14462 | 569579 | 569592 | 563.614 | 968.357 |
| affinity | 493696 | 14555 | 14564 | 569620 | 569629 | 611.259 | 1441.164 |
| shared | 493793 | 14479 | 14492 | 569641 | 569654 | 610.474 | 1322.870 |
| exact | 493745 | 14495 | 14487 | 569609 | 569601 | 622.888 | 1351.839 |
| first | 493696 | 14558 | 14567 | 569623 | 569632 | 12.405 | 24.016 |
| row | 493696 | 14558 | 14549 | 569623 | 569614 | 6.821 | 11.922 |
| front | 493745 | 14503 | 14489 | 569617 | 569603 | 10.418 | 14.559 |
| split | 493745 | 14495 | 14487 | 569609 | 569601 | 9.401 | 11.601 |

The last four rows relink the parent stream and inherit its forecast
digest. First and front move the group field to the start of the struct
for affinity and exact. Row caches the affinity row during scoring.
The predecessor remains fixed until the last gradient update. Split
reverses the banks of exact for live words and preserves the novelty
slot. None of these representations are serialized as raw structs.

On the first 524288 decisions affinity saved 9.212 ideal bits, shared
lost 1.928 and exact lost 1.361. The sample missed the full-stream
improvement for exact. Affinity saved the most main bytes (65), but
even its cheapest reader cost 100 extra bytes. Exact saved 16 bytes and
paid 38. To win at that payload it needs a packed portion of at most
14464 bytes. The 22-byte deficit requires 23 bytes to win outright.

## Checks and reproduction

Use the pinned teacher, seed, manifest and compiler from the
[followers experiment](../followers/README.md). Use fresh output
directories. Bench includes a new control build. Native rebuilds and
executes only the measured minimum.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" classage audit
python3 "$cli" classage bench SEARCH SEED CALGARY SIGNALS
python3 "$cli" classage native VERIFY SEED CALGARY SIGNALS
python3 -m unittest research.shortest_x86.classage.test_classage
cd research/shortest_x86/classage
lean -DwarningAsError=true -o ClassAge.olean ClassAge.lean
LEAN_PATH=. lean -DwarningAsError=true Prices.lean
```

ClassAge.lean checks address bounds and injectivity, novelty separation,
replacement, bank exchange and the bit-length bound under the stated
positive-count assumptions. Prices.lean proves attainment and a lower
bound over the 16 measured layouts. Python reconciles source digests,
paired costs, counts, screen values and the selected output receipt.
The proofs do not establish machine-code equivalence, global optimality
or performance beyond this corpus.

## Replay and costs

The two sample passes took 48.323 and 41.528 CPU seconds (101.816 and
73.312 wall seconds). All four relinks reproduced the parent's sample
scores. This is a consistency check, not an exhaustive equivalence proof.
All new ELFs have build and unpacking handoff checks only.

The minimum is the unchanged 569579-byte control. Three fresh executions
of that image ended with signal 9 before output (502.646, 217.133 and
891.524 CPU seconds, 602.778, 408.515 and 1089.185 wall seconds).
The cause is unconfirmed. Verification here relies on the
[previous successful standalone run](../vocabulary/native.json).
We rechecked the private ELF SHA-256
`890a64362b1ccd19ab3d6341a4e75b4f43386a9ee9835e7627648bc82bfba1bb`,
each of the 14 original file hashes and their 3141622-byte concatenation
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`
against the manifest and receipt. That earlier run used 1440.218 CPU
seconds, 1534.465 wall seconds and 777884 KiB peak child RSS.

New metered CPU was 3584.817 seconds including all interrupted attempts.
Including the earlier control build and successful replay gives 5588.649
CPU seconds. Wall times overlap. This is incremental accounting given
the seed and cached teacher, excluding historical input production,
development, proof checks, regression tests and CI.
