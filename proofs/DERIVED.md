# Predictor-derived alphabets

The new opt-in `--derived-alphabets` option includes the universal
`--bank` and `--alphabets` menus. The older candidate wins a byte tie.
Current readers accept prior formats. The MNAA archive version adds OCPD
to the combined alphabet format. The history and calibration state restart at the
member boundary and persist across regions. The decoder derives this
state from the member itself. There is no corpus dictionary or training
trace on the wire.

## Causal rules

For each node of the current byte trie, record the most recent byte
position at which each outgoing edge occurred, indexed by context.
Only completed decisions enter the table. At the start of a new byte the
preceding bytes determine the contexts. At an internal node of the trie
only the current byte's already decoded bits are known. The following
supports are available, with windows measured in bytes.

| ID | Preceding context | Window |
| --- | --- | ---: |
| 00 | none | 4096 |
| 01 | none | 65536 |
| 10 | previous byte | 65536 |
| 11 | previous two bytes | 1048576 |

Missing contexts abstain. If neither or both children have occurred, keep
the ordinary probability. A singleton can help in two ways.

* **Hard selection.** The encoder can select a support only when every
  singleton it predicts in the selected span agrees with the input. It
  checks the observed bits and charges for the transmitted choice. The
  decoder infers these bits from history and both sides update all models.
* **Soft correction.** Use the last singleton in table order. Track
  predicted and actual counts of departures from that support, grouped by
  ID, bit position and probability bucket. A smoothed ratio in [1/8, 8]
  changes the odds of a departure. Both outcomes retain nonzero
  probability. Calibration uses forecast zero for learning regardless of
  which forecast wins. This keeps all candidate histories synchronized.

One additional flag per 16 KiB region enables the soft correction. Then
a prefix program uses 0 to abstain, 10 to split in half recursively or
11 followed by a two-bit support ID. Splits require at least 128 bytes.
Each flag and program comes after the predictor selector and before the
[previous recursive schedule](ALPHABET.md). A hard decision takes priority
over a soft correction. A fixed recursive restriction takes priority over
both. No future input is assumed known to the decoder.

The encoder proposes temporal splits using estimated information under
forecast zero. It measures complete terminated intervals with and without
the proposed hard schedule and with and without soft calibration for each
of four forecasts. The local switching solver includes these costs. This
is a bounded candidate search. The selected history program may overlap
existing restrictions, and the measured cost comparison includes that
overlap. The three last-seen tables occupy about 128.5 MiB in memory per
active native process. This is temporary memory.

## Evidence and scope

[Derived.lean](Derived.lean) proves the sliding-window last-seen identity,
singleton criterion, rejection of inconsistent forced decisions, state
synchronization for valid decisions, positive escape mass under clamping,
and decoding of the combined schedule with its unused suffix. It checks
the arithmetic accounting and derives a conditional counterexample to
optimality at the prior price in the extended language. These proofs
assume common deterministic state transitions. They do not verify the
C++ implementation or the global optimality of its search.
[DerivedReplay.lean](DerivedReplay.lean) uses decoder-reported boundaries
to parse and re-emit the measured descriptors.

The benchmark uses the 14-file Calgary manifest in alphabetical order,
one 8 MiB-capacity member, GCC 14.2 on x86-64 Linux and the default four
threads. A shared installed decoder is assumed. Both archives include
the same 143-byte directory, 48-byte archive header, 40-byte frame and
123-byte native model header. Costs below are in bits except the total.

| Component | Recursive | Predictor-derived |
| --- | ---: | ---: |
| Directory, frame and headers | 2832 | 2832 |
| Predictor selectors | 259 | 267 |
| All alphabet descriptors and flags | 839 | 1342 |
| Arithmetic renormalization | 4981875 | 4980882 |
| Termination and guard | 416 | 416 |
| Padding | 3 | 5 |
| **Complete bytes** | **623278** | **623218** |

The change saves 60 bytes after charging the extra signaling. See the
[bit audit](../evidence/derived.json) for the rule breakdown.

## Reproduction

Use new destination directories and a folder containing only the 14
originals. The harness checks every source hash, unpacks the archive and
compares the names and content of all files exactly. The trace and logs
are only for independent inspection.

    bash core/build.sh
    python3 selftest.py
    bash proofs/check-v1.sh
    python3 research/alphabet_benchmark.py . /path/to/calgary control --bank --alphabets
    MINARC_VERBOSE=1 python3 research/alphabet_benchmark.py . /path/to/calgary experiment --bank --derived-alphabets 2>encoder.log
    tail -c +232 experiment/Calgary.mfd >packet
    MINARC_ALPHABET_TRACE=1 core/outcomes decode packet >solid 2>trace
    python3 research/derived_audit.py packet encoder.log trace schedules
    mkdir -p build/proofs
    export LEAN_PATH="$PWD/build"
    for name in Witness Splice Alphabet Derived; do lean -o build/proofs/$name.olean proofs/$name.lean; done
    lean --run proofs/DerivedReplay.lean schedules

The Calgary audit parsed 192 soft flags, 324 history-program bits and
826 recursive-alphabet bits. Soft mode was enabled in 99 regions and
hard constraints in 28. They can overlap. Of 29 hard leaves, 27 used
the global 65,536-byte window. The trace counted 551,874 decisions
forced by history before applying the previous rules, and 864,715
implied decisions in total after combining the rules. These counts
do not establish separate compression gains for the two modes.

The control SHA-256 was
`512ac678c46bd6f66391996fa6d0a5842d4ad683b2b3ae8b2229bb26d705b010`.
The new archive SHA-256 was
`c70edb3daf995a2b55589dbf80b7fce1410380de95216ffa1e595b8c4dccc436`.
