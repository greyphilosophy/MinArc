# Admission, eviction and vocabulary demand

This opt-in x86-64 search starts with the [4,096-slot model from PR 149](../vocabulary/README.md).
All candidates consume the same transformed Calgary input. Word models
use only completed bytes. No word IDs, gate decisions, scores or table
sizes are transmitted separately.

**The best measured policy spends 25 packed bytes to save 159 arithmetic
bytes.** On an eligible miss in a full dictionary, compare the FIFO
victim with the slot halfway around the ring. Keep the word that the
neural predictor assigned more probability at the beginning of this word.
Replace the FIFO candidate on ties. The plan named `posterior` uses the
entire contextual word distribution before seeing the spelling.
It never looks at a future occurrence. It retains the fixed 4,096-slot
capacity. `prior` uses just the learned age and frequency class bias after
training. That cheaper signal lost 82 bytes overall against the control.

## Other policies

* **admit** estimates whether a completed word merits a slot. The
  fallback path probability is the remaining unknown mass divided by
  its initial mass. Approximate spelling cost by its negative binary
  exponent, cap at 63 and deduct ten bits for a hypothetical known word.
  The resulting benefit lies between zero and 53 bits. This is a proxy
  for potential savings. It cannot predict the future mixer exactly.
* A direct-mapped history of 262,144 records tracks the previous word hash,
  time and class. A recurrence within 8,192 completed words credits the
  earlier offer. The class combines length modulo 16, benefit in bins
  of four and a recent-occurrence flag. Hash aliases can distort the
  estimate. They cannot change spelling equality in the live vocabulary.
  The gate opens if (repeats + 1) times benefit covers twice (offers + 2).
  The two-bit insertion price approximates competition for probability.
  It is a tunable assumption, not a transmitted fee. Recent offers whose
  outcomes have not matured count in the denominator.
* **evict** compares two residents by (benefit + 1) times uses divided by
  (age + 64), using integer cross products. It replaces the lower score.
* **resize** accumulates benefit on repeats with gaps from 2,049 through
  8,192 words. Each window of 4,096 words sets a target of 2,048 below
  2,400 bits, 8,192 above 5,400, and 4,096 otherwise. **joint** combines
  all three policies. A successful insertion grows a small vocabulary
  by one or, when over target, replaces a resident and retires one tail
  row. A hit or rejected insertion leaves the size unchanged.
* **adaptive** replaces the fixed demand thresholds in joint with 80%
  and 120% of a running trend. Initialize from the first nonzero
  observation, then update by one eighth of the difference with integer
  rounding. The target starts at 4,096. A target is a desired capacity,
  not a hard limit on the current active count.
* **length** and **spelling** admit every eligible miss and condition
  probability mass on an extra bit. Length tests multiple bytes.
  Spelling tests a fallback path probability below 1/4,096 on insertion.
  Six alternate indexings of length share its measured arithmetic trace.
  Lean checks that each indexing is injective, bounded and excludes zero
  on the measured domain. There are 379,209 completed words, so age
  and use counts need at most 19 bits. Initial rows are zero and neither
  scoring nor training changes the word iteration order. The smaller
  tables are restricted to this bounded experiment.

## Did capacity actually move?

Two instrumented replays regenerated identical full forecast hashes.
The [fixed policy](activity.json) selected the low target in all 92 full
windows. That motivated the [adaptive follow-up](moving.json).

| Combined policy | Low / middle / high windows | Target changes | Peak active | Hits | Insertions | Rejections |
|---|---:|---:|---:|---:|---:|---:|
| Fixed thresholds | 92 / 0 / 0 | 1 | 2048 | 287921 | 39881 | 51403 |
| Moving thresholds | 16 / 63 / 13 | 23 | 5949 | 305912 | 31803 | 41490 |

Four overlong words are excluded from the eligible count. The moving
policy retired 7,317 tail rows. It added 17,991 hits but spent 141
more arithmetic bytes and 16 more packed bytes than joint. This is a
counterexample to optimizing hit count alone on this trace.

## Full prices

Each model forecasts all 18,022,496 decisions. The 8,064 inferred bits
train the model without arithmetic output. Complete ELF bytes equal
main bytes plus packed bytes plus 61,369. Fixed bytes include 37,467
seismic samples, 4,573 breaks, 18,249 picture and 1,080 loader and masks.
Packed bytes include code, parameters and 4,800 seismic header bytes.
Temporary tables use zero-initialized RAM. At 12 bytes per history entry
the auxiliary history alone takes 3 MiB in policies that enable it.
The winner reuses existing word scores with no extra resident fields.

Control prices come from PR 149. Each other CPU figure includes its
build, recode and both layouts or just both links for the six equivalent
indices. Column and other are complete executable sizes. Packed is
shown for the smaller layout.

