# Fibonacci routing on the x86-64 neural pair

Run from the repository root with Lean 4.19 on PATH.

```sh
python3 -m optimization.x86 proof-search fibonacci audit
python3 -m optimization.x86 proof-search fibonacci bench OUT SEED UPPER ROUTED CALGARY CONTROL
```

Use a fresh OUT directory, PR 188's 569,283-byte seed, its upper and
routed forecast files, the directory containing the 14 manifest originals,
and the 569,173-byte retrieval ELF. Only aggregate cells, timing and
execution receipts go into version control. The audit needs no private inputs.

## What changed

* Represent the positive scale ordinal 1–8 with its sparse Zeckendorf
  digits in ascending weight order. Append a one to terminate the Fibonacci
  word, then append the recurrence flag. The code fits the high 12 bits
  of the existing configuration field. Variable bit length saves no header
  bytes here. The low 20 bits hold the main length.
* Start with 4s and 7s for s = 4^(ordinal−1). Add adjacent lengths to
  generate six histories. At most 770,048 previous decisions are needed.
* Optionally replace the sixth vote by the sign of the predicted Q24
  loss difference, the sum of the two preceding differences. Implied
  decisions contribute zero. Both experts still learn every decision.
* Probe each mode with Fibonacci interval search. Scores can have several
  local minima, so cache the probes and complete both sides in Fibonacci
  order. A short bracket or equal probes trigger a local scan. No speedup
  from unsound pruning is included in the results.

## Full Calgary

One continuous stream, 3,141,622 bytes in research/calgary.sha256 order.
All 18,022,496 decisions use the pinned forecasts from the width 96 and
64 teachers. This is in-sample tuning. GCC 14.2, x86-64, one search worker.
Building, searching, linking and arithmetic readback took 46.75 seconds
wall and 47.14 CPU seconds with forecasts cached. The forecast training
cost is common and excluded from those times. Standalone execution starts
without forecast files and includes all online learning.

| Scale | Six windows | Five plus recurrence |
| ---: | ---: | ---: |
| 1 | 571094 | 571082 |
| 4 | 571106 | 571088 |
| 16 | 571079 | 571082 |
| 64 | 571082 | 571062 |
| 256 | 571057 | 571049 |
| 1024 | 571060 | 571046 |
| 4096 | 571043 | 571029 |
| 16384 | 571049 | 571023 |

The smallest new ELF costs 61,369 fixed bytes including side data,
16,343 packed reader bytes, 4 configuration bytes, 8 policy bytes and
493,299 arithmetic bytes. Each format has its own entry point so retaining
the original control adds no selector. The recurrence saves 26 bytes at
the largest scale and 20 against the best pure schedule. The control
still wins by 1,850. A second traversal produced identical ELF hashes
for all 16 rows.

## Scope of the certificate

For each of the 16 schedules every possible 64-bit table selects one
expert per cell. Loss is additive because the fixed teachers and router
state evolve independently of those selections. The auditor checks the
two teacher totals, the minimizing mask, the exact charge and the minimum
across all schedules. The smallest cellwise lower bound is just over
493,298 bytes. The best arithmetic readback attains its ceiling.

Lean proves the finite word properties, history bounds, conditional
extrapolation and interval rules, cellwise optimality, and the arithmetic
lower bound via QuantEnvelope. The generated certificate checks the 16
cuts and final price. This relies on faithful aggregate measurements,
the shared packed reader charge and valid normalized arithmetic
transcripts. The machine code and measurements are outside Lean. The
minimum covers 16 × 2^64 routes plus the unchanged control. Other neural
models, window seeds, layouts and arbitrary programs are outside scope.

## Standalone verification

Each isolated ELF returned status zero with empty stderr and exactly the
14 concatenated originals. Output SHA-256 was
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
Benchmarks used the same local machine. Other system load may differ.

| ELF | Wall seconds | CPU seconds | Peak KiB |
| --- | ---: | ---: | ---: |
| Control | 1191.66 | 1190.13 | 798364 |
| Best Fibonacci | 2148.55 | 2146.64 | 860064 |

These are successful isolated runs. Earlier signal-9 attempts under
memory pressure were discarded and are excluded from those timings.
