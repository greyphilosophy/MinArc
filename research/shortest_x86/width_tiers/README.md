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
