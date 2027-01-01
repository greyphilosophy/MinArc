# Compact policies for the x86-64 neural router

Run from the repository root with Lean 4.19 on PATH.

```sh
python3 -m optimization.x86 proof-search compact-routes audit
python3 -m optimization.x86 proof-search compact-routes bench OUT SEED UPPER ROUTED CALGARY CONTROL --all-ties
```

Use fresh private OUT, the PR 188 seed (569,283 bytes), its cached
upper/forecast and routed/forecast, the 14 Calgary originals and the
PR 201 retrieval control (569,173 bytes). Omit --all-ties to stop at
the first attaining table. The extra replays measure the number of ties
and do not improve the minimum. The audit needs only committed aggregates.

## How much of the space matters?

The six-window experiment in PR 203 routes between two adaptive forecasts
using six causal history votes. Each of the six groups has four possible
lengths, with a table of 64 binary choices. The full product is 2^76.
The forecasts train identically for every route, which allows reuse of
the same two pinned traces for all 18,022,496 decisions.

1. Repeat the complete signature projection and both arithmetic readbacks.
   Only index 1742 has a charge at most 493,264 bytes in Q24 units.
   Its windows are 32, 1024, 1536, 65536, 233472 and 4 decisions.
2. Subtract the sum of the 64 per-cell minima from the byte budget in
   scaled bits. The slack is 48,490,416 units. Choosing the more expensive
   action in a cell spends the absolute difference of its two charges.
   Abandon that branch immediately if the difference exceeds the slack.
3. Only cells 11, 23, 44 and 52 can change. Changing both 44 and 52
   already costs too much. This leaves 12 masks. All share the same
   low zero byte and high all-ones byte.
4. The published run encoded and decoded all 12 streams. Five tied at
   493,264 bytes and seven used 493,265 after termination. These ties
   refer to the primary stream. Each fixed layout uses the same reader
   across its representable policies.

## Complete file prices

Each row includes 61,369 other fixed bytes. The four-byte configuration
contains both length and window indices. The reader itself identifies
the policy format. There is no external dictionary or model file.

| Format | Main | Packed reader | Config | Policy | Complete ELF |
|---|---:|---:|---:|---:|---:|
| PR 201 retrieval | 493,023 | 14,781 | 0 | 0 | 569,173 |
| PR 199 five | 493,277 | 16,259 | 4 | 4 | 570,913 |
| PR 203 six | 493,264 | 16,299 | 4 | 8 | 570,944 |
| Implicit low zero | 493,264 | 16,291 | 4 | 7 | 570,935 |
| Implicit high ones | 493,264 | 16,282 | 4 | 7 | 570,926 |
| Both implicit | 493,264 | 16,295 | 4 | 6 | 570,938 |
| Fold vote 3 | 493,275 | 16,262 | 4 | 4 | 570,914 |

The first three new formats restore constant bytes from the representation
rule, discarding any adjacent bytes included in the unaligned load. The
fourth moves vote 5 into slot 3, retaining only five votes. The omission
screen selected this group before building that reader. It uses the best
tied payload across all six possible omissions, with lengths 32, 1024,
1536, 4 and 233472. The experiment prices one folded reader. Other omitted
groups could yield different machine code costs.

Fixed bytes comprise 37,467 seismic bytes, 4,573 breaks, 18,249 raster
and 1,080 loader bytes. Four mapped terminal zeros take no file space.
The packed charge includes decoder instructions, initialization, constants
and shared seismic data. Weights adapt online. Even with a free policy,
the packed six-window reader must shrink to 14,535 bytes or less for a
strict win over the retrieval control with this payload and configuration.

## What Lean checks

The audit extends the PR 203 certificate. It rules out all other length
indices, proves sound pruning for arbitrary Boolean choices and checks
the exact list of 12 possibilities against the selected cells. It checks
edge reconstruction, the folded policy on every input, a lower bound for
each priced family and the attaining folded minimum under a replay premise.
The proof relaxes the edge formats to arbitrary policies for lower bounds.
The selected mask actually fits each format.

The counts after arithmetic termination, forecast generation, measured
charges, linked sizes and execution are empirical. The proof assumes
correct charge projection and normalized arithmetic transcripts. It
does not verify the machine code, prove an unrestricted Calgary minimum
or rule out other predictors and cheaper decoders.

## Execution ledger

All three listed programs reproduced all 3,141,622 bytes exactly in
manifest order with zero exit status and empty stderr. Each ran alone
in a fresh working directory with empty environment and stdin. These
are single runs on a shared machine and their wall times overlapped.
The other two layouts passed link and packet handoff checks and use
the same verified arithmetic stream. They were not separately executed.

| Standalone ELF | CPU seconds | Wall seconds | Peak RSS (KiB) |
|---|---:|---:|---:|
| PR 201 retrieval | 1,510.525 | 1,533.214 | 798,748 |
| Implicit high ones | 2,116.395 | 2,146.805 | 858,044 |
| Fold vote 3 | 2,222.122 | 2,251.888 | 857,888 |

The reference build, projection, two stream replays and link took 30.681
CPU seconds including 5.468 for scanner compilation and search. Validation
and pruning took 0.007, the four builds and handoff checks took 15.543,
and the optional eleven additional arithmetic readbacks took 108.923.
CPU includes parent and child work. The ledger starts from cached
forecasts. The Lean audit meters itself separately. Upstream generation,
development runs and CI are excluded. An independent early-stop run
reproduced all four executable hashes.
