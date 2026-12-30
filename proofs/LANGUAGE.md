# MinArc V1 primitive language

[Primitives.lean](Primitives.lean) defines a total decoder and a shortest-program encoder. The theorem compares **every finite byte string** accepted by this decoder for a given output. The cost is the number of program bytes. The decoder and version are fixed and the program boundary is supplied externally. If embedded in an archive, the format tag, length and any integrity fields cost additional bytes.

## Read a program

The current value is a byte vector. There is also a stack of saved vectors. Empty code starts with an empty vector and stack. Read the outer opcode and its immediate operands, execute the remaining code, then apply the outer operation. Opcode 0 instead takes the remaining bytes as data. A successful program must finish with no saved vectors. Arithmetic wraps modulo 256.

For example, `[9,2,4,1]` first makes four ones, then takes prefix sums to yield `[1,2,3,4]`. In `[4,3,0,65,66]`, the literal AB is saved once and concatenated with itself to make ABAB. This second example illustrates sharing even though it only ties the literal cost.

| Opcode | Action on current vector X and saved vectors Y, Z, top first |
|---|---|
| 0 | Take all remaining bytes literally |
| 1 b | Prepend b |
| 2 n b | Prepend n copies of b |
| 3 | Save a copy of X |
| 4 | Pop Y and concatenate X followed by Y |
| 5, 6, 12, 17 | Pop Y and compute X + Y, XOR, product or X − Y elementwise at equal widths |
| 7 | Reverse |
| 8, 9 | First differences or cumulative sums with initial value zero |
| 10 | Rotate left by one byte |
| 11 | Map each byte to its Gray code |
| 13 | Pop Y and Z. Select Y if the first byte of X is nonzero, otherwise Z. Empty X selects Z |
| 14 | Pop Y and gather Y at the zero-based byte indices in X |
| 15 | Cumulative XOR |
| 16 | Swap X and Y |
| 18 | Save X and start an empty vector |
| 19 | Pop a frequency vector Y and decode X as a little-endian binary ANS rank |
| 20–255 | Reserved. Reject |

Missing operands, stack underflow, mismatched pair widths, invalid indices, leftover saved vectors and nonzero residual ANS rank fail. Empty vectors are permitted. The implementation consumes at most one decoding step per program byte. Execution can still require enormous intermediate vectors. Do not use this research interpreter on untrusted input.

## The proved contract

| Lean declaration | Guarantee |
|---|---|
| `stable` | One more execution step cannot affect a result once fuel reaches program length. Lean checks termination of all definitions. |
| `universal`, `deterministic` | Every finite byte vector has a literal description. One program cannot decode successfully to two distinct outputs. |
| `scan_delta`, `delta_scan` | First differences and cumulative sums are mutual inverses for every seed. |
| `simplify_spec` | Dropping one outer reverse/reverse, delta/scan or scan/delta pair preserves execution and never increases length. |
| `replace_inside`, `smaller_inside` | Full-state equivalence and strict savings survive surrounding instruction frames. A frame cannot put the hole inside literal data or immediate operands. |
| `ans_roundtrip` | The constructed ANS program recovers all the input bits for every sequence of byte weights and Boolean symbols. |
| `through_iff`, `pick_spec` | Enumeration covers exactly the byte strings up to the bound. Selection preserves the target and beats or ties every valid candidate and seed. |
| `optimal`, `roundtrip`, `literal_bound` | The reference result decodes correctly, has minimum length and costs at most input length plus one. |
| `run_optimal`, `solve_optimal` | Runs of 2–255 identical bytes have minimum length three. The shortcut and exhaustive fallback together always give a shortest program. |
| `irreducible`, `extension` | No equivalent rewrite shortens an optimum. Extending the decoder while preserving every old successful program cannot worsen minimum length when both minima exist. |