| Policy | Main | Packed | Column | Other | New CPU s |
|---|---:|---:|---:|---:|---:|
| cross4096 | 493761 | 14449 | 569579 | 569592 | 0 |
| admit | 494109 | 14627 | 570105 | 570117 | 580.958 |
| evict | 493766 | 14579 | 569730 | 569714 | 597.156 |
| resize | 493979 | 14644 | 569992 | 570002 | 449.031 |
| joint | 493937 | 14773 | 570079 | 570089 | 433.077 |
| length | 493743 | 14475 | 569593 | 569587 | 613.882 |
| spelling | 493872 | 14503 | 569746 | 569744 | 607.2 |
| prior | 493822 | 14470 | 569671 | 569661 | 529.956 |
| posterior | 493602 | 14474 | 569452 | 569445 | 505.316 |
| adaptive | 494078 | 14789 | 570236 | 570248 | 508.619 |
| bank | 493743 | 14483 | 569598 | 569595 | 12.348 |
| flip | 493743 | 14493 | 569605 | 569607 | 9.161 |
| offset | 493743 | 14492 | 569604 | 569606 | 9.546 |
| tight | 493743 | 14484 | 569602 | 569596 | 12.01 |
| reverse | 493743 | 14483 | 569600 | 569595 | 9.93 |
| split | 493743 | 14483 | 569599 | 569595 | 12.754 |

## Which words benefited?

[Loss attribution](loss.json) uses frequency only after coding. It groups
eligible transformed spellings by total occurrence count, separately
reports repeats of words occurring two to five times, and assigns
separators and overlong strings to other. The repeat subset overlaps
the second group and is excluded from totals. These are estimates
from bit log loss, not separately encoded packets. Positive numbers
are ideal text bytes saved over the control.

| Policy | Once | 2–5 | 6–20 | 21–100 | 101+ | Other | Rare repeats only |
|---|---:|---:|---:|---:|---:|---:|---:|
| admit | 28.52 | 25.38 | -65.64 | -94.63 | -275.49 | 31.56 | -0.62 |
| evict | -26.47 | -134.47 | -130.83 | 131.81 | 119.01 | 35.15 | -118.11 |
| resize | 49.73 | 1.13 | -58.81 | -58.40 | -157.16 | 5.22 | -40.19 |
| joint | 42.30 | -78.67 | -250.04 | -84.94 | 202.73 | -8.48 | -116.45 |
| length | 0.04 | 10.06 | 8.13 | -4.12 | 11.57 | -6.26 | 11.12 |
| spelling | 1.58 | -31.23 | -59.53 | -31.38 | 5.24 | 5.29 | -29.28 |
| prior | -32.18 | -158.93 | -107.11 | 137.37 | 64.89 | 34.77 | -140.27 |
| posterior | -45.51 | -147.52 | -69.25 | 203.33 | 217.86 | 1.06 | -120.83 |
| adaptive | -7.00 | -111.35 | -186.85 | 14.43 | -43.01 | 16.05 | -116.47 |

The best complete build loses about 121 ideal bytes on the rare repeat
subset. Its gains are concentrated on words occurring more than 20 times.
This result does not close the rare-word problem.

## Standalone verification and scope

The [winning ELF](native.json) is **569,445 bytes**, saving 134 relative
to the PR 149 control. It ties the size independently reported in
[PR 164](https://github.com/greyphilosophy/MinArc/pull/164). The searches
were separate. No claim of a new repository-wide record is implied.

The fourth execution of this digest returned zero, empty stderr and
all 3,141,622 bytes in manifest order in a fresh directory, with an
empty environment and input from /dev/null. Byte comparison passed.
ELF SHA-256 is
`0d72f4026c87c51882679145947c9535ca1a2ef82acf39600f367af0310e0918`.
Output SHA-256 is
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.

The successful run used 1,465.921 CPU seconds, 1,503.301 wall seconds and
778,140 KiB peak child RSS. Three earlier winner attempts and one joint
attempt ended with signal 9 before output. Host OOM counts increased,
which does not identify the victim. Joint has no successful standalone
receipt. Other new alternatives have build and inner handoff checks only.

Metered cost was **8,993.406 CPU seconds** including nine full builds,
six relinks, two instrumented full passes, frequency attribution,
interrupted attempts and the successful replay. CPU sums parent process
time and waited child user and system times. Shared job wall times overlap.
The total excludes the inherited seed, control and signals, exploratory
diagnostics, four initial probe compilation failures before any forecast,
waiting for memory, ordinary tests, Lean and CI.

Lean checks the smoothed admission inequality, replacement comparisons,
capacity steps, index bounds and the attained minimum of **32 measured
layouts**. These statements depend on the ledger and stated bounds.
They do not validate the compiled binary, prove the forecasts calibrated
or exclude untested programs. Only the standalone test verifies actual
output of the selected executable.

## Reproduction

Use the PR 99 seed, manifest-verified originals and pinned teacher
signals from [suffix](../suffix/README.md). Use fresh private paths.
The standalone image alone suffices for decoding. Measurements used
Debian GCC 14.2.0 on x86-64 with the inherited -O3 trace probe and
-Oz freestanding link. Hashes can depend on the toolchain.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" word-retention audit
python3 "$cli" word-retention bench SEARCH SEED CALGARY SIGNALS
python3 "$cli" word-retention build BUILD SEED CALGARY SIGNALS
python3 "$cli" word-retention native NATIVE SEED CALGARY SIGNALS
python3 "$cli" word-retention adaptive MOVING SEED CALGARY SIGNALS
python3 "$cli" word-retention joint FIXED SEED CALGARY SIGNALS
python3 -m research.shortest_x86.word_retention.relabel LINKS SEARCH/length
python3 -m unittest research.shortest_x86.word_retention.test_word_retention
```

Audit checks the receipts offline. Bench reruns all forecasts including
the control and alternate indices, both layouts, frequency attribution and
activity counters. Build regenerates both layouts of the winner. Native
also executes it. Joint and adaptive request native verification for those
specific policies. The relabel command reuses a completed length trace.
