# Weighted arithmetic synthesis for the Calgary mask reader

From research/shortest_x86 with Python 3.11 and Lean 4.19

```sh
python3 -m unittest test_weighted_masks
lean -DwarningAsError=true synth/Weighted.lean
python3 frontier_cli.py weighted-masks /path/to/MinArc-Calgary-571341.run /tmp/unique.run --replay
```

Use the exact context_rank winner. The output must not exist. Replay runs
the digest-pinned new image on Linux x86-64 and checks every member against
round15.json. Omit --replay for search only. This is an incremental
optimization of a supplied executable. No model fitting or corpus encoding
is repeated. The CLI reports process CPU for synthesis and child CPU for
native decoding separately. Proof checking, tests and parent verification
are separate research costs.

## Grammar and certificate

For each of the 76 ordered digits, choose a rank z with x = k*z+r mod 256.
The same map serves all 32 masks. Recursively compose zero to two steps
x -> m*x+d with m in {1,3,5,9} and any byte displacement. This permits
products of powers of 3 and 5 and nested signed residuals. Use one LEA per
step (three or four bytes), preserving carry. Keep the cheapest program
for each coefficient pair. No other registers or tables are required.

The low bit ends a mask. Shift each token right with SAR or SHR. A zero
rank escapes to a raw rank byte using LODSB, which preserves carry. Choose
a direct spelling whenever the sign-extended or unsigned rank fits and is
nonzero. Otherwise pay one extra byte. Extra escapes never help because
the loop has fixed widths and both cursor adjustments must fit signed bytes.
The loop costs 19 bytes before the arithmetic steps. The floor of 571323
includes one token per digit. Defect above that floor is instruction bytes
plus escapes. The budget test alone pruned no maps in this run.

Lean checks the recursive expansion, scale enumeration length, modular
inverses, direct ranks and boundary bits, dominance, budget and a relaxed
minimum over all 9 scales, 256 offsets and both shifts. It charges just
three bytes for every nonidentity map, including those requiring two steps,
and ignores cursor restrictions. The unsigned map z-71 attains the bound.
Python checks the pinned digits against the theorem and emits the image.
The proof trusts the grammar's machine prices and digit extraction. It
does not verify x86 semantics, ELF relocation or global optimality.

## Full image accounting

| Component | Control | Winner |
|---|---:|---:|
| Loader including ELF and constants except loop | 976 | 976 |
| Shared loop | 28 | 22 |
| Digits including nine escapes | 85 | 85 |
| Packed prefix | 13209 | 13209 |
| Main | 496418 | 496418 |
| Seismic | 37781 | 37781 |
| Side | 4573 | 4573 |
| Picture | 18275 | 18275 |
| Implicit zeros | -4 | -4 |
| Total | 571341 | 571335 |

The loop includes its immediate. Relocation is size neutral. No additional
mode, terminator, alignment padding, interpreter or auxiliary file ships.
The payload suffix is byte-identical. See search.json for the measured
search and image hash. The 1,049,601 expressions reduce to 2,304 maps.
Of 4,608 shift/map pairs, 1,409 satisfy both cursor bounds.
