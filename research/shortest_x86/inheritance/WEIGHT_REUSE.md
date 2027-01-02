# Selective reuse between documents

At each file change copy the outgoing correction weights to a frozen
snapshot. Keep learning normally on the incoming file. For its first
8,192 neural decisions, accumulate the following score per active
coordinate using the prediction and weight from before the update.

    score += (bit - finalP) * hidden * (frozen - current)

After the last ordinary update of that prefix, restore the snapshot on
positive scores, or blend it equally with the new weight. Keep all
nonpositive coordinates unchanged. Each document gets at most one
intervention. A shorter document ends the trial without an intervention.
The first document has no predecessor. Other learned state continues
uninterrupted. The decoder sees the same history, including file IDs,
so the stream needs no flags, mask, pretrained weights or second model pass.

The four-rate width-256 reader uses all eight banks of 16 corrections.
Each decision contributes only to its active bank. The frozen and score
arrays plus file and countdown fields add 1,032 bytes of logical state
before padding. The width-64 single-bank reader uses two dormant rows
and adds eight bytes of fields. These are runtime costs. The complete
ELF price includes generated code, headers and any alignment changes.

Lean proves snapshot stability, the one-shot trigger, inactive-coordinate
behavior and optimality of the restore mask for a signed linear proxy
over keep, half and full reuse. Scores and gradients in the abstraction
are integers. The proof does not establish binary32 equivalence or an
improvement in future log loss. ReusePrices certifies coverage and the
attained minimum over six measured readers × two layouts × keys 0 and 87.
The measurements are inputs. Order, window length and other neural
architectures are outside this minimum.

## Reproduction

Use the Linux x86-64 [inheritance setup](README.md). Bench needs the seed,
Calgary originals, pinned signals and a fresh output directory.

```sh
python3 -m optimization.x86 weight-reuse audit
python3 -m unittest research.shortest_x86.inheritance.test_weight_reuse
python3 -m optimization.x86 weight-reuse bench OUT SEED CALGARY SIGNALS
```

The grid reuses the control ledgers from fisher/results.json and
inheritance/grid.json. Bench regenerates the four alternatives and
the winning control. It checks the measured rows, repeats the host
selection trace and executes the control, best modified ELF and best modified width-256 ELF.
The audit checks the stored evidence without requiring those private inputs.

## Full Calgary

The 14 files contain 3,141,622 bytes. The neural path handles 12 files
in fixed transformed order with 18,022,496 decisions including 8,064
implied bits. Geo and pic keep their dedicated paths. Packed includes
the reader and first 4,800 geo bytes. Every ELF adds 37,467 remaining
geo, 4,573 side, 18,249 raster and 1,080 framing bytes (61,369 total).
On both architectures restore and blend first differed at decision
5,039,680 (zero-based), after exactly 8,192 decisions of book2.

| Width | Policy | Ideal loss in bytes | Main | Packed | ELF | Δ vs same width |
|---:|---|---:|---:|---:|---:|---:|
| 256 | Carry | 492930.65674 | 492931 | 14817 | 569117 | 0 |
| 256 | Restore | 492930.85185 | 492931 | 14942 | 569242 | +125 |
| 256 | Blend | 492930.69410 | 492931 | 14951 | 569251 | +134 |
| 64 | Carry | 493001.64250 | 493002 | 14768 | 569139 | 0 |
| 64 | Restore | 493001.67362 | 493002 | 14859 | 569230 | +91 |
| 64 | Blend | 493001.72306 | 493002 | 14865 | 569236 | +97 |

The instrumented width-256 restore probe matched the complete forecast
digest and selected 833 of 1,408 coordinates over eleven transitions.
Each modified stream changed predictions, but none changed the main byte
count relative to its own control. The default stays unchanged.

All three standalone replays returned status zero, empty stderr and
3,141,622 exact bytes in an otherwise empty directory with empty
environment and closed input. Wall seconds and child peak RSS (KiB)
were 1370.50 / 888092 for width-256 carry, 1177.22 / 887836 for
width-256 restore and 1160.80 / 798912 for width-64 restore.
Incremental work totaled 6,125.63 CPU seconds for four forecasts and
repacks, one instrumented replay and three native runs. This excludes
prior control builds, shared seed and signal preparation, development,
tests, Lean and CI. Executables stay local.
