# Joint output learning rates, steering and phase changes on book1

From the repository root, with Lean 4.19.0 and GCC 14.2.0 on Linux x86-64, run

```sh
python -m research.shortest_x86.capacity.phases /tmp/cal/book1 --jobs 7 --output /tmp/book1.run > /tmp/prices.json
python -m unittest research.shortest_x86.capacity.test_phases
```

The optimizer also exposes the serial search through
`python research/shortest_x86/standalone.py --phases /tmp/cal/book1 /tmp/book1.run`.
Use a local executable. The committed ledger contains hashes and measurements only.

## Experiment

Keep the 32×27 differentiated experts (mask 12) and hidden learning rule.
Each plan is [early output rate numerator, late output rate numerator,
steering numerator, miss budget]. Cross {9,11}/64 with {7,6}/64,
{1,2,3,4}/4 and {0,65536,131072,262144}. Steering s applies throughout.
Before class weighting the update uses (y−p)+s(p−q) for individual forecast p,
ensemble forecast q and observed bit y. Both layers use the steered error.
Full steering removes the individual error term in exact arithmetic.

Budget zero uses the prior quarter-length switch. Otherwise count disagreements
between the coded bit and the prediction (quantized probability ≥ 32768 predicts one).
Switch at the next byte boundary after the budget is reached. The reader uses
decoded history, so there is no transmitted boundary. The ledger's switch is
the number of early bytes, including the entire input if the budget never fires.

## Accounting and certification

Each sizes array prices complete stripped static executables at -Oz, then
-Oz with -fno-tree-ter, then -Oz with -fno-inline. Subtract stream from
the minimum to get the entire reader including ELF headers, alignment,
constants, routing, learning, phase logic and output. The arithmetic stream
includes termination. Initial state is reconstructed locally. The ram field
is writable segment size including output, separate from file bytes and
excluding stack. Search and proof generation are offline.

For each steering and budget pair, replay the cheapest rate pair from an
empty directory with empty environment and closed input via /dev/null.
Check exact stdout against all 768,771 input bytes. The verified hashes
follow grid order by steering then budget.

Phases.lean proves coverage, irreversible switching, synchronization given
matching histories and an integer steering identity. The generated Lean
certificate checks the measured grid and minimum across all 192 prices.
Measurements, compiler behavior and floating-point execution remain empirical.
No claim extends to other rates, transition rules, architectures or files.

## Results

The winner changes output rate from 11/64 to 6/64 after 153,156 bytes,
when the cumulative miss count first reaches or exceeds 131,072 at a
byte boundary. Steering is 1/2. The -fno-tree-ter build costs 241,109
stream bytes plus 1,920 reader bytes, or 243,029 bytes. Its writable
segment reserves 119,097,475 bytes.

One path through the measured grid separates the gains. Effects may interact.

| Change | ELF bytes | Incremental saving |
|---|---:|---:|
| Prior 9→7, 25%, fixed quarter (identical ELF hash) | 243,849 | — |
| Rates 11→6 | 243,576 | 273 |
| Steering 50% | 243,050 | 526 |
| Adaptive 131,072 misses | 243,029 | 21 |

At the winning rates and steering, 65,536 misses cost 243,112 bytes and
262,144 cost 243,188. The best early and late rates both lie on the
tested boundary. A follow-up should widen those ranges before interpreting
the grid winner as a local optimum.

Best full ELF bytes after optimizing the two rates independently within each cell:

| Steering | Fixed quarter | 65,536 misses | 131,072 misses | 262,144 misses |
|---|---:|---:|---:|---:|
| 25% | 243,576 | 243,674 | 243,571 | 243,692 |
| 50% | 243,050 | 243,112 | 243,029 | 243,188 |
| 75% | 244,403 | 244,168 | 244,276 | 244,646 |
| 100% | 287,047 | 286,309 | 286,806 | 288,204 |
