# Shared neural width and learned word tiers

The smallest complete ELF here costs **569,278 bytes**. Width 64 with
PR 172's original lexical bias wins. The best tiered model also uses
width 64 but costs 196 more bytes. Both use PR 172's two-candidate
probability-based eviction. The upstream PR 188 result used a different
retention policy, so its 96-wide optimum does not transfer automatically.

## Experiment

Hold vocabulary capacity at 4,096. Cross shared byte and word vector
widths 32, 48, 64 and 96 with two policies. The control learns a separate
bias per pair of age and use-count bit lengths. The experiment additionally
indexes that bias by the resident word's pre-observation recency rank.

* Ranks 0–127 use the hot bank.
* Ranks 128–1,151 use the warm bank.
* All remaining residents use the cold bank.

These thresholds came from a separate fixed-prefix rank-code study.
Here the ranks are amongst current residents only, with eviction based on
neural scores. No rank is emitted. Every resident still competes in the
word distribution. These are learned probability classes, not truncated
attention or a dictionary of every word ever seen.

After training, a new slot starts at the old count. A recycled slot
inherits its victim's rank. Move the touched entry to zero and increment
only earlier ranks. The pivot stays unchanged throughout the loop since
its self-comparison is false. The unknown slot keeps bias index zero.
All rank state follows from decoded bytes.

## Costs on full Calgary

All eight configurations use 18,022,496 decisions including 8,064 inferred
training bits. Each forecast is priced with both reader orientations and
keys 0 and 87, following PR 188. Key 87 exchanges mask pairs (1,4) and
(20,21) and uses rate 107 trillionths. The table selects the smallest
of four complete programs per row. The arithmetic payload and packed
prefix are charged separately. Each total adds 61,369 fixed bytes
(37,467 seismic samples, 4,573 breaks, 18,249 picture and 1,080 loader
and masks). Packed bytes include 4,800 seismic header bytes, parameters
and reader code. There are no external weights, tables or selectors.

| Width | Tiers | Main | Packed | ELF | New CPU s |
|---:|:---:|---:|---:|---:|---:|
|32|off|493602|14471|569442|16.702|
|32|on|493646|14530|569545|511.056|
|48|off|493522|14478|569369|586.516|
|48|on|493565|14549|569483|665.915|
|64|off|493456|14453|569278|663.884|
|64|on|493592|14513|569474|693.241|
|96|off|493531|14469|569369|849.677|
|96|on|493593|14553|569515|882.194|

The winner saves 146 main and 18 packed bytes against the matched
width-32 control after repacking. At width 64, tiers add 136 main and
60 packed bytes. All four tiered streams grew before packing. Even
eliminating the extra packed cost would leave them behind their controls.
The measurements cannot distinguish sparse training of the additional
classes from other interactions with the online learner.

The search used 4,869.185 new CPU seconds. This includes setup, compilation,
seven fresh full forecasts, arithmetic coding, initial links and eight
repacking runs including checks of the inner executable. The width-32
control reuses PR 172's forecast and initial links (505.316 historical
CPU seconds). The seed, teacher signals and previous rank study are
inherited. Costs sum parent process and waited child CPU. Wall times
overlap. See grid.json for individual durations. Development, ordinary
tests, Lean, CI and waiting are excluded.

The four major float weight arrays occupy 641,028 bytes per unit of width
(41,025,792 bytes at 64). This excludes other predictor state, metadata and
alignment. Tiering adds 16,388 rank bytes and 8,192 bias bytes to runtime
state and a scan on each touched word. Zero-initialized RAM is distinct
from ELF bytes.

## Certificate scope

WidthTiers.lean proves rank range and injectivity, insertion, index
separation, representation of the shared bias by tied banks, weight
storage, the break-even inequality and a conditional packed cost floor
for a fixed arithmetic stream. The old model being representable does
not guarantee that separate online updates learn it. We used no
rank-code estimate to prune a neural configuration.

Prices.lean checks the attained minimum over 32 prices and the matched
tier penalty of at least 103 bytes at every tested width. The offline
audit binds that table to the grid and verifies generated source hashes,
full coded counts, accounting and the winner receipt. The inputs are
empirical. Neither arbitrary widths, different boundaries, larger
capacities nor unrelated programs are covered. Only the winning ELF
undergoes full standalone reconstruction in this experiment.

## Reproduce

