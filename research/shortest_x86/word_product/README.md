# Proof-directed word model composition

The grammar is the product of three 4,096-word scoring rules, learned
word classes on or off, and column layout on or off. The rules learn
age alone, separate age and use-count terms, or a joint age/count term.
The classes update only after observing the word. The optimizer first
loads eight audited prices from followers, vocabulary and SIL. Lean
derives the four missing keys. Python groups the requested layouts into
two forecasts and compiles both layouts from each. No screen removes a
candidate. Each forecast sees 18,022,496 decisions, including 8,064
inferred updates. The inputs are the same full Calgary signals as SIL.

| Rule | Classes | Main | Packed columns / plain | ELF columns / plain |
|---|---|---:|---:|---:|
| Age | off | 493831 | 14432 / 14447 | 569632 / 569647 |
| Age | on | 493769 | 14504 / 14515 | 569642 / 569653 |
| Separate | off | 493838 | 14482 / 14487 | 569689 / 569694 |
| Separate | on | 493764 | 14564 / 14567 | 569697 / 569700 |
| Joint | off | 493761 | 14449 / 14462 | 569579 / 569592 |
| Joint | on | 493696 | 14556 / 14565 | 569621 / 569630 |

All totals include 61,369 fixed bytes from the suffix layout. The joint
rule with classes saved 65 main bytes but added 107 packed bytes versus
the joint control with columns. A further 43 bytes saved anywhere in
that executable would give a strict win. The 64 by 64 affinity table
and word group fields are learned in RAM. Initialization and update code
are inside the executable. There is no external class map or model.

Run from the repository root with Lean 4.19.0 on PATH.

```sh
python3 research/shortest_x86/frontier_cli.py word-product
python3 -m unittest research.shortest_x86.word_product.test_search
python3 research/shortest_x86/frontier_cli.py word-product NEW_DIRECTORY SEED CALGARY SIGNALS
```

The last command needs the [followers inputs](../followers/README.md).
It rebuilds the requested pairs, rebuilds the winning control if needed
and compares its output byte for byte with the manifest-checked corpus.
The experiment used a private matching control ELF for the replay.
The audit reports CPU seconds for the shared new build, failed replays,
successful replay and current audit separately. The four prior batches
include unrelated layouts in the SIL batch. Pair costs are nested inside
the build. The original planner and build together used 1,022.591 CPU
seconds, including 1,018.663 in the benchmark itself.

[Composition.lean](Composition.lean) proves that every missing layout
which could beat the incumbent at the fixed lower bound requests its model.
The final theorem checks all twelve prices against the selected label.
It takes measured stream and packed lengths as data and assumes a valid
winner. Python checks the source hashes, price arithmetic, pair identities
and native receipt. Other capacities, model rules, code rewrites and
general x86 programs are outside this certificate.

Three fresh standalone attempts ended with signal 9 and no output,
including one direct execution (shell status 137). They used 993.517
CPU seconds together. No cause was established. The successful replay
in the audit is the existing vocabulary receipt for the identical ELF,
SHA-256 890a64362b1ccd19ab3d6341a4e75b4f43386a9ee9835e7627648bc82bfba1bb.
Its 3,141,622-byte output hash matches the manifest-verified corpus.
There was no fresh successful replay in this experiment.
