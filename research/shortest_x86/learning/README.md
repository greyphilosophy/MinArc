# Online vocabulary learning in the standalone x86-64 search

The control reuses the exact match found while assigning delimiter mass.
Live spellings are unique because insertion occurs only after a miss.
The lookup takes place at the last byte prediction before the delimiter
is observed. The next letter triggers a fresh scan, including for overlong
words. Recurrent and word residuals are scaled by 0.625 and 0.75.

Each single change starts at that control. Joint enables all eight.
All training uses decoded history. No auxiliary data accompanies the ELF.

| Plan | Mechanism |
|---|---|
| escape | Learn an extra escape intercept for each four-word hit/miss history. |
| ghost | Save a tagged intercept in an 8192-slot direct-mapped eviction table. Restore half on reinsertion. |
| credit | Split the spelling target between the fallback path and an exact match at a delimiter. |
| pool | Share a learned intercept among words with a common final byte. |
| width | Use eight coordinates until the third observation and 32 thereafter. The unknown row always uses 32. |
| regime | Track recent misses and reuse one of four additive context vectors. |
| blend | Interpolate word and PPM bit probabilities with weight one quarter of their absolute difference before the log-odds mixer. |
| share | Replace a separate word class table with sixteen first-byte buckets in an extended age array. |

For credit, let F be the unknown mass after multiplying in the PPM
probabilities of the observed letters, W the exact word mass, D total
PPM delimiter mass and d the actual delimiter probability. Before floors,
the paths contribute Fd and Wd/D. The fallback target is FD/(FD+W).
This is a local training surrogate. The final mixer, floating point
approximations and smoothing can change its value as a predictor.

Ghost tags are rolling hashes. A collision can train an unrelated word
but cannot change the exact match test. The shared buckets assume age
has bit length below 32, satisfied by the full Calgary decision count.
Width saves arithmetic on rare entries and keeps the allocated row size.
Regime switches a small learned component rather than whole model copies.
Share tests one hand-derived approximation of the class idea in PR 148.
It does not synthesize arbitrary replacements or preserve that predictor.

Use the seed, verified corpus and signals described in ../suffix/README.md.
Run from the repository root with fresh private output directories.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" learning screen SCREEN SIGNALS
python3 "$cli" learning native BUILD SEED CALGARY SIGNALS
python3 -m unittest research.shortest_x86.learning.test_learning
lean -DwarningAsError=true research/shortest_x86/learning/Learning.lean
```

The screen covers 524288 decisions. No candidate is removed on prefix loss.
The benchmark tests two layouts for each of ten models. All builds charge
the packed reader, arithmetic payload, seismic data, breaks, picture and
loader. Native mode replays the cheapest complete image against the manifest
in a fresh directory with no stdin, environment, trace or external model.
Lean models exact arithmetic properties. Compiler behavior, measurements,
state synchronization in generated C++ and native execution are empirical.

## Measured Calgary results

Full corpus, GCC 14.2, x86-64 Linux. Both layouts are in results.json.
The table uses the cheaper layout and adds 61,369 fixed bytes to the
main and packed sizes. These cover 37,467 seismic sample bytes, 4,573
breaks, 18,249 picture bytes and 1,080 loader and framing bytes.
The packed cost includes the 4,800-byte uncompressed seismic header's
compressed contribution and reader code. Training tables use runtime RAM.

| Model | Main | Packed | ELF | Delta |
|---|---:|---:|---:|---:|
| shared | 493731 | 14399 | 569499 | 0 |
| escape | 493736 | 14466 | 569571 | +72 |
| ghost | 493758 | 14438 | 569565 | +66 |
| credit | 494272 | 14450 | 570091 | +592 |
| pool | 493708 | 14473 | 569550 | +51 |
| width | 493780 | 14469 | 569618 | +119 |
| regime | 493783 | 14475 | 569627 | +128 |
| blend | 493776 | 14445 | 569590 | +91 |
| share | 493722 | 14454 | 569545 | +46 |
| joint | 494158 | 14722 | 570249 | +750 |

The shared control is a reproduction of an existing private build.
It saves 80 bytes relative to the PR 149 cross4096 result. The screen
ranked regime first by 0.242 bits. Neither that gain nor the two full
payload reductions survived complete executable pricing.

The winning SHA-256 d8e513e0b3317d302e6dd2d2b5e260af733d368e2bac1629ab6ca3d86340c06b
reproduced all 3,141,622 bytes standalone on attempt four. Three runs
ended with signal 9 before output. Cause undetermined. The first used the
identical saved executable, subsequent runs the fresh build. Peak child
RSS on success was 777,884 KiB. Other images passed inner handoff checks.

Screen CPU was 99.157 s. Full builds took 5,095.595 s including four
setups, ten forecasts of 18,022,496 decisions, arithmetic recoding,
both links and handoff checks. Failed attempts used 1,627.952 s combined.
Successful verification used 1,334.694 s (1,363.932 s wall). Total
8,157.397 CPU s before rounding. Four independent batches overlapped.
Excludes inherited seed and teacher generation, prior tuning, development,
tests, Lean and CI. Measurements are in-sample. Only the 20 listed prices
are certified. The standalone result is externally measured.

Run the learning audit, check Prices.lean and run the regression suite
to verify receipt consistency. Each layout pair has one pair_cost in
the second row. Setups and pair costs are included in batch totals.