For an input of n bytes, a literal costs n + 1. The exhaustive reference checks lengths zero through n. Longer descriptions can only tie or lose. This is a proof of an attainable minimum in V1, with no user-chosen search cap. The explicit enumeration can require 1 + 256 + … + 256ⁿ entries. Use it only for tiny examples. The run shortcut bypasses that enumeration by proving that every successful program shorter than three bytes produces at most one byte.

These results give finite-data expressiveness and an exact V1 optimum. They leave open the smallest useful instruction basis and asymptotic compression guarantees. V1 is a separate research language. Neither the native codec nor its file format is included in the proof.

## Origins and examples

The operators draw on [HutterHunting’s synthesis families](https://github.com/greyphilosophy/HutterHunting/blob/d5df2082d1ba415a88e718537bcb8fe1e9dfe866/primitives/v1/synthesis.py) and [byte catalog](https://github.com/greyphilosophy/HutterHunting/blob/d5df2082d1ba415a88e718537bcb8fe1e9dfe866/primitives/v1/catalog.py). The Lean file includes fixed test vectors for eleven Python formulas. These examples test agreement on specific inputs. They do not prove equivalence to Python for all inputs. V1 has its own instruction numbering and costs.

| HutterHunting operation | V1 instructions before the input program |
|---|---|
| Curvature | `[8,8]` |
| Triple | `[5,5,3,3]` |
| Quadratic x² + x | `[5,12,3,3]` |
| Prefix sum, prefix XOR | `[9]`, `[15]` |

The entropy primitive adapts Jarek Duda’s [asymmetric numeral systems](https://arxiv.org/abs/1311.2540). A weight w assigns frequencies w + 1 and 256 − w to zero and one, with total 257. V1 uses a single natural-number rank and one output byte per bit. The reference constructor pays for weights and all rank bytes. It demonstrates invertibility and allows generated weights. It makes no compression-ratio claim.

## Determining the minimum length

[Joint cost proofs](KNOWLEDGE.md) connect the V1 minimum to stored knowledge, generator instructions, residual bytes and framing.

[Length.lean](Length.lean) answers two questions without requiring the caller to supply a winning program.

- `fits x k` decides whether any successful V1 program for x costs at most k bytes. The theorem `fits_iff` proves both directions, including negative answers.
- `minLength x` returns the first attainable byte count. Theorems `exact_length` and `unique_length` show that a program reaches this cost, no cheaper one works, and the number is unique. Multiple programs can still tie. Theorem `length_agrees` equates this calculation to the length returned by the original reference solver.

The checker starts with a lower bound derived from the interpreter. Empty output costs zero. A single byte costs two. Two bytes cost three. For longer outputs, a program of at most three bytes can only produce a constant run of at most 255 bytes. The checker tries simple witnesses, then uses a complete depth-first budget search if needed. The literal gives a finite stopping bound. Hard cases remain exponential.

For example, the six-byte literal `[0,1,2,3,4,5]` and the four-byte program `[9,2,5,1]` both produce `[1,2,3,4,5]`. Three bytes cannot suffice because the output is neither short nor constant. Theorem `progression_length` extends this to every sequence of 3–255 successive multiples of any nonzero byte, starting with that byte and wrapping modulo 256. It makes no claim about arbitrary starting offsets.

[LengthTests.lean](LengthTests.lean) checks concrete lengths, budgets, overflow boundaries and the formal interface. It also enumerates all 65,793 programs of zero through two bytes as an independent regression check on the lower bound. The general proof covers all lengths.

## Reproduce

From the repository root with Lean 4.19.0 installed, run

```sh
bash proofs/check-v1.sh
```

The proofs use only Std. The check builds in a temporary directory, prints axiom dependencies and runs the length tests. To try the interpreter, append the following to a local copy.

```lean
open MinArc.V1
#eval encode [42]                  -- [0, 42]
#eval solve (List.replicate 255 42) -- [2, 255, 42]
#eval simplify [7,7,2,255,42]       -- [2, 255, 42]
#eval decode [9,2,4,1]             -- some [1, 2, 3, 4]
```
