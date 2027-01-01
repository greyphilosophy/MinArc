# Proof-guided neural mixer search

The main predictor advances the recurrent and vocabulary networks from
observed outcomes. Their unscaled residuals are independent of the mixer
gains. Capture those two floats per decision once, then reset and train
the 16-context mixer and its error-conditioned correction from scratch for
each model. A full unscaled pass must give identical forecasts through
the direct and cached paths. No training data or cached features are
required by the standalone ELF.

## Universe and evidence

Neural.lean defines recursive edits to three ternary coordinates. It proves
that each canonical setting is reachable, and that every model with a
lower bound below the incumbent appears in the schedule. The scheduler
prioritizes fewer changed coordinates around the latest strict winner.
Every model survives the initial fixed-cost bound. No sampled losses or
heuristic rejections enter the minimum.

| Coordinate | Values |
|---|---|
| Recurrent residual gain | 10, 8, 12 divided by 16 |
| Word residual gain | 12, 10, 14 divided by 16 |
| Hidden correction learning rate | 4, 3, 5 divided by 1024 |

Every forecast covers 18,022,496 full Calgary decisions. The arithmetic
checker verifies the 8,064 implied bits and round-trips the remaining
18,014,432. Each forecast gets eight compact layouts, enumerated by index
4 × temporary age variable + 2 × plain columns + original prefix.
The two equivalent spellings compute the same age bucket. Column order
changes the state layout. The prefix choice is either recipe 87 from
[recursive prefix search](../recipe_proof/README.md) or the original
masks at 115 trillionths. Expanded readers cost 18 more bytes.

Each trial pays 61,369 fixed bytes, the exact main stream, and the packed
reader. The fixed cost includes 42,267 GEO less 4,800 shared bytes,
4,573 side bytes, 18,253 raster less four zero-fill bytes and 1,080 loader
bytes. Constants, decoder logic and any associated packing changes are
inside the executable. The control and both strict improvements
recovered their own inner image exactly. Another 213 layouts reached the
incumbent budget in already emitted bytes. Their recorded prices are
lower bounds. Equal-size alternatives may exist.

| Model | Layout | Main | Packed | Total |
|---:|---:|---:|---:|---:|
| 0 | 0 | 493661 | 14415 | 569445 |
| 0 | 4 | 493661 | 14402 | 569432 |
| 18 | 4 | 493659 | 14402 | 569430 |

The generated Lean theorem takes audited measurements and lower bounds
as hypotheses. The cache theorem assumes the state transition is independent
of scaling. It does not verify floating-point C++, compiler semantics,
ELF execution or arbitrary x86 programs. This is an in-sample result.

## Reproduction

Use Linux x86-64, GCC 14.2, Python 3.12 and Lean 4.19.0. From the repository
root run the first two commands for offline verification. The last requires
the private 569445-byte seed, manifest originals and pinned teacher signals
and PPM levels from the successors experiment. Use a new directory.

```sh
python3 research/shortest_x86/frontier_cli.py neural-proof
python3 -m unittest research.shortest_x86.neural_proof.test_neural
python3 research/shortest_x86/frontier_cli.py neural-proof NEW_DIR SEED CALGARY SIGNALS LEVELS
```

## Costs and standalone verification

| Step | CPU seconds | Wall seconds |
|---|---:|---:|
| Capture including direct pass | 307.055 | 310.521 |
| Scheduler, cached parity, retraining, coding and linking | 1196.238 | 1241.304 |
| Four interrupted replays | 3191.057 | 3447.095 |
| Successful standalone replay | 1272.401 | 1301.152 |
| Offline audit | 9.166 | 6.496 |

Total measured CPU was 5975.917 seconds. Per-model times are nested
in search. The four failures ended with signal 9 before output. The
successful attempt ran the same ELF from an isolated directory with an
empty environment and null stdin, with stdout and stderr captured on
disk. Exit status was zero, stderr empty and peak RSS 778072 KiB.
All 3141622 output bytes matched the concatenation of the fourteen
manifest-verified files. For the last three attempts the recorded
CPU covers the child only. The first two include the Python parent.
The audit reads historical failure receipts only for the committed run.

