# What a shorter intermediate buys on Calgary

The best full x86-64 ELF in this 8 × 3 search is **571,467 bytes**.
The incumbent from [the curvature experiment](../curvature/README.md) rebuilt
byte for byte at 571,520. The output contract is the concatenation of all 14
file contents in manifest order. The ELF is the entire description. It
does not restore filesystem names or metadata.

| Charged bytes | Control | Winner | Change |
|---|---:|---:|---:|
| Loader and mask digits | 1,102 | 1,102 | 0 |
| One packed reader including seismic headers | 13,201 | 13,170 | −31 |
| Main including both object files | 496,533 | 496,533 | 0 |
| Seismic payload | 37,781 | 37,781 | 0 |
| Side stream | 4,628 | 4,628 | 0 |
| Picture | 18,275 | 18,253 | −22 |
| Total | 571,520 | 571,467 | −53 |

The winning change divides Hamming distance by two instead of three when
weighting previous picture patches. The raw reader prefix shrinks from
25,320 to 25,288 bytes. Each build packs the full prefix with 4,800 bytes
of seismic headers, then links and strips the final file. This includes
all selected rules, constants, tables and alignment. No separate selector,
weights or trace accompany the winner. We cannot infer how many bytes a
different author's implementation saved with any particular method.

## Five experiments

1. Search every possible start in obj2 for a variable two-byte key, a stable
   marker, a two-byte counter and a stable suffix. Test widths 7–16 and both
   byte orders. Require six matching seed markers and suffixes, at least 32
   rows and a counter that advances by zero or one. The longest by fixed
   byte count starts at 25,874, has width 8 and contains 450 rows.
2. Try four-byte length prefixes in both orders. Match 16 cumulative offsets
   against three-byte directory keys at strides 8–16. The unique seed starts
   at 256 and points to a directory at 245,639 with stride 12. Following
   the offsets recovers 96 ranks. Exhaustively fit a contiguous split into
   even and odd lanes. Ranks 27 through 66 use this permutation. This
   rediscovers an existing decoder rule and gets no new savings credit.
3. Reuse the prior row for four stable columns or also copy the high counter
   byte. The encoder checks every omitted decision, rejects mismatches, and
   independently decodes the interval stream. The predictor still receives
   the reconstructed bits. Suppressing 14,368 or 17,960 additional decisions
   saves only four or five arithmetic bytes. With the winning picture mode
   both alternatives cost 571,510 bytes, 43 more than the winner.
4. Cross these three main policies with eight picture predictors from
   picture.py. Vary patch distance scaling, log vote shift and gap scaling.
   Recompute picture streams from the original bitmap. Reuse the pinned
   forecast only for unchanged main predictor state transitions.
5. Rebuild the packed reader for every pair. Costs interact. The four-column
   reader and five-column reader tie with picture mode 3 despite different
   arithmetic sizes. Charge one shared reader per executable.

The layouts are discovered inside these chosen families. The search is
Calgary-specific. The file identities, object base within the decoded
output, existing entry predictor, feature families, seed data types and
reader template are supplied. Only the main and picture policies vary.
The side and seismic streams remain fixed. This is an in-sample minimum
over 24 completed builds. It is neither a global x86 minimum nor a
contest submission.

## Verification

Run these from this directory with Lean 4.19.0 and Python 3.11 or newer.

```sh
python3 -B audit.py
python3 -B -m unittest -v test_relational
export LEAN_PATH="$PWD"
lean -j1 -DwarningAsError=true -o Relations.olean Relations.lean
lean -j1 -DwarningAsError=true Ledger.lean
```

Relations.lean proves earlier-row causality, cumulative framed lengths,
conditional omission and reconstruction, separate stream composition,
shared pricing and the inverse directory permutation. Ledger.lean checks
the full Cartesian index set and minimum from recorded component prices.
The audit links the table to the benchmark and per-member replay receipts.
These proofs trust measurement, compilation, the causal agreement checks
and native execution. Only the selected ELF requires a native replay for
the minimum claim. Any unverified losing build is already at least as large.

## Reproduction

Use Linux x86-64 with POPCNT, GCC/G++ 14.2, binutils 2.44 and NumPy.
Start from the completed curvature screen and its external cache as
described in the linked experiment. If the screen removed joint/trace,
run recover.py from that screen's work directory. The input hashes are
checked. Use a clean directory containing exactly the 14 uppercase corpus
files and a lowercase copy for replay. Set X to the absolute path of
research/shortest_x86 and WORK to the curvature screen directory.

```sh
mkdir measured && cd measured
OPENBLAS_NUM_THREADS=1 python3 "$X/relational/bench.py" "$UPPER" "$WORK/joint" "$WORK/joint/trace"
python3 "$X/rate_synthesis/replay.py" b3_0/winner "$LOWER" \
    --manifest "$X/rate_synthesis/calgary.sha256" --out native.json
```

Only run trusted locally built programs. The benchmark needs the external
training checkpoint, while the executable needs no external data. The
repository contains the source and audit receipts. CPU times depend on
machine load. In report.json, time triples are user, system and elapsed
seconds. Per-row times are included in the grid total. Reused main streams
are charged at first use.

## Cost accounting

The measured warm-cache run used 730.680 CPU seconds preparing the picture
streams and validating inputs, then 162.782 CPU seconds for rediscovery,
main interval coding and replay, compilation, packing and selection. Total
893.461 CPU seconds and 471.412 wall seconds with up to three picture
workers. All 24 ELF hashes matched the exploratory grid. The final template
rewrite reproduced the same three sources and ELFs for picture mode 3.
Lean checking of both files used another 28.979 CPU seconds.

Additional recorded development work included 510.500 CPU seconds of
picture subprocesses, 59.361 for the initial six builds' subprocesses,
213.600 for the exploratory grid and 43.258 for the template recheck.
These development totals exclude unmetered parent work in early pilots,
editor and test runs, tool installation, prior checkpoint and trace
generation, the historical archive comparison, transfer and CI. The
warm-cache benchmark includes its Python orchestration and child processes
from input checks through selection. Startup imports and final JSON writing
fall outside that timer.

The selected ELF passed a separate unmodified native replay in an empty
working directory, with closed input and an empty environment. The
replay harness checked all 3,141,622 output bytes and the 14 individual
member hashes. The child used 1,063.248 CPU seconds and 757,688 KiB peak
RSS. Including verification, native.json records 1,063.434 CPU and
1,110.847 wall seconds. The measured search, winning replay and Lean
checks total 1,985.874 CPU seconds. Exploratory work and the separate
571,516-byte pilot replay are outside that figure.
