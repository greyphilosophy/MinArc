# Fixed-point Julia and Mandelbrot predictors

The control is the existing width-64, depth-32 fixed recall model. Each
variant runs on all 18,022,496 signal rows. No signal cache or model file
ships with the executable. A Q4 pair comes from the two low five-bit
fields of the decoded bit history, centered at 16. Iterate at most six
times with signed division toward zero, stopping outside radius two.
While the loop runs each coordinate has magnitude at most 32, so even
the products and doubled cross term fit comfortably in signed 32 bits.

* Feature adds the Julia real coordinate divided by 256 to the last
  hidden contribution, with constant (-12,2) in Q4 units.
* Partition starts at zero with the history pair as the constant.
  The update and prediction share an escape-time row (0 through 6).
* Residual replaces right child contributions with right minus left at
  strides 1, 2, 4 and 8. The final learner uses these contrasts.
* Weights seeds the 128 correction entries from Julia orbits of slot
  indices multiplied by 73. The weights then adapt normally.
* Joint applies the prior, feature, contrasts and routing in that order.

This tests self-similarity within one hidden vector. No image transform
or side residual stream is needed. The integer lifting lemma concerns
exact differences. Float contrasts need no inverse because the coder
transmits original outcomes. The Lean proofs cover the integer model
and finite prices. They do not prove the compiler, ELF or float model.

## Reproduction

Run from the repository root with Python 3.11+ on Linux x86-64.

```sh
python3 research/shortest_x86/frontier_cli.py orbits audit
python3 -m unittest research.shortest_x86.orbits.test_orbits
lean research/shortest_x86/orbits/Orbits.lean
lean research/shortest_x86/orbits/Prices.lean
python3 research/shortest_x86/frontier_cli.py orbits bench NEW_DIRECTORY SEED CALGARY SIGNALS
```

Use the same pinned 571,239-byte seed, 14 Calgary files and expanded
signal cache as recall-depth. Use build to rebuild the winner only or
native to also execute it in an empty directory, with empty environment
and closed input. Bench checks both reader orientations and both packing
keys per predictor. The minimum packed size provides a lower bound for
each measured family during selection. This saves no forecasting work
and does not exclude untested constants, depths or combinations.

## Complete Calgary prices

The packed charge includes the reader and first 4,800 geo bytes.
The remaining fixed charge is 37,467 geo + 4,573 side + 18,249 raster
+ 1,080 framing bytes. Each row reports its smallest complete layout.

| Predictor | Main | Packed | Total | Change |
| --- | ---: | ---: | ---: | ---: |
| Fixed recall | 493023 | 14781 | 569173 | 0 |
| Julia feature | 493028 | 14822 | 569219 | +46 |
| Mandelbrot partition | 493028 | 14811 | 569208 | +35 |
| Recursive differences | 493142 | 14814 | 569325 | +152 |
| Generated weights | 493023 | 14885 | 569277 | +104 |
| Joint | 493174 | 15011 | 569554 | +381 |

All 24 prices include the complete ELF. Only the winning ELF was
replayed end to end. It recovered all 3,141,622 bytes exactly in
1,671.749 seconds at 798,748 KiB peak child RSS. The five new pricing
runs used 2,976.192 CPU seconds, with 499.469 historical control CPU
seconds reused. Replay used 1,669.902 CPU seconds after an interrupted
attempt (signal 9, 134.809 CPU seconds), or 4,780.903 new measured CPU
seconds including pricing. This excludes shared input preparation,
an incomplete setup, development, proofs and CI. Runs overlapped.

## Joint coefficient and depth search

Run `python3 research/shortest_x86/frontier_cli.py orbit-grid audit`
or use bench, build and native as above. This opt-in search changes only
the escape-time router on fixed recall. For Q4 coordinates start at zero
and add the history point after multiplying the complex square by a and
dividing each component by 16 toward zero. Test the radius before each
step. The largest intermediate product has magnitude at most 4096 since
both inputs are within ±32 and |a| ≤ 2. Escaped coordinates are at most
272 in magnitude, so the next radius check also fits signed 32 bits.

| Coefficient | Cutoff | Main | Best packed | Complete ELF | Change |
| ---: | ---: | ---: | ---: | ---: | ---: |
| Control | — | 493023 | 14781 | 569173 | 0 |
| 1 | 3 | 493011 | 14804 | 569184 | +11 |
| 1 | 6 | 493028 | 14811 | 569208 | +35 |
| −1 | 3 | 493004 | 14807 | 569180 | +7 |
| −1 | 6 | 493020 | 14814 | 569203 | +30 |
| 2 | 3 | 492996 | 14804 | 569169 | −4 |
| 2 | 6 | 493020 | 14813 | 569202 | +29 |

The minimum uses columns and key 87. Compiled constants and layout
choices are included in the packed reader and framing. No separate
parameter or selector bytes are transmitted. The 61,369 fixed bytes
are itemized above. We reused the control and (1,6) measurements from
the original grid with source and trie checks. Five fresh full runs
including repacks cost 3,150.734 CPU seconds. A redundant control
replay ended with signal 9 after 1,209.195 CPU seconds and supplied
no verification evidence. Shared inputs, tests, proofs and CI are
excluded from benchmark timing. Jobs overlapped.

