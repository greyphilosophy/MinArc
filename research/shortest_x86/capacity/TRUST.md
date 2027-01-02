# Two-round trust-region experiment on book1

Run from the repository root using Lean 4.19.0, Linux x86-64 and GCC 14.2.0.

```sh
python -m research.shortest_x86.capacity.trust /tmp/cal/book1 --reuse --jobs 8 --output /tmp/book1.run > /tmp/trust.json
python -m unittest research.shortest_x86.capacity.test_trust
```

Remove --reuse for fresh prices. The serial x86-64 entry point is
`python research/shortest_x86/standalone.py --trust-region /tmp/cal/book1 /tmp/book1.run`.
Keep executables local.

## Seven components

1. Restrict the search to differentiated 32×27 experts. Coordinates are early and late
   output rate numerators over 64, steering numerator over 16 and log2 miss budget.
2. Charge the whole stripped static ELF. Each row gives the terminated arithmetic
   stream and total sizes at -Oz, then with -fno-tree-ter or -fno-inline.
   Total minus stream covers headers, alignment, model initialization, compiled
   parameters, routing, switch, arithmetic reader and output. No side files.
3. Lean fits central differences to 33 points per round. Coefficients are center price,
   four twice-gradients and four diagonal second differences in local step units.
4. The final six coefficients are four times the mixed differences in lexicographic
   pair order. A separable additive cost has zero mixed difference.
5. Evaluate the quadratic at every admissible unseen integer point in the box.
   Lean's finite minimizer selects four successive proposals without replacement,
   scoring in 1/64 byte units. The tests independently reconstruct both rankings.
6. The pruning theorem requires a proved lower envelope. No such envelope was
   assumed here. Unmeasured proposals are outside the measured certificate.
7. Use the first proposal's absolute error against one quarter of its predicted
   gain. Expand on a positive, accurate forecast, otherwise halve the radius
   index. Recenter on the cheapest observed plan. The three step vectors are
   (1,1,1,1), (2,1,4,1) and (4,2,4,2). Stop at zero or after two rounds.

## Measurements

| Round | Center | Best stencil | Top proposal forecast | Measured | Next radius index |
|---|---:|---:|---:|---:|---:|
| 1 | 243,029 | 242,768 | 242,798.97 | 242,885 | 1 |
| 2 | 242,768 | 242,535 | 242,494 | 242,487 | 2 |

The first forecast missed by 86 bytes, enough to contract around the best
sample. The second prediction improved on its stencil by 48 actual bytes.
The first fit's steering gradient was +352.5 bytes per 25 percentage points.
After recentering it was −71.5 per 6.25 points. Both the center and the
measurement scale changed, so this does not isolate a single causal factor.

Across two overlapping stencils and eight trials there were 66 unique plans,
including 20 prices reused from phases-book1.json by input hash and plan.
The 46 new plans and 20 reused plans each have three complete build prices.
The winner [14,4,9,17] switched after 153,213 bytes, using 240,527 stream
bytes and 1,960 other bytes. Compared with the previous winner the stream
saved 582 bytes and the reader grew by 40. The writable segment reserves
119,097,475 bytes including output, separate from file size and excluding
stack. Build, search and Lean verification are offline costs.

The verified indices identify stage winners replayed from an empty directory
with empty environment and stdin from /dev/null against all 768,771 bytes.
The generated proof checks plan distinctness, domain, both stencil inclusions,
radius decisions and the minimum of 198 measured totals. The compiler,
measurements and recovery checks remain empirical. The winning rates are on
the second box boundary. This is neither a global nor a full local optimum
certificate.
