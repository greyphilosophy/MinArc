# Neural disagreement search

From the repository root with Lean 4.19.0 on PATH, run

```sh
python3 -m optimization.x86 proof-search neural-improve audit
python3 -m unittest research.shortest_x86.neural_improve.test_search
python3 -m optimization.x86 proof-search neural-improve bench OUT SEED UPPER ROUTED CALGARY CONTROL
```

Audit uses only the committed aggregates. Bench needs a fresh output path,
the capacity upper 569,283-byte seed, the upper and routed forecast files,
the Calgary manifest directory and the 569,173-byte retrieval control.
The existing linker, forecast checks and native verifier pin these inputs.
Keep the private traces and executables outside version control.

## From prediction errors to a new policy

Both online experts (width 96 and 64) train on every decision. Routing
does not feed back into learning. The reader tracks which expert has lower
Q24 loss over 32, 1024, 1536, 65536 and 233472 decisions, using the first
five windows of joint configuration 1742. Implied bits contribute zero
loss. A sixth vote tests whether the previous pair of 15-bit forecasts
differed by at least 2^(id−1). The vote starts false and ID 0 disables it.

For each history, compare the two experts' aggregate losses on either
side of the split. Opposite strict preferences prove that every policy
constant on that history pays excess Q24 loss. A synthesized 64-bit mask
selects the cheaper expert per cell, preferring upper on ties. The index
shares the length word. A mask can improve the ideal charge yet tie or
lose after arithmetic termination, so re-encode and read back each stream
and use whole ELF bytes for descent.

Probe 1, 5, 9, 13 from zero, then valid offsets −1, +1, −2, +2 from each
accepted nonzero ID. Cache by ID, keep the earliest tie and stop when no
neighbor strictly improves. The search changes routing, leaving the two
neural networks' parameter updates intact.

## Full Calgary, in sample

All 18,022,496 forecast pairs were scanned for each of nine policies.
The first accepted threshold was 16 (ID 5). Six of 32 histories had
conflicting preferences there. ID 9 tied on final size.

| Policy | Main | Packed reader | Header | Other fixed | ELF |
| --- | ---: | ---: | ---: | ---: | ---: |
| Split disabled | 493293 | 16333 | 12 | 61369 | 571007 |
| ID 5 | 493283 | 16333 | 12 | 61369 | 570997 |

The unchanged retrieval control wins by 1,824 bytes. The ten-byte gain
uses the same split-capable reader on both sides. It does not establish
that adding the reader to another model pays for itself.

Lean checks the collision criterion, optimal additive mask, conditional
recursive improvement for valid descriptions, ordered probe minimum and
the measured stopping condition. The measured certificate also checks
the winning mask, its charge and the evaluated ELF minimum. Native
compilation, trace collection, arithmetic replay and process receipts
are external evidence. The minimum excludes unvisited thresholds and
other masks that could benefit from arithmetic rounding.

The unsplit router, ID 5 and the control each recovered the 3,141,622
manifest bytes exactly in standalone runs. Their respective wall times
were 2,628, 2,613 and 1,419 seconds. The router runs overlapped, so these
are execution receipts rather than a controlled speed comparison.
