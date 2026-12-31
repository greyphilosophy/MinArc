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
