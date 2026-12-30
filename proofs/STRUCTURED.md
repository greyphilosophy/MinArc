# Structured self-extractors

Supply a JSON array of 1–256 positive lengths covering the input in
original order, up to 64 MiB. This enables five additional candidates.
The search uses the same lengths for each. A single region is allowed.
The early routes stay eligible with no wrapper or selector fee.
The region file is a builder hint. Every byte needed at runtime travels
inside the selected image.

```sh
bash core/build.sh
python3 minarc.py sfx input.bin restore --regions lengths.json --lean
python3 minarc.py sfx input.bin restore --regions lengths.json --lean --verify
```

To reproduce the full test with the 14 original files in a directory,
use Linux x86-64 with Lean, Python and the project's native build tools.
Use a fresh destination. The command checks the manifest, builds and
executes every route, checks the minimum in Lean and runs the winner
once more from / with an empty environment.

```sh
python3 research/structured_bench.py /path/to/calgary restore-calgary > prices.json
```

## What the five builds test

1. **Shared order** starts from the longest region, favors the same text
   class and greedily follows adjacent-byte histogram cosine similarity.
   A single switching model learns across boundaries. Each output offset
   and length costs four bytes apiece.
2. **Adaptive numbers** fits eight coefficients by recursive least squares
   from previously recovered signed ranks. It transposes byte lanes and
   reverses detected rows in nonnumeric regions. Literal tags and samples
   exchange places. The ambiguous top cell at exponent 63 stays literal.
   GCC disables floating-point contraction on both sides.
3. **Records** separates recurring headers from sample runs before lane
   transposition. A gap of seven or more nonsample words starts a new run.
   Paired lengths tell the reader how to interleave the two streams.
4. **Spatial** selects at most one packed raster using sampled vertical bit
   agreement at candidate strides. It replaces that region's reversed rows
   with a separate arithmetic stream using twelve contexts from preceding
   bits and two preceding scanlines. Calgary selected 216 bytes per row.
5. **Recursive** compresses the spatial build's restoration bytecode using
   up to 32 acyclic byte-pair rules. A fixed native interpreter expands it.
   This tests recursive compression of the data-dependent part of the
   decoder only. Native instructions remain uncompressed.

These are cumulative builds. The second difference includes row reversal.
The search does not exhaust file permutations, predictors or combinations.

## Full Calgary

The [measured table](../evidence/structured-sfx.json) uses GCC 14.2 and
GNU ld 2.44. Input is the 3,141,622-byte concatenation in
[manifest order](../research/calgary.sha256). Calgary informed development.
All figures below are bytes. Reader includes the listed program, ELF headers,
native code, constants and alignment. Payload includes all switching metadata,
termination and any raster stream. No decoder, dictionary or weights are
loaded from outside the image.

| Build | Payload | Reader | Of which program | Entire ELF | Change from preceding |
| --- | ---: | ---: | ---: | ---: | ---: |
| Previous compact switching | 623,068 | 9,268 | 0 | 632,336 | |
| Shared order | 620,315 | 9,620 | 112 | 629,935 | −2,401 |
| Adaptive numbers | 616,843 | 11,028 | 140 | 627,871 | −2,064 |
| Records | 616,519 | 11,220 | 332 | **627,739** | −132 |
| Spatial | 617,771 | 12,420 | 332 | 630,191 | +2,452 |
| Recursive | 617,771 | 12,443 | 163 | 630,214 | +23 |

Records reduced payload by 6,549 bytes and added 1,952 bytes to the
reader relative to compact switching. The spatial stream cost 24,962
bytes while removing 23,710 from switching. Factoring saved 169 bytes
of instructions but added 192 elsewhere in the reader.

The executable prints the original stream to stdout. The measurement
excludes filenames and directory creation. A separate 143-byte MFD1
directory table would bring the winning image plus table to 627,882 bytes.
The JSON report, source and Lean proof are audit materials. Run only trusted
images. The compact reader omits a checksum and assumes intact embedded data.

## Certificate and test boundary

[Structured.lean](Structured.lean) proves recursive expansion for symbol
trees, inversion given a permutation inverse, adaptive tag exchange and
state synchronization, record scattering, causal lags and binary interval
splitting and decision. These are abstract invariants. The byte parser,
floating-point implementation, full arithmetic coder and ELF are tested
by execution. [SFX.lean](SFX.lean) checks the full ordered list and proves
minimality given measured costs and successful recovery. It also proves
that every old route remains a bound. The result is specific to this input,
partition, compiler and finite menu.

## Timing and provenance

The benchmark was staged. A concurrent control rerun stopped during
extraction. We rebuilt all 16 control images using saved outcome packets
and checked every size and SHA-256 against the previously executed v2 run
on the same input. Those rows retain their original timings. The five
new readers each ran with no input files or environment and reproduced
the stream and all 14 slices exactly. A second build using the four saved
fits reproduced all five new images byte for byte.

The component sum was 2,206.71 CPU seconds. It includes the previous
632.13-second control, four additional fits, preprocessing and linking,
five new extractions and the final Lean check. It excludes development,
failed runs, duplicate verification and corpus preparation. This is a sum
of separate measurements under varying contention. The winning reader
used 189.29 CPU seconds and 713,088 KiB peak process RSS in its replay.
