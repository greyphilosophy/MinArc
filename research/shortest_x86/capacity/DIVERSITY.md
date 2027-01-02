# Differentiated parallel experts

From the repository root with GCC 14.2, binutils 2.44 and Lean 4.19:

    python -m research.shortest_x86.capacity.diversity /path/to/book1 --jobs 6
    python -m unittest research.shortest_x86.capacity.test_diversity

This opt-in optimizer compares all 16 subsets of four modifications and
four central output rates. Each architecture uses the same 32 independent
width-27 recurrent experts, seed rule, equal probability averaging, shared
order 0–4 prior, embedding step and raw bytes. The plan is
[mask, count, width, center]. Low expert index bits split the population
evenly on independent axes. Each joint assignment occurs twice.

| Bit | Axis | When enabled |
|---|---|---|
| 1 | Output step | Center minus or plus one, divided by 64 |
| 2 | Recurrent retention | 5/8 or 7/8 instead of 6/8 |
| 4 | Context | Last four or last three bytes for the longest embedding key |
| 8 | Training objective | Weight error by 1.5 for the preferred preceding-byte class and 0.5 otherwise, applied to both updates |

The two classes are ASCII lowercase and everything else. Both prediction
and training use the same causal context key. Only completed bytes choose
the class. Mask zero reproduces the prior control. All four axes have
specific implementations here. Negative results do not rule out other
memory structures, context definitions or objectives.

Diversity.lean checks coverage, balanced coefficient sums, bounded context
and the interaction identity. The driver generates an exhaustive Lean
price certificate from the ledger. It compares complete ELF sizes in
order -Oz, -Oz -fno-tree-ter, -Oz -fno-inline. Each includes arithmetic
termination, initialization, expert settings, framing, code and padding.
Reader bytes equal total minus stream. RAM is the writable load segment
including output and excludes stack and file mappings.

For each mask, replay the cheapest rate and build (first in ledger order
on ties) in an empty directory with empty environment and no input.
Recovery compares all 768,771 bytes. Only these representatives require
execution. Hashes are in mask order. Measurement, floating point and
machine execution are external to Lean. The minimum is limited to this
grid, this reader and this toolchain.

The equivalent serial entry point is standalone.py --diversity INPUT OUTPUT.

## Raw book1 result

Best total bytes per mask after rate and reader selection. Order of axes
is rate (R), retention (H), context (C), objective (O).

| Mask | Axes | Rate numerator | Stream | Reader | Total |
|---:|---|---:|---:|---:|---:|
| 0 | control | 6 | 243137 | 1728 | 244865 |
| 1 | R | 6 | 243129 | 1728 | 244857 |
| 2 | H | 7 | 243096 | 1744 | 244840 |
| 3 | RH | 6 | 243094 | 1760 | 244854 |
| 4 | C | 7 | 242797 | 1792 | 244589 |
| 5 | RC | 7 | 242787 | 1808 | 244595 |
| 6 | HC | 7 | 242763 | 1808 | 244571 |
| 7 | RHC | 7 | 242760 | 1824 | 244584 |
| 8 | O | 7 | 242903 | 1776 | 244679 |
| 9 | RO | 7 | 242909 | 1808 | 244717 |
| 10 | HO | 7 | 242883 | 1808 | 244691 |
| 11 | RHO | 7 | 242889 | 1824 | 244713 |
| 12 | CO | 7 | 242654 | 1840 | 244494 |
| 13 | RCO | 7 | 242653 | 1872 | 244525 |
| 14 | HCO | 7 | 242649 | 1856 | 244505 |
| 15 | RHCO | 7 | 242653 | 1888 | 244541 |

The minimum saved 483 stream bytes and added 112 reader bytes. Writable
memory remained 119,097,475 bytes. Mask 14 saved another five stream
bytes over mask 12 but added 16 reader bytes. The ledger's local_minima
field enumerates points with no strictly cheaper neighbor when toggling
one axis or stepping the central rate by one. Only mask 12 at 7/64 met
that criterion. This Python check describes the sampled graph alone.
It gives no bound for other learning rules, partitions or document types.
