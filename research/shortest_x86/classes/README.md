# Exact transform classes on Calgary

This optional x86-64 optimizer reuses the shared semantic frontier. For each input it groups the exact bytes of the seismic, main, line-break and picture streams, with their boundaries. It compares complete file lengths within each group. Equal lengths keep the earliest representative. Input hashes pin the experimental checkpoints. A hash alone never decides stream equality.

Every loader variant must restore its own original inner ELF byte for byte and preserve the argument vector. Different inner readers can belong to one stream class. Corpus reconstruction is a separate check. The equivalence relation concerns these framed observations on this corpus, without a claim about unseen inputs.

## Finite family

Inputs 0–14 are the Calgary width control and 14 sorting builds. Input 15 is the 571,537-byte compact predictor build. For each, independently narrow three unsigned comparisons from 32 to 16 bits. All compared addresses, including a filter step of up to five bytes, stay within one 64 KiB region. Only the unsigned below flag matters. Repair the relative branches, embedded pointers and ELF lengths after each rewrite. For inputs 0–14 also consider representing the four trailing zeros with the zero-filled part of the load segment. Input 15 already does this. The identity is included for every input.

The optimizer compares 248 complete images. No external selector, model, dictionary, proof or index is required at runtime. The Lean file proves the observation equivalence, minimum selection for every nonempty class, preservation of the guarded comparisons and the finite minimum for the supplied costs. The emitted bytes, observations, loader execution and corpus checks are empirical inputs to the proof.

## Reproduction

Run from this directory on Linux x86-64 with Python 3.11+ and Lean 4.19.0. The input files are experimental artifacts containing compressed corpus material. They are intentionally outside git. Place the exact files in INPUT as 0.run through 15.run, with optional matching 0.inner through 15.inner. The hashes are in inputs.json. Trailing indices select a subset. For example, just 15.run suffices for the final eight alternatives. Use fresh output paths.

```sh
python3 -m unittest test_classes
lean -DwarningAsError=true TransformClasses.lean
python3 transform_classes.py INPUT winner.run local.json
chmod +x winner.run
python3 verify_native.py winner.run CALGARY native.json
```

The native verifier accepts only the pinned winning ELF and checks all 14 input file hashes before execution. Cached replay uses the known predictor forecasts and checks full output. It does not measure standalone predictor runtime.

## Measured minima

The winning 571,534 bytes comprise a 1,095-byte loader including its ELF metadata and mask digits, a 13,154-byte packed reader, 37,781 seismic bytes, 496,660 main and object bytes, 4,573 side bytes and 18,271 stored picture bytes. Four final zero bytes are implicit in the load segment. The original compact input already used that convention. The incremental three-byte improvement comes entirely from narrowing the three comparisons. No extra stream or selector ships.

| First input in class | Cheapest input | Before loader search | After |
|---:|---:|---:|---:|
| 0 | 0 | 571740 | 571733 |
| 1 | 1 | 571752 | 571745 |
| 2 | 2 | 571751 | 571744 |
| 3 | 3 | 571801 | 571794 |
| 4 | 4 | 571796 | 571789 |
| 5 | 5 | 571777 | 571770 |
| 7 | 7 | 571774 | 571767 |
| 8 | 13 | 571707 | 571700 |
| 9 | 9 | 571719 | 571712 |
| 10 | 10 | 571741 | 571734 |
| 11 | 11 | 571742 | 571735 |
| 12 | 12 | 571734 | 571727 |
| 14 | 14 | 571735 | 571728 |
| 15 | 15 | 571537 | **571534** |

Inputs 1 and 6 share one framed payload. Inputs 8 and 13 share another. Keeping the first reader for the latter would waste nine bytes. Every input retains its identity option. This finite family does not combine sorting and predictor switching. Input 15 corresponds to research/regime/switching/run3/compact.json from PR #72.

Each results.json row contains input ID, first input in its class, comparison mask, trailing zeros removed, complete byte count and SHA-256. The ledger includes 248 successful loader handoffs. The selection was independently recomputed using the shared semantic frontier, matching every minimum from the original single-pass byte comparison. The audit checks prices, enumeration, identity hashes and representatives. Rechecking all emitted hashes and class identities requires the pinned inputs. No assertion of global optimality follows.

Search and loader checks cost 320.580 CPU seconds (28.378 parent, 239.881 child user, 52.321 child system), 402.953 seconds elapsed. Peak parent and largest child were 23,356 and 34,048 KiB. Fresh full cached replay of input 15 cost 52.175 CPU seconds, with 143,524 KiB peak child. A second in-memory regeneration of prices and hashes used 1.108 CPU seconds. The search starts from already built inputs. Earlier build and cached replay stages recorded in inputs.json sum to 2,126.239 CPU seconds. They are separate, partial historical costs and exclude original forecast creation, earlier searches and interventions. Tests and development are outside benchmark timing.

## Decoded intermediate equivalence

[Intermediate search and full byte ledger](INTERMEDIATE.md) extends exact framed grouping to different compressed streams that decode to the same file-tagged events. The earlier 248-image measurement remains reproducible with the original commands. The native verifier now accepts the pinned champions and the intermediate 571,347-byte teacher build.

See [early branch pruning](PRUNING.md) for the 80-image comparison and reproduction commands.

[Predictor and transform pruning](BRANCHES.md) extends the bounded search to 21 predictor plans and two picture transforms.
