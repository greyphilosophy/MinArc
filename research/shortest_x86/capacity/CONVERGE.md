# Trust-region continuation on book1

The quadratic search in TRUST.md supplies a starting ledger. The continuation
uses derivative-free direct search with an integer trust radius. It retains
the full measured ledger across moves and has no round cap. The quadratic
model is not extrapolated away from its fitted region.

Run from the repository root with Lean 4.19.0 and GCC 14.2.0 on Linux x86-64.

```sh
python -m research.shortest_x86.capacity.converge /tmp/cal/book1 --reuse --jobs 10 --output /tmp/book1.run > /tmp/convergence.json
python -m unittest research.shortest_x86.capacity.test_converge
```

Omit --reuse for a fresh quadratic seed. The integrated serial entry point
is `python research/shortest_x86/standalone.py --converge /tmp/cal/book1 /tmp/book1.run`.
Reuse needs a matching input hash and assumes the same build environment.
Keep the executable local.

## Policy and scope

Plans encode the two output rates in 64ths, steering in 16ths and the
log2 cumulative bit miss budget. Keep the same differentiated 32×27 experts.
The late rate is 1 through 16, below the early rate which is at most 64.
Steering spans 0 through 16 and the budget exponent spans 1 through 29.

Start at radius 2. Poll both signs of each coordinate, plus the coupled
direction (+early, −late, +steering, 0) and its reverse. The step sizes
are (r, min(r,2), min(r,2), 1). Skip infeasible moves. In each of the first
four rounds include one preset probe drawn from a spread of rates, steering
and switch budgets. A probe can be close to the moving incumbent.

Accept only strict savings in complete executable bytes. Double the radius
up to 8 after a win. Otherwise halve it down to 1. Stop only after all
probes and a complete unsuccessful unit poll. A probe win reopens the
search. Converge.lean proves that 45 × incumbent bytes + 9 × probes left
+ radius strictly decreases. It also proves the stopping criterion and
the poll minimum given correct comparisons.

The ledger stores each round as [entering index, radius, tested indices,
leaving index]. The generated Lean certificate checks the trace, final
feasible unit neighborhood, distinct plans and minimum across all recorded
build prices. It does not bound other directions, distant untested points,
or other architectures. Measurements and decoder execution are empirical.

## book1 results

Starting with 66 measurements from trust-book1.json, the continuation
built 93 more plans. Across 16 rounds it accepted 11 changes. All 11
accepted images reproduced all 768,771 bytes in an empty working directory
with empty environment and stdin from /dev/null. The executable hashes
are in the rows referenced by verified.

| Round | Radius | Accepted plan or retained incumbent | ELF bytes |
|---|---:|---|---:|
| Seed | | 14,4,9,17 | 242,487 |
| 1 | 2 | 32,2,10,17 (probe) | 242,105 |
| 2 | 4 | 32,2,10,16 | 241,802 |
| 3 | 8 | 40,2,10,16 | 241,700 |
| 4 | 8 | 48,1,8,16 (probe) | 241,613 |
| 5 | 8 | 48,1,10,16 | 241,428 |
| 6 | 8 | 56,1,10,16 | 241,307 |
| 7 | 8 | 64,1,10,16 | 241,239 |
| 8 | 8 | 64,1,10,15 | 241,188 |
| 9 | 8 | 64,1,12,15 | 241,010 |
| 10–13 | 8,8,4,2 | 64,1,14,15 | 240,859 |
| 14–16 | 1,2,1 | 64,1,15,15 | 240,339 |

The first probe beat the first regular poll by 22 bytes. The second and
third probes cost 243,927 and 252,856 bytes. The fourth was by then near
the moving center and beat the regular poll by 24 bytes. These comparisons
do not establish disconnected valleys or a counterfactual search outcome.

The best static x86-64 ELF switches after 33,061 bytes at a budget of
32,768 misses. Its terminated stream costs 238,395 bytes. The other 1,944
bytes include headers, padding, compiled parameters, initialization,
prediction, switching, decoding and output. No side files are required.
The three sizes are 240,371 (-Oz), 240,339 (also -fno-tree-ter) and
240,467 (instead -fno-inline). Relative to the seed the stream saves
2,132 bytes and the reader saves 16. The writable segment including output
is 119,097,475 bytes, excluding stack. Offline search, compilation and
proof checking are outside the delivered ELF.

All seven feasible final moves lose. The closest is doubling the budget
(+62 bytes). Reducing the early rate costs 71, raising the late rate 734,
decreasing steering 520, increasing steering 33,208, halving the budget
622 and the feasible reverse coupled move 1,087. Both rates are at the
domain boundaries. The grid does not resolve steering between 15/16 and 1.
