# Cumulative byte-expression search

From the repository root on Linux x86-64, use Python 3.12, NumPy 2.3,
GCC 14.2, binutils 2.44 and Lean 4.19. Output paths must be new.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m optimization.x86 output-inherit /path/to/calgary run1
python3 -m optimization.x86 output-inherit /path/to/calgary run2 --library run1/next.json
cd research/shortest_x86/output_search
lean -DwarningAsError=true Inherit.lean
python3 -m unittest test_inherit test_invent
```

## Protocol

Recompute the [previous expression ranking](INVENT.md) using the known
lag from the [residual screen](RESIDUAL.md). Require the exact earlier
control ELF hash. Both arms start with that native reader. Cold refers
to the proposal grammar only. Both readers already contain the parent's
operations. The synthesis sample comes from the same corpus being priced.

1. Convert the three depth leaders from the winning bundle into trees
   over relative tap indices, preserving operand order.
2. Count recurring subtrees across all 18 finalists, including losers.
   Intern each repeated non-leaf once. The eight starting trees include
   five additional shared fragments. They are encoder-side abstractions.
3. Draw both operands independently. After 64 distinct sample signatures,
   offer the eight best so far as operands too. Each warm proposal directly
   references at least one imported tree. Only validated operations and
   integer tap indices are emitted. Trees expand inline in the reader.
4. Rank by empirical conditional byte cost on 8,192 positions plus a
   heuristic one bit per C expression character. Neither that penalty nor
   equality on this sample certifies equivalence or executable size.
5. Keep the parent on ties. On a strict native win, promote the winning
   bundle, remove duplicate trees and trim the vocabulary to 16 entries
   with depth at most 12. Otherwise preserve the library. Individual
   effects within a winning bundle have not been isolated.

Each arm prices 256 distinct nonconstant sample outputs and links two
full readers. Duplicate draws, tree complexity and CPU time can differ.
The second arrangement was added after the first pair lost. It reuses
the three finalists, replacing slots 8, 13 and 14 with contexts paired
with delays w−1, w+1 and 2w. The original arrangement uses slots 6, 8
and 13 paired with w. This changes both the slots and the neighbors.
The CLI runs both arrangements together. The ledger sums two sequential
stages including repeated setup, excluding time between experiments.

No corpus, binary, compiler or library is required to run a finished
reader. It emits the manifest concatenation without directory metadata.
All ELF bytes are charged. The prior discovery ledgers, JSON vocabulary
and search scripts are encoder inputs only. Startup, proof checking, CI
and separate tests are outside the measured benchmark. Reused historical
runs cost 460.023 CPU seconds for residual discovery and native pricing
and 298.840 CPU seconds for the previous expression experiment.

Lean models parameterized promotion, composition, subtree substitution,
bounded library updates and finite selection. The numeric result trusts
the measured ledger. Native replay checks the compiler and reader outside
Lean. Only these five emitted executables participate in the certificate.

## Calgary results

| Plan | Packet | Remaining ELF | Total | Encode CPU | Other build CPU | Replay CPU | Wall |
|---|---:|---:|---:|---:|---:|---:|---:|
| parent | 676713 | 3199 | 679912 | 50.862 | 0.191 | 44.244 | 96.743 |
| cold | 676666 | 3254 | 679920 | 34.937 | 0.825 | 68.722 | 104.659 |
| warm | 676688 | 3240 | 679928 | 73.527 | 0.271 | 95.001 | 209.314 |
| cold_neighbor | 676475 | 3301 | 679776 | 62.578 | 0.384 | 108.396 | 249.351 |
| warm_neighbor | 676391 | 3289 | 679680 | 69.051 | 0.380 | 64.823 | 196.062 |

All times are seconds. Encode includes encoder compilation. Total cost
was 665.967504 user + 9.329647 system = 675.297 CPU,
857.363 wall. Peak RSS for driver and largest child was
41576 and 73344 KiB respectively. Starting vocabulary
154 bytes, successor 273 bytes, neither shipped.
Each reader reproduced 3,141,622 bytes.


The matched cold and inherited arms used 275.892 and 303.448 CPU seconds
including setup, builds and replays, excluding shared work. This is an
equal proposal and link budget, not equal seconds. Inheritance saved 96
bytes over the best cold arm. The other 136 bytes of the 232-byte gain
were also available without inheritance. The three new trees combine
repeated fragments from the earlier finalists, including subexpressions
outside the earlier winning bundle. Their individual contributions are
unknown. For example the first adds (u + u) to ((a + u) + a), where u
is the delayed byte and a the previous byte. The warm layout used these
with distinct neighboring bytes. The result is in-sample evidence on
Calgary, not a guarantee of continued improvement.
