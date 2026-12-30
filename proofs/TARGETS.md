# Target families in MinArc General

Use `--targets` to price both raw input and the packed guidance field of a
winning OCM4, OC5A or OCSW member. The search runs after reconstruction and
splice, before the optional frontier. The prior member wins ties. The
`targets` ledger reports sizes at this stage, including MNA framing.
MNA9 is emitted only if a target member survives final selection.

For each block of up to 512 bytes the menu has 32 paths and up to 17
families. Paths are identity, seven single instructions and 24 pairs from
[targets.py](../optimization/targets.py). Families include all zeros, all
ones, a single one, a contiguous low mask, five repeating seed widths,
four packed symbol widths and four fixed-weight partitions. A singleton
needs no rank bytes but still pays for its description. For each fixed-weight
part of m bits with r ones, store r and the numeric rank in the set of
C(m,r) possible words. Parts are byte-aligned and priced individually.

## Ten rules

[Targets.lean](Targets.lean) proves the following rules.
[TargetRank.lean](TargetRank.lean) gives the rank width, Pascal counts,
integer branch update, rank bound, inverse and injectivity.

| Rule | Lean theorem | Search behavior |
|---|---|---|
| Description budget | descriptionExclusion | Skip metadata already at the incumbent. |
| Cardinality | cardinalityExclusion, shellFloor | Bound the rank from set size or the minority bit count. |
| Membership | membershipExclusion | Reject impossible prefixes and test full membership on survivors. |
| Refinement | refinementDominance | Subdivision must pay for its extra counts relative to the unsplit parent. |
| Shared primitive | amortize, bestPrimitive | One optional pair costs two bytes and saves one per eligible block. Keep tied inline offers. |
| Generation order | generate | Sort families by descriptor and minimum index bytes. |
| Symbolic families | symbolic | Test membership and obtain a rank without enumerating the set. |
| Bidirectional search | meetIff | Match forward prefixes against inverted two-byte target projections. |
| Reachability | reachFloor | Drop unreachable families and bound fees on compatible routes. |
| Best-first search | bestFirst | Visit jobs by total lower bound and skip all that cannot improve the result. |

The prefix projection can overestimate reachability. It cannot establish a
full match. Paths with a possible shared token use a one-byte lower bound.
For a given pair, only blocks where its inline price equals the best inline
price can save a byte. The highest vote count therefore gives the best
single definition, with a strict gain at three votes.

The theorems concern the finite model and stated hypotheses, including
coverage of target prefixes and correctness of each family index. The Python
implementation and native compressor are tested separately. There is no
claim of a globally shortest program or proof of the entire executable.

## Wire format

A Y member starts with the tag and a flags byte. Bit 0 adds two opcode
bytes defining a shared pair. Bit 1 selects native guidance. Each record
has a route and a family byte, then the family body. Route 0 is identity,
1 + opcode is a single, 64 + first opcode introduces a second opcode, and
255 uses the shared pair. Counts are unsigned little-endian 16-bit values.
Ranks are little-endian with the minimum fixed byte width for the set.
For native guidance the record stream covers ceil(input bytes / 32768)
bytes. The original 25-byte header and remaining payload follow. The
decoder restores the original native member before ordinary decoding.

## Calgary

Run from a built General checkout with Lean 4.19.0 and the 14 lowercase
files named in `research/calgary.sha256`.

```sh
bash proofs/check-v1.sh
python3 selftest.py
python3 -m optimization.bench_targets /path/to/calgary
```

The [measurement](../evidence/targets.json) uses a single stream in sorted
filename order, one worker, bank, splice, reconstruction and depth-two
frontier. Archive totals include the 143-byte MFD1 directory, 48-byte
header and 40-byte frame. Installed decoder software is excluded.

| Run | Archive bytes | Encode CPU s | Decode CPU s | Exact files |
|---|---:|---:|---:|---:|
| Prior | 623,315 | 223.94 | 116.96 | 14/14 |
| With targets | 623,298 | 264.02 | 116.73 | 14/14 |

The baseline used commit 904eeef. The trial added `--targets`.
These are single runs with overlapping work on the host. Timing covers the
MNA commands, excluding directory construction and separate audit work.

All 17 bytes came from the 96-byte guidance field. Its two 384-bit halves
have 39 and 203 set bits. The unchanged route needs 23 and 48 rank bytes,
four count bytes and four bytes for tag, flags, route and family. Total
79 bytes. [Lean examples](TargetsTests.lean) check the prices from the
measured counts. The unsplit identity costs 92 bytes and the best
single-weight route costs 80. Exhaustive pricing without pruning found
160 eligible combinations out of 544. Identity, complement, zigzag and
Gray coding tie at 79. The audit verifies that restoration reproduces the
entire previous OCSW member, including the unchanged arithmetic payload.

The raw-only alternative also round-tripped. Sharing delta1 followed by
zigzag saved 745 bytes net across 6,136 blocks, but that alternative still
needed 2,497,949 bytes with framing and directory. Its savings do not add
to the selected archive's savings. The counters measure search work and
do not assign independent compression gains to each rule.
