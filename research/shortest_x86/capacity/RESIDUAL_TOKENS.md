# Neural residual token search

Run from the repository root on Linux x86-64 with GCC 14.2, Python 3.12
and Lean 4.19. No external model or dictionary is needed by the images.

```sh
for f in book1 obj2 pic; do
  python -m research.shortest_x86.capacity.residual_tokens "/tmp/cal/$f" > "/tmp/$f.json"
done
python -m unittest research.shortest_x86.capacity.test_residual_tokens
lean research/shortest_x86/capacity/ResidualTokens.lean
```

The fixed comparator uses 32 parallel width-27 experts, mask 12, guide
(8,1), rates 9/64 and 7/64, steering 3/4 and 65,536 mistakes. This is
one capacity optimizer configuration. No full Calgary champion comparison
is implied. Use --output to retain the smallest image locally.

The encoder records each observed bit's integer probability numerator.
The parse charges the sum of rounded negative log probabilities in units
of 1/256 bit per byte, plus 8 bits for escaping the least frequent byte.
A four-byte reference costs an estimated 12 bits. Backward minimization
compares every matching phrase with the literal edge and prefers literals
on ties. Position is determined by suffix length. These prices only guide
search. Each transformed input gets its own full neural training and coding
pass, including its 65-byte prefix (marker and sixteen phrases). A marker
followed by zero quotes the marker. IDs 1 through 16 expand to four bytes.

Frequency seeds use overlapping occurrence counts. Residual seeds use
summed positive four-byte savings, an optimistic score because occurrences
can overlap. Replacement retains the twelve most used residual phrases
and fills the four vacancies in residual score order, allowing reentry.
All three dictionaries use the same residual boundary solver.

Each ledger row charges the entire static ELF including headers, model code,
inverse transform when applicable, dictionary in the arithmetic stream,
termination and padding. RAM for the second load segment and elapsed seconds
are recorded separately. The encoder trace (16 bytes per original byte) and
search workspace are temporary. Timings reflect concurrent jobs.
For each row the shortest of three compiler builds ran in an empty directory
with an empty environment and closed input via /dev/null. Output was
compared with the original bytes. Only measurements are checked in.

Lean proves the abstract escape round trip, frozen-price optimality given
Bellman inequalities and tightness, the overlap bound and reader break-even
rule. Tests bind the finite certificates to all twelve measured build sizes
per input. This does not prove the C++ implementation or global optimality.

## Measured ELF bytes

| Input | Plain | Frequency | Residual | Replacement |
|---|---:|---:|---:|---:|
| book1 | 244791 | 246105 | 246211 | 246165 |
| obj2 | 81720 | 82381 | 82533 | 82622 |
| pic | 54902 | 55542 | 55423 | 55474 |

Plain wins each search. The best phrase packets grew by 1058, 405 and
265 bytes respectively, before adding 256 reader bytes per executable.
Residual ranking improved on frequency ranking only on pic. On that input
replacement lowered the frozen price yet increased the actual stream by
51 bytes. Frozen loss is insufficient for deciding acceptance.
