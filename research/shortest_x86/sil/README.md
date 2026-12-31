# Five causal alternatives to followers.large

This opt-in x86-64 search adapts ideas from
[silpack v0.2.0](https://github.com/Eppie/silpack/tree/v0.2.0).
The code is an independent experiment on Calgary. There is no Silesia
comparison or corpus-name routing. General and the incumbent are unchanged.

* **Classes** share a learned bias among words with the same six-bit
  previous-context hash. Each occurrence reassigns the word after scoring.
  This groups probabilities in the 4096-word model without transmitting
  an index permutation or clustering the whole input in advance.
* **Prefix** corrects the final logit at each byte-tree node, splitting
  on the sign of the word expert residual. Only the observed cell learns.
* **Layout** predicts newline at the previous nonempty line width and
  leading spaces up to the last observed indentation. This operates on
  the transformed main stream. It never strips formatting.
* **Review** queues a hidden state and label when the neural head gives
  the observed bit less than 1/8 probability. After the next ordinary
  update at that node, replay once at 1/8 the learning rate.
* **Generator** uses discounted mismatch counts to select the next byte
  from repeat, linear extrapolation mod 256 and period four. Ties retain
  the current best. Both layout and generator bias the neural feature by
  a signed hint only on compatible prefixes. The original binary coder
  transmits the outcomes, including all exceptions.

This is a bounded generator family and a single-example rehearsal buffer.
The settings are fixed experimental choices. The joint plan activates
all five. No dictionaries, parameters, selections or weights travel
outside the executable. Extra working memory includes the class table
(16 KiB), one 32-bit group per vocabulary slot, prefix offsets (2 KiB)
and at most 256 review entries of 136 bytes. Runtime RAM is separate from
encoded bytes.

## Results

The screen used the first 524288 decisions of the pinned teacher.
Positive savings are favorable. No sample result excluded a full build.
All rows price 18022496 decisions including 8064 inferred updates.
The control pair comes from [the earlier full build](../followers/f.json).
The two fresh batches share setup within each batch. CPU seconds per
pair include prediction, recoding, compiling and packing both layouts.

| Plan | Screen bits saved | Main | Packed A | Packed B | Best ELF | Delta | Pair CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|
| large | 0 | 493831 | 14432 | 14447 | 569632 | 0 | 380.949 |
| classes | 8.400 | 493769 | 14504 | 14515 | 569642 | +10 | 555.060 |
| prefix | 6.964 | 493907 | 14478 | 14474 | 569750 | +118 | 518.695 |
| layout | -0.032 | 493831 | 14548 | 14539 | 569739 | +107 | 435.595 |
| review | -0.304 | 493825 | 14567 | 14578 | 569761 | +129 | 554.538 |
| generator | 1.656 | 493830 | 14560 | 14563 | 569759 | +127 | 524.893 |
| joint | 21.892 | 493842 | 14879 | 14881 | 570090 | +458 | 373.943 |

A uses columns, B omits them. Each total adds 61369 fixed bytes to
the main stream and packed portion. These are 42267 GEO less 4800
overlapped bytes, 4573 break bytes, 18253 PIC less four overlap bytes,
and 1080 outer bytes. No executable or corpus data is checked in.
Only classes comes within ten bytes of the incumbent. Its 62-byte
stream gain needs a packed portion of at most 14493 to win outright.
The sample ranking would have selected the most expensive complete ELF.

## Reproduction

Use the [same private inputs and toolchain](../followers/README.md).
Run from the repository root, with new output directories.

```sh
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" sil audit
python3 "$cli" sil bench SEARCH SEED CALGARY SIGNALS
python3 "$cli" sil native REBUILD SEED CALGARY SIGNALS
python3 -m unittest research.shortest_x86.sil.test_sil
cd research/shortest_x86/sil
lean -DwarningAsError=true -o Sil.olean Sil.lean
LEAN_PATH=. lean -DwarningAsError=true Prices.lean
```

The full benchmark rebuilds the control too. To run the original
incremental experiments separately use these commands from the root.

```sh
python3 -m research.shortest_x86.sil SCREEN SIGNALS
python3 -m research.shortest_x86.sil FIRST SIGNALS --build SEED CALGARY --plans classes prefix layout
python3 -m research.shortest_x86.sil SECOND SIGNALS --build SEED CALGARY --plans review generator joint
```

Sil.lean proves bounds, class sharing, prefix separation, layout decisions,
review causality, error stability, generator selection and prefix path
compatibility in abstract models. Prices.lean proves attainment and a
lower bound for the 14 measured pairs. Python checks source digests,
price identities, decision counts, replay receipts and Lean table agreement.
These are in-sample measurements. Neither floating-point implementation
equivalence nor global optimality is proved.

## Verification and CPU accounting

The private ELF matched SHA-256
`c778063fd48e59e57c89a3daf4258e14a263fb001a72838577d2abfe371e12aa`.
Two executions were killed by signal 9 before output. The third
unmodified run had an empty environment, no input and an otherwise
empty working directory. It exited zero with empty stderr. All 3141622
bytes matched the 14 manifest files in order. Output SHA-256 was
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
Peak child RSS for this run was 778140 KiB. Other candidates were
built and checked through the unpacking handoff only.

| Stage | CPU s | Wall s |
|---|---:|---:|
| Screen | 71.569 | 116.773 |
| Classes, prefix and layout with setup | 1521.094 | 2422.060 |
| Review, generator and joint with setup | 1466.887 | 2505.411 |
| Interrupted control 1 | 205.453 | 292.210 |
| Interrupted control 2 | 566.708 | 1028.307 |
| Successful standalone replay | 1402.669 | 1437.308 |

New metered work totals 5234.379 CPU seconds, or 5631.586 including
the earlier 397.207-second control build. Pair costs above are included
in batch totals. Wall intervals overlap. These are incremental search
costs given the pinned seed and cached teacher. Historical input
production, development, unit tests, proof checking and CI are excluded.

The separately merged [vocabulary study](../vocabulary/README.md)
reports a 569579-byte cross4096 executable with native verification.
That model is outside this 14-layout certificate and remains smaller.
