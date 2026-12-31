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
