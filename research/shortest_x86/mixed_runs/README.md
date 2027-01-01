# Mixed-radix run prediction

This opt-in x86-64 experiment follows [the Benford search](../output_search/BENFORD.md).
It models byte repeats in the transformed main stream of two neural models,
[posterior](../word_retention/README.md) and [clocks](../association/README.md).
Neither the original Calgary file boundaries nor the final length of a run
are given to the model.

## What the reader learns

Let n be the number of equal bytes ending at the previous completed byte.
Divide n successively by a, b, a, b, ... until another division would
give zero. The number of divisions is the mixed-radix exponent. For 2/256,
the first intervals are [1,2), [2,512), [512,1024). The 2/2 control
uses ordinary binary exponents.

At a bit position the previous byte can repeat only if its high bits
match the prefix already decoded. On a match, orient the neural probability
toward the bit that would continue the run. For that probability q, apply

    q' = q + trunc(min(q,32767-q) * w / 1048576)

and reflect back when the previous bit is zero. The signed weight starts
at zero. After observing the bit, add the signed probability error divided
by four with truncation toward zero, then clamp to ±1048576. Weights are
indexed by exponent and bit position. Split variants also separate the
two sides of 50% neural confidence. A mismatch bypasses all remaining
corrections until the next byte. Every reconstructed bit, including implied
bits, advances the model. The underlying neural updates still use the
original forecast.

The weights and counters are zero-initialized at decode time. No run
lengths, digit tables, trained weights or run boundaries are transmitted.
The fixed schedule is compiled into each reader. The extra model state
declares 1,024 signed and seven unsigned 32-bit words. Reported resident
memory includes the complete standalone decoder.

## Calgary results

| Schedule | Split | Main bytes | Packed reader at minimum | Plain ELF | Columns ELF |
|---|---|---:|---:|---:|---:|
| Posterior control | — | 493,602 | 14,474 | 569,445 | 569,452 |
| 2/256 | Yes | 493,755 | 14,711 | 569,843 | 569,835 |
| 2/16 | Yes | 493,754 | 14,710 | 569,840 | 569,833 |
| 2/2 | Yes | 493,751 | 14,687 | 569,822 | 569,807 |
| 2/256 | No | 493,751 | 14,709 | 569,833 | 569,829 |

The same sweep on clocks, which varies recurrent retention by coordinate,
produced the following sizes.

| Schedule | Split | Main bytes | Packed reader at minimum | Plain ELF | Columns ELF |
|---|---|---:|---:|---:|---:|
| Clocks control | — | 493,552 | 14,458 | 569,397 | 569,379 |
| 2/256 | Yes | 493,706 | 14,735 | 569,826 | 569,810 |
| 2/16 | Yes | 493,706 | 14,733 | 569,824 | 569,808 |
| 2/2 | Yes | 493,703 | 14,709 | 569,792 | 569,781 |
| 2/256 | No | 493,703 | 14,724 | 569,796 | 569,807 |

Every total includes 42,267 geo bytes, 849 bytes of outer overhead and
18,253 raster bytes. The best mixed-radix program spent 151 extra stream
bytes and 266 extra packed bytes over clocks. The corresponding posterior
model added 149 stream bytes and 235 packed bytes. The earlier diagnostic
on raw run lengths measured a different objective. It priced lengths
in isolation. The neural experiment asks whether additional information
remains once the existing neural predictions are available.

[profile.json](profile.json) counts, per exponent, the number of byte
positions, exact repeats and eligible bit predictions, including implied
bits. Among runs currently 2–3 bytes long, 14,246 of 66,955 continued.
For lengths 32–63 the count was 4,475 of 4,564. Both ranges share a 2/256
cell at a given bit and confidence class. Finer bins separate them but
still lose to the unmodified model. This is an in-sample comparison.

## Reproduction and scope

Use Linux x86-64, GCC 14.2 and Lean 4.19. Run from the repository root.
Use a new output directory per checkpoint. Supply either the posterior forecast
with its 569,445-byte executable or the clocks forecast with its 569,379-byte
executable. CALGARY is the concatenated 3,141,622-byte target in manifest
order. The optional profile command accepts the posterior trace. Inputs
are checked against pinned hashes.

```sh
python3 -m optimization.x86 mixed-runs OUT FORECAST WINNER CALGARY
python3 -m research.shortest_x86.mixed_runs.profile FORECAST
python3 -m research.shortest_x86.mixed_runs.certificate
python3 -m unittest research.shortest_x86.mixed_runs.test_runs
lean -DwarningAsError=true research/shortest_x86/mixed_runs/MixedRuns.lean
lean -DwarningAsError=true research/shortest_x86/mixed_runs/Prices.lean
```

The run recodes all 18,022,496 main forecast records, checks interval
decoding of the coded bits and packs two complete images per policy.
The control must rebuild byte for byte. For each policy the reproduction command runs the smaller image
with an empty environment, empty working directory apart from the
reader, and no input. Success requires zero exit status, empty stderr and
every output byte equal to the target. The committed evidence covers both controls via byte-identical
rebuilds and prior native receipts, the smaller layout of all four posterior
variants, and the smaller layout of the best unequal-radix clocks variant.
Other images are charged at their actual built sizes and checked through
loader handoff and arithmetic replay only. The benchmark is manual.
CI runs small independent model comparisons and checks the frozen receipts
and Lean statements.

[results.json](results.json) records cumulative encode/build wall and CPU
seconds including replay and packing, starting with the pinned forecasts.
Each native entry records a separate wall time, CPU and peak RSS in KiB.
Several recorded native checks overlapped. The reproduction command
uses one reader at a time to bound memory. The duplicate posterior control
run and initial posterior 2/16 attempt received SIGKILL. The latter was
retried separately. The posterior control's earlier output matched the
target byte for byte. Control CPU and memory come from the
[posterior](../word_retention/native.json) and [clocks](../association/native.json)
receipts. Input preparation, including forecast generation, interrupted
attempts and exploratory diagnostics are outside the CPU totals.
The two price sweeps used 84.469 and 55.243 CPU seconds. Successful new
standalone comparisons used 5,989.975 CPU seconds on posterior variants
and 1,198.343 on the clocks finalist. Peak child RSS among those five
checks was 778,404 KiB. The clocks finalist took 1,210.182 seconds elapsed.

MixedRuns.lean proves the exponent threshold characterization, index
bounds, run update bounds, gate and integer forecast range. Prices.lean
checks each recorded size sum and attainment and lower bound across
the twenty measured images and the twelve unequal-radix images, both
jointly and per checkpoint. The Python tests tie these statements to the
receipts. The proofs assume the recorded measurements and do not certify
C++ or x86 semantics. Other schedules, learning rates, programs and neural
checkpoints remain outside this menu.
