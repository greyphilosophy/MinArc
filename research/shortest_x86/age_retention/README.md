# Age-aware retention in the four-rate Calgary reader

The reader compares two residents when a word needs a slot. The signed
policy keeps the higher forecast probability divided by the number of
word-clock ticks since last use. The clock advances before comparison,
so a live age is positive. Both the signed and unsigned implementations
produced identical 72,089,984-byte forecasts and 492,908-byte streams.
They compile differently. No new dictionary, timestamp or probability
table is needed.

## Full Calgary, GCC 14.2 on Linux x86-64

| Best layout per configuration | Stream | Packed reader | Fixed | ELF |
|---|---:|---:|---:|---:|
| Original | 492931 | 14817 | 61369 | 569117 |
| Original with -fno-guess-branch-probability | 492931 | 14784 | 61369 | 569084 |
| Signed age with the same flag | 492908 | 14802 | 61369 | 569079 |

The flag applies to the inner reader only. It saves 33 bytes for the
original policy. Age-aware retention saves another five bytes after
paying 18 more packed bytes. The fixed charge covers 37467 geo bytes,
4573 side bytes, 18249 raster bytes and 1080 framing bytes. The other
4800 geo bytes are inside the packed reader.

The 72 rows cross nine implementations (eight policies), two compiler
settings, two orientations and two packing keys. Rows 36 and 37 (zero
based) tie. The key 0 image in native.json reproduced all 14 manifest
files, 3141622 bytes, in an empty directory with null input and an empty
environment. The successful replay used 3309 seconds wall, 2154 CPU
seconds and 888092 KiB peak RSS. Earlier attempts were killed by signal
9. No speed claim is made. Only the winning receipt is included. Binaries,
signals, seed and corpus stay local.

Retention.lean models ideal comparisons and the bounded integer conversion.
Prices.lean checks the grid, exact byte accounting, both ties, minimum and
matched comparisons. The generator audit checks the table against the JSON
and the receipt against pinned hashes. Costs and replay are empirical inputs.
There is no proof of compiler semantics, arbitrary floating-point ordering,
or optimality beyond this grid.

## Check without the corpus

Run from the repository root with Lean 4.19 and Python 3.12.

```sh
python3 -m research.shortest_x86.age_retention.audit
python3 -m unittest research.shortest_x86.age_retention.test_retention
lean -DwarningAsError=true research/shortest_x86/age_retention/Retention.lean
lean -DwarningAsError=true research/shortest_x86/age_retention/Prices.lean
```

## Rebuild one policy

Use the same pinned seed, Calgary originals and expanded signals as
capacity/ChampionVocabulary.md. Use an absolute fresh output directory.
Run one policy per process. The wrapper scopes the compiler flag to the
reader builder and replays the cheapest layout. The recorded search used
cached packet components and the repository's packing functions. The
original executable matched the earlier control digest. The fresh-seed
wrapper has not been run end to end for this comparison.

```sh
python3 -m research.shortest_x86.age_retention.benchmark "$OUT" "$SEED" "$CAL" "$SIGNALS" signed --compact
```

For the matched controls use base with and without --compact.