These numbers exclude preexisting input generation, exploratory compiler
checks, development tests, packaging and CI. Storage for the two residuals
is 144179968 temporary bytes. Direct and cached forecasts each occupy
72089984 temporary bytes. No corpus, trace or executable is committed.

## Extended hidden correction rates

The `hidden-rates` command extends only the coefficient multiplying
`(y-finalP)*hidden[i]`. Every combination of the three recurrent gains
and three lexical gains trains from zero for each integer rate numerator
from 6 through 12. The denominator stays 1024. The input cache and the
full direct forecast at unit gains match the original experiment.
Each candidate sees all 18,022,496 events, including 8,064 inferred
updates. The model influences future predictions through online learning.

[Rates.lean](Rates.lean) establishes the mapping from the old grid and
schedules all nine pairs per new rate. Each rate starts with its own
incumbent budget. This makes it possible to certify the smallest size at
each new rate even if that size exceeds the overall winner. Ties prefer
the first newly tested rate that reaches the global best for replay.
The audit loads the old 27 records, checks each new budget transition
and constructs a 10 × 9 × 8 price table. The proof assumes accurate
measurements and stopping bounds. It covers the 720 compact configurations
and their 18-byte larger reader alternatives. Other gains, fractional rate
numerators, schedules and predictor architectures are outside this proof.

| Numerator | Main bytes | Packed bytes | Complete bytes | Difference from 5 |
|---:|---:|---:|---:|---:|
| 5 | 493659 | 14402 | 569430 | 0 |
| 6 | 493658 | 14404 | 569431 | +1 |
| 7 | 493658 | 14403 | 569430 | 0 |
| 8 | 493658 | 14403 | 569430 | 0 |
| 9 | 493659 | 14402 | 569430 | 0 |
| 10 | 493660 | 14403 | 569432 | +2 |
| 11 | 493662 | 14404 | 569435 | +5 |
| 12 | 493663 | 14403 | 569435 | +5 |

Every displayed total includes 61,369 fixed bytes. All displayed winners
use recurrent gain 10/16, word gain 12/16 and layout 4. Of the 504 new
compact layouts, 14 reached a complete executable with an exact loader
handoff. The other 490 had already emitted enough bytes to rule out a
strict improvement within their rate. This leaves ties possible.
The original 3 and 4 runs used a shared budget, so the audit does not
report separate exact minima for them.

The first command checks the committed results. The last needs the private
#164 seed (569445 bytes, digest beginning 3be3af5f), #183 control
(569430 bytes, digest beginning 5f5fdb3f) and the same inputs as above.

```sh
python3 research/shortest_x86/frontier_cli.py hidden-rates
python3 -m unittest research.shortest_x86.neural_proof.test_rates
python3 research/shortest_x86/frontier_cli.py hidden-rates NEW_DIR SEED CONTROL CALGARY SIGNALS LEVELS
```

### Extended sweep costs and verification

| Measured task | CPU seconds | Wall seconds |
|---|---:|---:|
| Fresh capture | 381.663 | 458.655 |
| Initial Lean schedule | 40.686 | 104.958 |
| Full search and second schedule | 2371.330 | 2393.430 |
| Control replay | 1141.434 | 1144.962 |
| Rate 7 replay | 968.535 | 971.287 |
| Final offline audit | 33.940 | 26.194 |

Measured total was 4937.588 CPU seconds. The first four rates used
a separately timed Lean queue with Init imports. The extension checked
those queues against the final Lean program before adding rates 10–12.
The two search intervals are summed in rates.json. Per-model times are
nested. The replays overlap other work. Both standalone outputs matched
all 3141622 original bytes. Peak child RSS was 778016 KiB for the
control and 777884 KiB at rate 7. Other layouts have price or loader
evidence only. No executable or temporary cache is included here.

These timings exclude development, the setup stopped by a mismatched
seed digest, other exploratory proof runs, prior grid production,
input preparation, packaging and CI. The previous grid has its own
ledger above. The CLI audit reports stored capture, search and replay
costs plus the current audit time. A fresh run generates all seven
queues together and replays the selected winner.
