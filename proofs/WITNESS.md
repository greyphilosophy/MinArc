# Comparing complete descriptions

[Witness.lean](Witness.lean) uses a canonical manifest of filenames and exact bytes as the target. A language assigns decoder semantics and a price to each description. Fix the infrastructure, units and side information before comparing prices.

1. **Counterexample.** A valid cheaper description in the same language refutes optimality. Relative to any attained optimum it certifies at least the observed saving.
2. **Extension.** A cost-preserving or cost-reducing translation retains the old upper bound. New selector bits must be charged when they are required.
3. **Simulation.** An adapter with a uniform cost bound gives a corresponding upper bound on the translated description. A tagged union is an explicit example. No compiler from arbitrary C++ into MinArc primitives is assumed.
4. **Residual.** A reversible second stage saves space exactly when its entire cost beats the original residual. Under a closure hypothesis, an optimum admits no profitable such repackaging.
5. **Certificate.** A valid description meeting a lower bound is optimal and its optimal cost is unique. The description itself may have ties.

The split theorem separates search loss within a language from loss due to a restricted language, given true minima. The ambiguity example shows why a pair of measured prices alone cannot distinguish them. The external Calgary theorem is conditional on an actual replay. Lean checks the deduction, not C++ execution.

## Calgary counterexample

The [Calgary challenge](https://mattmahoney.net/dc/calgary.html) lists Kamila Szewczyk's [511909 archive](https://mattmahoney.net/dc/calgary-511909.zpaq) dated 28 December 2026. The target is the 14-file manifest in [calgary.sha256](../research/calgary.sha256). Its sorted concatenation has 3,141,622 bytes and SHA-256 `3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.

These are single ZPAQ archives. Each contains its own decoder source, compile script and input. The file size already charges all ZPAQ structure, scripts, source, model data, file boundaries, names and checksums. The installed ZPAQ utility, Linux shell, compiler and libraries are common infrastructure. Count no external directory a second time. The decoder source here is specialized to unpack one member of the indicated format. It does not ship the encoder or unused bank executables. Unpacked component sizes need not sum to the compressed total.

| Package | Data file | Source | Script | ZPAQ total | Total less data |
| --- | ---: | ---: | ---: | ---: | ---: |
| MNA5 alphabetical | 623315 | 29070 | 41 | 634064 | 10749 |
| MNA5 reference order | 620375 | 29070 | 41 | 631032 | 10657 |
| General F42 from Five study | 615311 | 48107 | 59 | 630769 | 15458 |
| Challenge 511909 | 498866 | 42370 | 197 | 511909 | 13043 |

The last column includes any change to the data under outer compression. It is not an isolated measurement of code size. ZPAQ 7.15 method 50 with one thread was used for the three research packages. Archive hashes can vary with timestamps and changes in tooling. No hardware eligibility or submission claim is made.

The original gap on this basis is 122155 bytes. Of this, 124449 bytes separate the data files, offset by 2294 bytes of lower net packaging cost for MinArc. Even a zero-cost decoder for the unmodified MNA5 folder would leave 111406 bytes to close. The 511909 package does not contradict the earlier fixed-grid theorem. It uses a different description language.

## What the controls identify

* The same OCSW encoder on the reference file order alone saves 2940 folder bytes and 3032 portable bytes. The directory transmits the permutation through the sequence of records. Fit and guidance are recomputed as usual. This is a measured search opportunity without adding predictors.
* The separate Five research profile combines byte prediction by partial matching, phrases, whole-word successors, reversible line separation and numeric fields. It saves 8004 bytes over the original folder, but just 3295 bytes when each ships its reader. Its advantage over reordering alone falls to 263 portable bytes. The two gains cannot be added.
* In the earlier Order/PPM study with its own 623466-byte control, adding byte PPM alone saved 4694 bytes, ordering saved 2722, and both saved 6668. In the Five study adding fields and line separation to the 616798-byte control saved 1419, with whole words saving another 68. These are previously recorded archive prices on the same files, not new universal-bank ablations.
* On the original arithmetic suffix starting at byte offset 354, zlib, bzip2 and XZ via Python lzma plus one selector byte increased the total by 202, 3260 and 92 bytes. Each inverse restored the exact packet. Even granting preinstalled readers, none is profitable. This does not establish that the stream is incompressible.

Inspection of the extracted champion source identifies a byte context tree, multiple adaptive sequence models, specialized text and object reconstruction, a separate numeric decoder for part of geo, and a reverse 216-byte row traversal with pixel-specific learning for pic. The image path alone uses a 1728-bit row stride. MinArc already has spatial and numeric features. It lacks the corresponding dedicated decoders in the tested OCSW path. The total gap cannot be assigned to any particular model without controlled ablations. A useful next test is a reversible expert selected by measured gain on structured blocks, with a fallback and the extra reader cost charged once.

## Reproduction

Use trusted files and a clean directory. Build the usual native tools. Supply a ZPAQ 7.15 executable, a directory with the 14 lowercase originals, and the 623315-byte Bank.mfd produced by the switching benchmark. For the optional Five comparison supply the unpacked MinArc-General-Calgary-Five-Experts study's Five directory. The script accepts new output directories only. It extracts each portable package, compiles the included reader, and compares every file with the originals. The separate champion command runs the submitted script after verifying the pinned archive hash.

```
bash proofs/check-v1.sh
bash core/build.sh
python3 research/calgary_witness.py baseline originals Bank.mfd /path/to/zpaq base
python3 research/calgary_witness.py order originals Bank.mfd /path/to/zpaq reordered
python3 research/calgary_witness.py five originals Five /path/to/zpaq f42
python3 research/calgary_witness.py champion originals calgary-511909.zpaq /path/to/zpaq replay
python3 research/residual_check.py Bank.mfd
```

Only the portable archive is needed to unpack. Extract it into an empty directory with ZPAQ, then run `bash r` there. The MinArc adapters check directory and decoded content CRCs. The full file comparisons are external tests.

The [pinned replay job](https://github.com/greyphilosophy/MinArc/actions/runs/52623033930) runs the original `r` unmodified on GitHub, then checks all 14 individual SHA-256 values. The workflow is manual for future runs to avoid launching a multi-hour job on ordinary commits.

## Replacing an arithmetic prefix

[Splice.lean](Splice.lean) applies this comparison to the 498,866-byte raw payload.
[The replay and general compressor experiment](SPLICE.md) separate the
six-byte payload result from the 511,909-byte self-contained comparison.

See [the V1 budget audit](CHAMPION_BUDGET.md) for the Calgary translation bounds and comparison replay.