OrbitGrid proves coefficient-one compatibility, row safety, causal
agreement, stability after escape and distinct search keys. JointPrices
checks exact coverage and the attained minimum over all 28 measured
layouts. No heuristic exclusions. Test code independently evaluates all
6,144 history and parameter combinations. The certificate assumes the
measured charges and makes no claim about untested recurrences.

The 569,169-byte winner alone recovered all 3,141,622 bytes in manifest
order in a fresh directory without input. The successful replay took
1,541.729 seconds wall, 1,539.661 CPU seconds and 798,620 KiB peak child
RSS. Total new benchmark CPU including the interrupted control was
5,899.589 seconds. See joint-native.json for executable and output hashes.

[Character filters and shared corrections](FILTERS.md) extends this
grid with finite L-series filters and reaches 569,139 bytes.

## Second group only

From the repository root, on Linux x86-64, supply the pinned PR 99 seed
and two unused output directories. Keep outputs private.

```sh
python3 -m research.shortest_x86.orbits.recapture CACHE SEED
python3 -m research.shortest_x86.orbits.second OUT SEED CACHE/cal CACHE/signals
python3 -m research.shortest_x86.orbits.second
```

The last command audits the receipts without an input corpus. The capture
checks the original inner image before instrumentation and validates the
576,719,872-byte teacher trace and all 14 recovered files by digest.
All 15,875,936 group-zero forecast records matched byte for byte.
For file IDs at least 10, route by the coefficient-2 depth-3 orbit.
Age 2 escapes, age 3 reaches the cutoff. Isolated starts both rows
cold. Near and far reuse the trained row for age 3 and 2 respectively.

| Policy | Group 1 ideal bytes | Main | Packed | Total |
| --- | ---: | ---: | ---: | ---: |
| Shared | 49919.50929 | 493002 | 14768 | 569139 |
| Isolated | 49927.55083 | 493010 | 14816 | 569195 |
| Near | 49921.60418 | 493004 | 14816 | 569189 |
| Far | 49919.92293 | 493003 | 14816 | 569188 |

The earlier all-file orbit result of 49913.10446 ideal bytes had a
different learning history. Switching late failed to reproduce it.
Ideal costs are diagnostic only. Each price adds 61,369 fixed bytes
as itemized above. The compiled branch and parameters are included in
the packed cost. Both orientations and keys 0 and 87 were measured
for every policy. Lean certifies the minimum over those 16 prices.

Teacher replay took 630.631 CPU seconds. Four fresh forecasts and repacks
took 2,007.446 CPU seconds. Only the winner was executed standalone,
recovering 3,141,622 bytes exactly in 1,471.909 wall seconds, 1,470.572
CPU seconds and 798,492 KiB peak child RSS. The measured CPU excludes
instrumentation builds, file checks, development, proofs and CI.

## Train both corrections and switch only the forecast

Run `python3 -m research.shortest_x86.orbits.warm` to audit. Append
`OUT SEED CACHE/cal CACHE/signals` to rebuild from the cache above.
Each learner receives its own prediction error after each observed bit.
They share the upstream predictor, which updates from the uncorrected
probability and the teacher guess. The first 15,875,936 records matched
the shared trace byte for byte. Every remaining record matched the
corresponding independently regenerated all-file orbit trace, including
8,064 implied bits. The Lean state proof assumes common causal inputs
and independent updates. Trace comparison checks that assumption on
Calgary. No training from future bits or transmitted weights are needed.

| Coefficient, depth 3 | Second group ideal | Main | Packed | ELF |
| --- | ---: | ---: | ---: | ---: |
| Shared control | 49919.50929 | 493002 | 14768 | 569139 |
| 2 | 49913.10446 | 492996 | 14889 | 569254 |
| 1 | 49920.78447 | 493004 | 14880 | 569253 |
| −1 | 49916.79504 | 493000 | 14882 | 569251 |

Coefficient 2 recovered the 6.405 ideal bytes lost in the late-start
experiment. Its six actual stream bytes saved cannot cover the 121
additional packed bytes. With the same stream a net win needs a packed
charge of at most 14,773. Each minimum includes compiled parameters
and the switch, with 61,369 fixed bytes as above. Lean checks four
policies × two orientations × two keys. No candidates were screened.
The control prices and teacher signals are reused from the second-group
experiment. New full runs with repacking cost 2,359.909 CPU seconds and
independent reference forecasts cost 2,267.537 CPU seconds. Timings
exclude development, tests, proofs and CI. Runs overlapped.

The winning shared ELF alone was replayed standalone. All 14 files
matched (3,141,622 bytes). Replay took 2,118.454 wall seconds and
2,003.852 CPU seconds at 798,748 KiB peak child RSS. Total measured
new CPU was 6,631.298 seconds.
