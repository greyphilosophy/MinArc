# Independent sequence search

See [online instruction grammar discovery](GRAMMAR.md) for the learned variants.

Use the Linux prerequisites and input contract from OBJECT.md. Run from
the repository root. These commands execute locally compiled native code.

```sh
python3 -m optimization.x86 output-sequence /path/to/calgary fresh-output
cd research/shortest_x86/output_search
python3 test_sequence.py
python3 test_object.py
python3 sequence_check.py --image /path/to/fresh-output/winner.run
lean -DwarningAsError=true Sequence.lean
lean -DwarningAsError=true SequencePrice.lean
python3 sequence_loss.py /path/to/calgary
```

Both grouping rules consume completed big-endian words in the detected
resource fork. Mode bits suggest an extension word. Rule 1 also tests
branch-like patterns and allows two extension words. These are causal
hypotheses, not validated instruction boundaries. The two optional inputs
combine a masked opcode with a modular difference from the last operand,
and predict the next opcode from a 4096-slot hashed table indexed by the
previous pair. Collisions are deterministic. No external dictionary is used.

Both rules tried neither feature, operand alone, successor alone and both
on the centered 64 KiB sample. Both chose both. Only these two finalists
and the control were priced end to end, including compiled boundaries.

| Reader | Packet | Overhead | ELF | Native CPU s | Row CPU s |
|---|---:|---:|---:|---:|---:|
| Control | 696940 | 2548 | 699488 | 36.012 | 60.266 |
| Rule 0 | 696201 | 2879 | 699080 | 35.419 | 61.327 |
| Rule 1 | 695965 | 2939 | 698904 | 42.322 | 66.884 |

All three reconstructed the 14 SHA-256 checked files exactly in manifest
order (3,141,622 bytes). Search CPU was 204.110 s including screening
(15.590), encoding, assembly, linking, native replay and comparisons.
The optional diagnostic added 48.040 s. Recovering the input from the
previous independent program added 33.560 s, totaling 285.710 CPU s.
Peak search child RSS was 73,216 KiB. Excludes tool installation,
development tests, proof checking, reporting and CI. Timing is single-run.

Ideal coding cost on obj2 fell from 56,544.45 bytes in object_loss.json
to 55,502.96. Whole-corpus packet savings were 975 bytes. The decoder
grew 391 bytes. State can affect later files. No per-file isolation is
assumed. Lean checks abstract state bounds, arithmetic, indexed reuse,
slot limits and the measured price rankings. The C semantics, native output
and measured prices are external evidence. The six unpromoted full
programs and other grammars are outside the comparison.
