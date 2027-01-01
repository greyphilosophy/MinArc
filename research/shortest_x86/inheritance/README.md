# Selective inheritance at neural file boundaries

Run from the repository root on Linux x86-64 with GCC 14.2 and Lean 4.19.

```sh
python3 -m optimization.x86 inheritance audit
python3 -m unittest research.shortest_x86.inheritance.test_model
python3 -m optimization.x86 inheritance bench OUT SEED CALGARY SIGNALS
python3 -m optimization.x86 inheritance native FRESH SEED CALGARY SIGNALS
```

Audit and unit tests need no private inputs. Bench rebuilds the grid and
writes the winning executable locally. Use the recall-depth 571,239-byte
seed, originals matching research/calgary.sha256 and expanded signal cache
pinned in suffix/screen.py. Native rebuilds only the winner, checks its
digest and runs it in an empty directory with empty environment and closed
input. To replay a policy after bench, use
`python3 -m research.shortest_x86.inheritance.replay OUT CALGARY NAME`
with a key from grid.json. Use a fresh output directory for each benchmark.

## Decision and cost

Both width-64 depth-32 experts consume the existing decoder file ID before
forecasting. On change, reset either the 64 recurrent activations, the
final 16-channel correction weights across all banks, both or neither.
The single-bank model only reads row zero. Learned input and output rows,
word and recall tables, error histories and all other learner state keep
their normal updates. Policy is fixed for the run. The decoder compiles
the action and comparison into the reader. It needs no transmitted masks,
weights or file identifiers. The legacy generators are unchanged.

Full Calgary, in-sample, 14 files and 3,141,622 output bytes. The neural
stream covers 12 files in reader order, 18,022,496 decisions including
8,064 implied bits. Geo and raster are separate. The packed charge includes
the reader and first 4,800 geo bytes. Every ELF also pays 37,467 remaining
geo, 4,573 side, 18,249 raster and 1,080 framing bytes, totaling 61,369
fixed bytes. No installed decoder or external data is required at replay.

| Correction banks | Reset | Main | Packed | ELF | Change vs matched control |
|---:|---|---:|---:|---:|---:|
| 8 | Neither | 493023 | 14781 | 569173 | 0 |
| 8 | State | 493039 | 14791 | 569199 | +26 |
| 8 | Correction | 493090 | 14804 | 569263 | +90 |
| 8 | Both | 493106 | 14809 | 569284 | +111 |
| 1 | Neither | 493002 | 14768 | 569139 | 0 |
| 1 | State | 493019 | 14791 | 569179 | +40 |
| 1 | Correction | 493051 | 14805 | 569225 | +86 |
| 1 | Both | 493067 | 14801 | 569237 | +98 |

Each row minimizes over both orientations and keys 0 and 87. The
single-bank control wins with columns and key 87. Lean proves independent
resets, preservation of unselected state, synchronization under matching
updates and events, non-regression and the attained minimum across the
32 measured prices. Compiler behavior, floating-point execution, measured
lengths and hashes are empirical. Other file orders, per-transition
decisions, partial decay and other state components remain outside the grid.

The diagnostic reruns arithmetic coding and readback and checks identical
main bytes. loss.json records ideal bytes by file, excluding implied bits.
On the single-bank model the state reset reduces progl loss by 7.08 bytes
and increases news loss by 16.43. These are contributions along complete
trajectories. They do not isolate the effect of a single boundary reset.
Grouped and per-file sums differ slightly from rounding and addition order.

## Resources

The two four-worker batches overlapped. The reproduction command limits
concurrency to four workers. Each candidate runs single-threaded.
Pricing and repacking used 6,289.90 CPU seconds. Individual elapsed times
ranged from 913.44 to 1,413.72 seconds. Diagnostics used an additional
22.60 CPU seconds and 50.22 elapsed seconds. Timing excludes production
of the shared seed and teacher signals, development, tests, proofs and CI.
Pricing peak memory was not instrumented.

The cheapest ELF for each of the eight rows recovered all 14 files
exactly. The winning single-bank control took 3,547.99 elapsed seconds
and 2,553.21 CPU seconds with 798,620 KiB peak child RSS. Concurrent
load varied. Eight successful replays cost 17,809.96 CPU seconds.
Two signal-9 attempts on the eight-bank control and state-only reset
added 2,645.70 CPU seconds before successful retries. Total measured
CPU including diagnostics, pricing and interruptions was 26,768.16 seconds.

## Individual transition schedules

Run `python3 -m optimization.x86 transitions audit` or
`python3 -m optimization.x86 transitions bench OUT SEED CALGARY SIGNALS`
with the inputs above. Three workers price the new schedules. The benchmark
checks all layout hashes, replays the best new reader and rebuilds and
replays the winning control. The original run reused its pinned control
ELF and prices, then independently replayed it.

Use positive ideal savings from the one-bank state reset in loss.json to
nominate boundaries before bib, progl, progp, obj1 and obj2. This is an
in-sample heuristic. At these boundaries reset the recurrent vector,
halve it, or restore the snapshot taken just before the previous file.
Save the outgoing vector before applying any change. Mixed resets on
estimated savings of at least four bytes and halves otherwise, also
halving the correction row on entry to the binary group. Compile the masks
into each reader. All other transitions carry the learned state forward.

| Schedule | Main | Packed | Full ELF |
|---|---:|---:|---:|
| Carry | 493002 | 14768 | 569139 |
| Reset | 492999 | 14790 | 569158 |
| Half | 492995 | 14807 | 569171 |
| Restore | 492994 | 14785 | 569148 |
| Mixed | 492996 | 14849 | 569214 |

Each total includes the same 61,369 fixed bytes and all reader changes.
Lean checks the abstract snapshot rule and the minimum over five schedules
times four layouts. It does not certify other schedules, floats or generated
machine code. Compiled tests exercise all twelve IDs and repeated calls.
All four forecasts passed arithmetic readback. Carry and restore recovered
3,141,622 bytes exactly in standalone tests. Restore needs ten fewer packed
bytes to win outright at the same main size.

New pricing cost 3,206.47 CPU seconds. Restore took 2,043.25 seconds elapsed
and control 1,390.00 on retry, peaking at 798,620 and 798,492 KiB respectively.
Total recorded CPU including the initial signal-9 control interruption was
8,837.47 seconds. Individual timings are in transitions.json and
transition-native.json. As above, shared input preparation, prior control
pricing, development, tests, proofs and CI are excluded.
