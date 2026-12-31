# Reusable computations in MinArc General

MAB1 is an opt-in format for trusted programs. A declaration names a
state transformation. Its arguments are the current byte vector and the
saved stack. Its result becomes the next instruction's input. Each call
sees the current state, including changes made by previous iterations.
V1's dup copies a value. A call reuses the computation on new values.

## Try it

Use the repository's Lean toolchain on PATH. The reader builds the Lean
modules in a temporary directory on every invocation. Compilation can
dominate runtime. No JSON or external model is needed to decode.

```sh
python3 minarc.py abstract examples/progression.json series.mab
python3 minarc.py test series.mab
python3 minarc.py decompress series.mab series.bin
# After the usual General build, compare against normal compression.
python3 minarc.py compress series.bin selected.min --abstract examples/progression.json
```

The [example](../examples/progression.json) starts with one byte of
value 1. The double function duplicates and concatenates the current
vector. Quadruple calls double twice. Six iterations yield 4,096 ones.
A cumulative sum produces 1 through 255 followed by zero, repeated
16 times. We recovered every byte and measured 57 archive bytes
(37 header, 10 declarations, 9 main including length, 1 seed).
The normal candidate in this run was 318 bytes. This example demonstrates
reuse and does not claim a shortest program.

The [Calgary example](../examples/champion_comparison.json) implements
the first 32-bit comparison at 0xdf3f0000 with input 0x69eaa6dd.
It emits the recorded zero byte. The 10-byte combine operation is used
three times. One definition plus repeat costs 18 instead of 30 bytes.
The complete MAB1 example is 127 bytes including the four-byte seed,
compared with 139 for the same instructions in an unshared MAB1 envelope.
This is one comparison. It omits interval updates and predictor training
and provides no new full-corpus bound.

## Write a plan

* Use a JSON object with optional byte array `seed`, optional ordered
  `declare` array of objects with a unique `name` and nonempty `body`,
  and a required `main` instruction array. Bodies run left to right.
* Use `["call","name"]` or `["repeat","name",count]`. Only earlier
  declarations are visible. Recursion and forward references fail.
* Use `["byte",x]` to prepend one byte or `["run",n,x]` to prepend n
  copies. The remaining [V1 operations](LANGUAGE.md) in opcode order
  are dup, concat, add, xor, reverse, delta, scan, rotate, gray, mul,
  select, gather, xorScan, swap, sub, save and unrank. Write each as
  a JSON string. All saved vectors must be consumed by the end of main.
* The assembler looks for adjacent repetitions of up to 16 instructions
  in main. It greedily takes a local saving after paying for any new
  definition and calls. Explicit definitions are retained and charged
  even if unused. It does not infer a program from arbitrary input data.
* The abstract command runs the plan and archives its output description.
  With compress --abstract the decoded bytes must equal the entire
  source. A mismatch fails. Only a strictly smaller archive replaces
  the incumbent. No default compressor settings change.

## Wire and verification

All integers are little endian. MAB1 magic and the 32-byte SHA-256 of
the result precede one byte of declaration count. Each declaration
and then main have a two-byte byte length and code. The remaining bytes
are the seed. Names disappear. Opcodes 1–19 carry V1 immediate operands
in execution order. Opcode 20 takes a zero-based one-byte index. Opcode
21 takes that index and a positive four-byte iteration count.

Each body is limited to 1,024 encoded bytes. Each expanded block and main
are limited to 16,777,216 primitive steps. Main accepts up to 65,536
source instructions before factoring. These limits do not bound vector
memory or CPU per primitive. Duplication and concatenation can generate
enormous outputs. Only run trusted files. Archive totals assume an
installed MinArc and Lean, and exclude that installation.

[Abstraction.lean](Abstraction.lean) implements the actual reader for
the bytes after the outer digest. Each block carries an erased proof of
equivalence to a list of V1 frames on every reachable state. Composition
reverses frame order because V1 uses prefix notation. Induction proves
bounded iteration and counts executed primitives. The unpack_sound theorem
covers every successful body parse and execution. It establishes a V1
program for the same result, with potentially very different size.
The Python assembler and outer checksum are tested separately.

For typed function parameters and automatic phrase discovery, see [MAB1 vocabulary search](VOCABULARY.md).

For automatic composition of history-dependent predictors, see [function discovery](FUNCTIONS.md).