Use the private PR 99 seed, manifest originals and pinned signals from
[the suffix experiment](../suffix/README.md) with GCC 14.2 on x86-64.
Use new private output directories. The full bench rebuilds even the
inherited control. Build regenerates the four winner-model layouts.
Native additionally runs the selected executable with no input.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" width-tiers audit
python3 "$cli" width-tiers bench SEARCH SEED CALGARY SIGNALS
python3 "$cli" width-tiers build BUILD SEED CALGARY SIGNALS
python3 "$cli" width-tiers native VERIFY SEED CALGARY SIGNALS
python3 -m unittest research.shortest_x86.width_tiers.test_width_tiers
```

## Standalone result

The non-column key-87 winner returned zero with empty stderr and
3,141,622 byte-identical output bytes in manifest order. It ran in a fresh
directory with empty environment and stdin from /dev/null. ELF SHA-256
is `a037789bc8097c422fd515b2059ce9473cdf2d13e3f5eb251ce6d1b78775d9bd`.
The replay took 1,467.116 CPU seconds and 1,473.419 wall seconds with
797,852 KiB peak child RSS. Total new metered CPU including search
was 6,336.301 seconds. See native.json for the output digest.

## Ungated Recall + Clocks at width 64

The separate `width-recall` command adds one model to the frozen eight
above. Only WIDTH changes relative to association mask 6. It uses 512
recall neighbors per preceding byte, a clock coefficient of (64+i)/128,
the original lexical policy and no input gate. Its four full Calgary
prices include the same 61,369 fixed bytes.

| Columns | Key | Main | Packed | Total |
| --- | ---: | ---: | ---: | ---: |
| yes | 0 | 493118 | 14783 | 569270 |
| yes | 87 | 493118 | 14781 | 569268 |
| no | 0 | 493118 | 14804 | 569291 |
| no | 87 | 493118 | 14799 | 569286 |

Compared with the cheapest w64_base image, the stream saves 338 bytes
and packing adds 328. The net saving is 10 bytes. Recall.lean checks
the two four-layout minima, the minimum across all 36 prices, the
clock range and conditional integer score bounds. These results do
not cover other widths with recall or certify machine code semantics.

New CPU seconds were 534.713 for forecasting, arithmetic replay and
initial builds, 10.447 for repacking and 1,417.597 for native verification
(1,962.757 total). Corresponding elapsed seconds were 572.288, 10.254
and 1,418.900. Native peak child RSS was 807,196 KiB. The isolated
winner reproduced all 3,141,622 bytes of the 14 files exactly.
The CLI reports archived grid costs separately. Input preparation,
proof checks and CI are outside these benchmark timings.

Run `python3 research/shortest_x86/frontier_cli.py width-recall audit`
from the repository root. Replace audit with
`native NEW_DIRECTORY SEED CALGARY SIGNALS` for a pinned rebuild and
standalone replay. Build mode skips replay and bench rebuilds all nine
models. The original width-tiers command retains its eight-model scope.

The separate [five-expert search](../five_experts/README.md) reports
569,173 bytes for 32 neighbors and fixed retention at width 64. That is
95 bytes smaller. Both the neighbor count and retention schedule differ,
so this comparison alone cannot isolate the effect of clocks.

## Joint recall depth and retention search

The `recall-depth` experiment holds width at 64, lexical capacity at
4,096 and gating off. Compare a fixed carry of 0.75 with carry
(64+i)/128 at coordinate i. Each preceding byte indexes a ring of
the indicated depth. Columns show the cheapest of four complete ELF
layouts per cell (both orientations and keys 0 and 87).

| Depth | Fixed bytes | Clocks bytes | Clocks minus fixed | Ring KiB |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 569326 | 569325 | −1 | 144 |
| 16 | 569218 | 569220 | +2 | 288 |
| 32 | 569173 | 569179 | +6 | 576 |
| 64 | 569176 | 569191 | +15 | 1152 |
| 128 | 569215 | 569218 | +3 | 2304 |
| 512 | 569261 | 569268 | +7 | 9216 |

Fixed carry at depth 32 wins with columns and key 0. Its 493,023
stream bytes plus 14,781 packed and 61,369 fixed total 569,173.
Clocks at the same depth saved 3 stream bytes and cost 9 packed.
Depth.lean checks all twelve four-layout minima, the attained global
minimum within these 48 prices, and ring storage growth. Ring storage
excludes other model state. Unmeasured depths and schedules remain open.

The audit reuses the five-expert recall and width-recall receipts after
checking the generated source and trie hashes. Ten new full Calgary
pricing jobs took 4,440.130 CPU seconds including repacking. A fresh
isolated replay of the pinned winner recovered all 3,141,622 bytes from
14 files, costing 1,577.558 CPU seconds, 1,584.941 elapsed seconds and
798,652 KiB peak child RSS. New measured CPU totals 6,017.688 seconds.
Jobs overlapped. Per-cell CPU includes historical costs marked as reused
in the ledger. Timing across these runs is unsuitable for speed rankings.
Preparation of shared inputs, proofs and CI are excluded.

Run `python3 research/shortest_x86/frontier_cli.py recall-depth audit`.
Replace audit with `native NEW_DIRECTORY SEED CALGARY SIGNALS` to rebuild
and execute the winner, build for rebuild only, or bench for all cells, including the refinement below.

### Fixed-retention refinement

The same recall-depth command now includes five extra fixed-only cells
at width 64. Each row takes the cheaper of both orientations and both
packing keys. All prices include 61,369 fixed bytes.

| Depth | Main | Packed | Total | Above depth 32 |
| ---: | ---: | ---: | ---: | ---: |
| 24 | 493049 | 14774 | 569192 | 19 |
| 32 (prior winner) | 493023 | 14781 | 569173 | 0 |
| 36 | 493018 | 14787 | 569174 | 1 |
| 40 | 493020 | 14790 | 569179 | 6 |
| 48 | 493023 | 14787 | 569179 | 6 |
| 56 | 493023 | 14789 | 569181 | 8 |

Depth 36 saves five stream bytes and costs six packed bytes. Its ring
also needs 72 KiB more memory than depth 32. Depth.lean verifies the
one-byte margin across 17 cell minima and the minimum of 68 layout
prices. The ring index uses modulo and stays in range at each new
depth. The five new depths were not tested with staggered clocks.
No claim covers unmeasured depths.

Five pricing jobs took 2,535.781 CPU seconds including arithmetic
replay and packing. A concurrent native attempt ended with signal 9
after 232.674 CPU seconds and no output. The isolated retry reproduced
all 3,141,622 bytes exactly in 1,558.372 CPU seconds (1,560.253 elapsed,
798,848 KiB peak child RSS). New metered CPU totaled 4,326.827 seconds
including the interrupted attempt. The ledger marks the original
twelve pricing records as reused. The earlier replay remains archived
in depth-native.json. Input preparation, CI and proofs are excluded.
