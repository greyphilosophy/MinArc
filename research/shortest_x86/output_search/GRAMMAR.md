# Online instruction grammar discovery

Run from the repository root with the [Linux tools](PREDICTION.md) and
[resource-fork input contract](OBJECT.md). Use trusted data and tools.
Generated native programs run locally and emit raw bytes on stdout.

```sh
python3 -m optimization.x86 output-grammar /path/to/calgary fresh-output
cd research/shortest_x86/output_search
python3 test_grammar.py
python3 test_sequence.py
python3 grammar_check.py --image /path/to/fresh-output/winner.run
lean -DwarningAsError=true Grammar.lean
lean -DwarningAsError=true GrammarPrice.lean
python3 grammar_loss.py /path/to/calgary
```

The reader starts with zero counts. For each completed big-endian word,
it waits for three successors before voting on the next boundary. The
most frequent successor in the decoded history wins, with earlier offsets
winning ties. An inferred head consumes zero to two extensions according
to its votes. Past segmentations are never revised. This is a statistical
grammar of word groups. The experiment does not disassemble the object,
prove instruction boundaries or recover actual function calls.

A head learns which operand relation recurs most often among exact value,
equal position-relative target modulo 65536 and equal high byte. The
last operand of that head is the reference. A 16384-entry hashed table
predicts the next head after a recurring phrase. Collisions are allowed.
A 16-bit history shift preserves the latest pair before hashing. An
eight-bit shift folds a longer suffix. No learned tables ship in the ELF.

The two families replace or augment the previous sequence features.
Each crosses the two history shifts with either a modular delta or
a relation-derived prediction for the second new feature. All candidates
use learned operand types in the role key. All retain the enclosing
resource and alignment features. The lowest packet price on the same
central 65536 bytes promotes one candidate from each family. Both selected
16-bit shifts and relation predictions. The executable comparison charges
all code, header, alignment, constants and packet bytes.

| Program | Packet | Overhead | ELF | Decode CPU s | Row CPU s |
|---|---:|---:|---:|---:|---:|
| Previous reader | 695965 | 2939 | 698904 | 38.297 | 66.498 |
| Replace | 696268 | 3148 | 699416 | 59.767 | 105.438 |
| Augment | 695682 | 3486 | 699168 | 32.702 | 70.713 |

All three recovered the 14 manifest files in sequence exactly. Total
search CPU was 256.531 s including 13.876 s for the input and screen,
plus compilation, encoding, linking, replay, selection and comparison.
Peak search child RSS was 75,648 KiB. Recovering the source corpus from
the saved independent control took a separate 33.560 CPU seconds.
These are single-run measurements. Development, tool installation,
regression tests, final report generation, Lean and CI are excluded.

Lean checks the abstract vote rule, delay and grouping bounds, modular
operands, table reuse and slot capacity. A separate theorem checks the
the sample rankings and the best of the three complete prices. Native
semantics and price extraction are external measurements. Six candidates
did not advance beyond screening. No claim covers their full-corpus
prices or other possible grammars.

The optional best-challenger diagnostic measured 55,194.02 ideal bytes
on obj2, down 308.94 from the published 55,502.96. This is a fractional
loss estimate. The actual full packet shrank 283 bytes. Reader overhead
rose 547 bytes, so the combined model lost 264 bytes. The extra trace
cost 38.300 CPU seconds, bringing the measured total including input
recovery to 328.391 CPU seconds.

See [the smaller shared reader](COMPACT_GRAMMAR.md) for the matched
sequence and augmented builds, exact trace comparison and full prices.
