# A smaller independent grammar reader

The opt-in `output-compact-grammar` command prices the two fixed models
from [the grammar experiment](GRAMMAR.md) that determine the break-even
point. It retains both C encoders as controls. The selected learned model
keeps the sequence keys and appends three keys with history shift 16
and relation prediction. The original eight-way search is unchanged.

## Reproduce locally

Use Linux x86-64, GCC with `-Oz`, GNU ld with `-z nosectionheader` and the
repository's Lean version. The checked run used GCC 14.2, binutils 2.44
and Lean 4.19.0. Use trusted inputs. Choose a fresh output directory
outside the checkout. All six images in that directory contain the input.
Do not commit them. Run from the repository root.

```sh
python3 -m optimization.x86 output-compact-grammar /path/to/calgary /tmp/compact-run --jobs 4
cd research/shortest_x86/output_search
python3 -m unittest test_sequence test_grammar test_compact_grammar
python3 compact_check.py --images /tmp/compact-run
lean -DwarningAsError=true CompactGrammar.lean
lean -DwarningAsError=true CompactPrice.lean
```

The default is one job. Single files containing a recognized fork are
also accepted. The certificate and image check target the recorded Calgary
build. Different toolchains may change prices and image hashes.

## Shared operations

* A fixed-width history shift of 16 drops the older word. The low half of
  the old history is the previous learned head. The two-word key is
  identical to the sequence key *formula*, even if its arguments differ.
  Both calls use one install routine, including the first hash fold,
  with masks 4095 and 16383. Each writes to its own old key before
  looking up the new one, even on collisions.
* Both state blocks start with the head, key, remaining count, depth
  and shifted tag. The shared role routine emits the first context and
  returns the head, role and successor. Separate state keeps an extension
  in one parser from shifting the other. No learned table ships in the file.
* The fixed parser uses a contiguous low-six-bit range and two overrides
  after the high-nibble exception. Delayed and per-head votes use the same
  strict three-way maximum. A 32-byte production packs two count triples,
  then the last operand and position. A single unaligned store rotates
  two words of recent history. No counters are narrowed.
* The assembly assumes the project's fixed-address, non-PIE link and
  SysV ABI. It is specialized to the two selected plans. Other grammars
  keep the C path. It is stateful for one stream per process.

## What the checks establish

The benchmark validates each of the 14 source digests before concatenating
the manifest. Each encoder pair must match on all 25,132,976 little-endian
16-bit probability values and every packet byte. Each image runs in a fresh
process with empty environment and null stdin. A failure, stderr or any
stdout difference aborts the run. The two original executable digests must
also match PR #118 in the ledger check.

The native differential probe compares all six contexts with the C headers
over two million positions, covering every fixed head, all three depths
and operand kinds, and checks output guards. Synthetic regression tests
also compare both encoder pairs and replay all six readers.

Lean proves the history reduction for arbitrary, independently scheduled
head events, bounds on the two tables and rule layout, the length and
vote rewrites, role fields, operand arithmetic and break-even conditions.
The price proof covers the six recorded images only. Native execution,
compiler output and the measured prices are checked outside Lean. Other
plans, compiler flags, inlining choices and instruction sequences remain
outside this comparison.

## Calgary results

The original C builds are byte-identical to PR #118. The shared rows
keep its `-Os` and stripped ELF layout. The small rows apply `-Oz` and
`ld -z nosectionheader` to **both** readers. Code includes the direct
output stub. Trailer includes the section names, padding and section
headers. File bytes are packet plus headers, code and trailer.

| Reader | Packet | Headers | Code | Trailer | Overhead | Total | Decode CPU s | Build and replay CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| seq-reference | 695965 | 232 | 2429 | 278 | 2939 | 698904 | 75.146 | 76.496 |
| seq-shared | 695965 | 232 | 2314 | 281 | 2827 | 698792 | 63.092 | 63.743 |
| seq-small | 695965 | 232 | 2280 | 0 | 2512 | 698477 | 80.202 | 80.801 |
| aug-reference | 695682 | 232 | 2971 | 283 | 3486 | 699168 | 86.399 | 87.057 |
| aug-shared | 695682 | 232 | 2592 | 278 | 3102 | 698784 | 63.251 | 64.864 |
| aug-small | 695682 | 232 | 2558 | 0 | 2790 | 698472 | 80.942 | 81.359 |

With unchanged flags, the augmented reader saves 379 code bytes and
5 trailer bytes. The small build saves another 34 code and 278 trailer
bytes, for a 696-byte reduction overall. Its 2,790 bytes of overhead
consist of 232 header bytes, 1,960 bytes of predictor code, 548 bytes of
grammar code and a 50-byte output stub. The sequence-only module uses
270 grammar bytes. Thus the learned keys cost 278 more bytes and save
283 in the packet. The five-byte win applies to this matched pair.
The prior 698,904-byte control is 432 bytes larger than the winner.

### Cost of measurement

The four-job run took 409.397 wall seconds and 788.909 CPU seconds
(763.534 user and 25.375 system). These totals include source checks,
four instrumented encodes, trace and packet comparisons, six builds and
standalone replays, image writes, and selection. Compiling the encoders,
assembling shared objects and the emitter, encoding and recording traces
took 332.196 CPU seconds. The two sequence setups used 73.215 and 87.486,
and the two augmented setups used 82.197 and 89.298. Each shared setup
serves two builds and is counted only once. The six build-and-replay
measurements sum to 454.321, including 449.031 for native replay.
The remaining 2.392 covers orchestration, input, comparisons and reporting
through the final timer reading. CPU figures are single runs under load.
The fastest measured augmented replay used the shared build.

The winner reserves 76,974,224 zero-initialized bytes at runtime, versus
74,540,136 for the small sequence control. Peak reported RSS was 121,844
KiB for the parent and up to 75,648 KiB for an individual worker's child.
These are separate high-water marks, not a simultaneous memory total.
Each trace takes 50,265,952 temporary bytes. Only digests enter the ledger.

The corpus was already available locally. The benchmark excludes final
JSON serialization, development, tests, proof checking and patch creation.
Separately timed work included a preliminary full reference encode with
trace and hashing (55.564 CPU seconds), eight regression tests (51.141),
the sequence, grammar and first compact Lean checks (16.926), the updated
compact proof (13.357), and the final image check, price proof and ninth
regression test (6.598). Exploratory compilation and edits were unmetered.
