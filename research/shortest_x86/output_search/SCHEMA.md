# Decimal record schemas in independent x86-64 search

Run on Linux x86-64 with Python 3.12, GCC 14.2, binutils 2.44 and NumPy
for the inherited control. Use new output directories outside the repo.
Each worker encodes the entire input in one stream. No chunking. Never
publish the resulting executables with corpus contents.

```sh
export OPENBLAS_NUM_THREADS=1
python3 -m optimization.x86 output-schema /path/to/file /tmp/raw-output
python3 -m optimization.x86 output-schema /path/to/calgary /tmp/cal-output --inherited --jobs 4
cd research/shortest_x86/output_search
python3 -m unittest test_schema test_distant test_inherit test_invent
lean -DwarningAsError=true Schema.lean
# Optional extra replays of trusted local builds only
python3 schema_check.py /path/to/calgary /tmp/cal-output
```

The default is the direct model 9 reader. The inherited option checks the
Calgary hash, regenerates the warm-neighbor predictor and distant XOR plan,
then requires a byte-identical PR #138 control. Both modes use the same
schema inference on raw bytes before applying any other transformation.
The original control is always priced first and wins ties. The report
names the cheapest complete executable. Only this executable is needed.
No archive dispatch, shared decoder or external selector changes.

## Search space

The outer label must be 2–48 printable ASCII bytes ending in a nondigit,
followed by a canonical unsigned decimal integer (1–8 digits) and LF.
Start after any nonprintable byte or at input start. Follow exact byte
length links between matching labels and keep the longest chain of at
least four complete records. A misleading last length can include unrelated
trailing bytes but still has to describe a span within the input.

Each frame votes at most once per (nested label, bias) pair. Choose the
most supported pair if at least half the records agree. The value is the
number of LF bytes after that field up to the frame end, plus a signed
constant. Only the first exact match per frame is replaced. Different
counts, formatting and missing fields survive as literals.

* **digits** replaces the decimal length and LF with a marker.
* **headers** also replaces the label.
* **counts** also regenerates matching nested fields.

Reserve absent bytes in the entire region, skipping offers when unavailable.
Zero padding keeps subsequent positions stable. It costs real packet bytes.
The generated reader first undoes distant XOR, then expands right to left.
The end of the following record gives the byte length once nested fields
are back in place. Labels are emitted as integer arrays. No input is
interpolated as C source text. The inverse loop and all learned constants
are charged through the complete linked ELF. Lean checks the abstract
field fallback, framed reconstruction and space inequality. Native replays
check code generation and arithmetic decoding separately.

This targets a family suggested by inspecting Immediata's
[Calgary submission](https://mattmahoney.net/dc/calgary-507906-r.zpaq).
No third-party code, label, offset, count or record size is supplied to
the inference algorithm. Calgary is a development set. The experiment
does not cover binary schemas, multiple simultaneous regions, arbitrary
delimiters or a search over all programs.

## Negative control

Write test_schema.fixture() to a file and run the raw command above.
The four packet sizes are 117, 93, 86 and 52 bytes respectively. Complete
ELFs cost 2200, 2280, 2336 and 2416 bytes. The unchanged control wins.
See schema_fixture.json for the full ledger.

## Full Calgary measurement

Flat scan learned 241 consecutive frames at 1593288..1970397 (end
exclusive), the outer label, and a nested line-count label with bias −1.
181 counts regenerated, 60 left literal. See schema.json for complete
hashes, constants, CPU and wall by phase, and process peak RSS in KiB.

| Plan | Packet | Other ELF bytes | Total | Encode + compile CPU s | Replay CPU s |
|---|---:|---:|---:|---:|---:|
| PR #138 |676175|3369|679544|59.19|82.32|
| digits |675629|3475|679104|49.14|67.00|
| headers |675603|3517|679120|53.35|64.80|
| counts |675401|3639|679040|51.22|74.99|

The last row saves 774 packet bytes for 270 extra ELF bytes. The
control rebuilt byte-identically. All four standalone runs reproduced
3141622 bytes. Only these four builds are compared. The complete search
including setup, generation, compilation, linking and verification used
518.23 CPU seconds and 324.08 wall seconds. Schema inference alone took
1.14 CPU seconds including input loading. Timings are single observations
under concurrent load. Encode includes host compilation. Row totals
also include reader compilation and linking. Peak values are per process
(worker then largest child), not simultaneous aggregate resident memory.

Both receipts use the shared incumbent checker. The four-image comparison
supplies an upper bound only. The unrestricted lower bound and gap are
unknown. The incumbent fields were added to the original measurements
during review, without rerunning the timed search.
