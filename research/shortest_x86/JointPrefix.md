# Joint Calgary prefix search

This optional x86-64 search starts from the 572,716-byte adaptive reader
and checks a second pinned control, the 572,622-byte shared reader.
It varies the online mixer that encodes the normalized decoder and the
4,800-byte seismic header. It keeps the 497,026-byte main arithmetic
stream fixed. None of these experiments retrain the heavyweight inner model.

## Reproduce

Use Linux x86-64, Python 3.11+, GCC with GNU binutils, seccomp user
notification, and Lean 4.19.0. Run in research/shortest_x86 with REF set to
the pinned 572716 executable and SOLID set to the 14 files concatenated in
manifest order. Use a fresh working directory on an executable filesystem.

```sh
set -e
W=$(mktemp -d)
for phase in grid boundary address shared
do
  python composition_search.py "$W/$phase" "$REF" "$SOLID" "$phase"
done
python factor_store.py "$W/final" "$W/shared"
python certify_composition.py "$W/receipt.json" "$SOLID" "$W/final" \
  "$W/grid" "$W/boundary" "$W/address" "$W/shared"
python replay_composition.py "$W/final/packed" "$SOLID"
python -m unittest test_composition_search
python certify_composition.py
```

The last command rechecks the committed ledger with Lean. A fresh search
validates the generated assembly through the MinArc handoff observer.
The last link reproduces the shared control first. It emits one copy of
the weight address computation and jumps over the history advance for
the prefix key. All three history keys still advance once.

## Measured grammar

| Phase | Trials | Minimum complete bytes |
|---|---:|---:|
| History spacing, state sharing, header XOR stride and update rule | 36 | 572716 |
| Stream cut and update rule | 12 | 572716 |
| Context hash multipliers | 12 | 572707 |
| Previous-row history, hash multiplier and update rule | 16 | 572622 |
| Shared address store on the shared finalist | 1 | 572615 |

The first grid takes the product of 4, 8 and 12 bit key spacing, 7 or
8 bits per history key, identity or XOR against byte 1 or 25 back,
and two joint bank-rate and decay schedules. Header differencing is
inverted in order. Changing the stream cut by -32, -8, 0, 8, 32 or 128
changes how many bytes get predicted instead of copied. The shared
reader splices five prior-row bytes with three recent bytes. All
programs use the same target inner ELF. Control repeats leave 74 unique
ELFs. This is a union of small searches. It does not cover their full
Cartesian product.

The winner costs 991 bytes of ELF headers, code and constants, 104 mask
bytes, 12,736 arithmetic bytes including termination, and 558,784 tail
bytes (37,781 seismic, 497,026 main, 5,702 side, 18,275 picture).
There is no external model or selection file. The cost is the entire
single ELF producing stdout. Parsons's 561,481-byte contest package
uses a different output and packaging contract. No inclusion or
impossibility conclusion about that algorithm follows from this gap.

Lean checks key bounds, state reuse, XOR inversion, the stream split,
history splice, store address list, conditional replay, grammar coverage
and the minimum of the recorded prices. Compiler output, machine
execution, timing and the measured byte counts are empirical inputs.
The search charges preparation, compiling, encoding, linking and observing
every handoff. CPU is user plus system including children. Phase wall
times overlap. The reported peak is for a process, not aggregate RSS.
Development retries and the independent control replay are outside the
reproducible benchmark.
