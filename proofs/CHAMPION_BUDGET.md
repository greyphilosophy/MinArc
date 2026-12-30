# Can V1 express the Calgary decoder in 511,909 bytes?

**Open for unrestricted V1.** We can execute the unsigned comparisons.
A translation keeping the original payload as a literal and allocating
a separate nonempty instruction block per recorded decision cannot fit.
This obstruction already occurs in the first 8,192 normalized bytes of
book1. It applies even with a free installed V1 interpreter.

## What actually ran

The [challenge replay](https://github.com/greyphilosophy/MinArc/actions/runs/52623033930)
compiled the submitted source and verified all 14 files against the
[manifest](../research/calgary.sha256). The archive was extracted again
and all three component digests checked. The [audit](../research/champion_budget.py)
compares the F42 and General package restores by filename and byte,
checks the directory and selected stream, and compares a fresh General
decode with their sorted concatenation. The [receipt](../evidence/champion-budget.json)
records the hashes. These are external measurements. Lean checks the
arithmetic and implications, without certifying the compiler or SHA-256.

| Representation | Charged bytes | Excess over target |
|---|---:|---:|
| Submitted ZPAQ, including reader and script | 511,909 | 0 |
| General F42, complete ZPAQ | 630,769 | 118,860 |
| General N2, installed reader with directory | 618,003 | 106,094 |
| General N2, complete ZPAQ | 647,754 | 135,845 |

The submitted 498,866 data bytes, 42,370 source bytes and 197 script bytes
total 541,433 unpacked. Joint packaging saves 29,524 net. Thus 13,043 is
the difference between package and data lengths. It does not measure a
separately compressed reader. The common shell, compiler, libraries and
ZPAQ tool are installed infrastructure under the [comparison](WITNESS.md).

N2 costs 617,672 for the encoded segment, 100 for the layout, 88 for
stream framing and 143 for names, sizes and directory checksum. The ZPAQ
package adds 29,751 net, including the reader and script. Even the smallest
of the 36 recorded segment sizes across six layouts, three predictors
and two wrapping options exceeds the budget. This finite menu does not
cover all General encoders or V1 programs.

## What the proofs rule out

[ChampionBudget.lean](ChampionBudget.lean) uses the existing V1 semantics.

* The champion starts with a big-endian code word and compares it to
  floor((2^32−1)c/65536). At both extreme words a single V1 ANS pop sees
  residue zero modulo 257. The range comparison distinguishes them for
  every interior split. Even relabeling the binary result fails.
* Under ideal branch frequencies every finite adaptive tree of V1 ANS
  choices has odd denominator. It cannot produce an exact nontrivial
  c/65536 probability. This is a statement about modeled probabilities.
  It does not constrain arbitrary transformations of a particular rank.
* For a literal payload and arbitrary V1 frames, every non-copy instruction
  adds at most 85 live vector bytes per encoded byte, counting the stack.
  A three-byte run can add 255. ANS consumes a frequency vector as long as
  its output. Only duplication can exceed this bound. Including opcode 0
  leaves 13,042 bytes for frames. Hence even the bare concatenation requires
  at least 1,534,186 cumulative duplicated bytes at budget, or a program of
  at least 529,959 bytes without copies. Copy volume counts repeated work,
  not distinct information or peak memory. Copying is cheap in V1.
* [ChampionTrace.lean](ChampionTrace.lean) proves the separate serial bound.
  With 65,440 disjoint nonempty code blocks, even one byte each plus the
  literal costs 564,307. File boundaries, model and packaging only raise
  that floor for this representation. Batched operations, an alternative
  payload or outer compression invalidate the separate-block assumption.

## Constructive test

The initial split uses 43 V1 bytes including the literal opcode, plus
four input bytes. The [tests](ChampionBudgetTests.lean) check all 65,535
splits at the real first word and at both sides of each boundary.
For later comparisons, classify each code byte as less, equal or greater
using short run-built tables. Starting at the least significant byte,
combine the next classification with the lower comparison by adding and
testing against two. Lean proves the digit rule. Execution tests exercise
the serialized code through V1 decode.

The trace harness supplies recorded probabilities, computes interval
endpoints and handles renormalization. Every comparison uses a 97-byte
program including the literal opcode plus four input bytes. The 65,440
individual test calls consume 6,609,440 bytes of test inputs in aggregate.
This is neither an archive nor a storage lower bound. The comparisons
reproduce every recorded decision, settle 2,955 bytes and reach the
[prior replay](SPLICE.md) interval [815800378, 847683408]. They do not
implement the predictor, file transforms or full restoration in V1.

A smaller equivalent output program would settle the size question for
that output. Algorithm equivalence across inputs would still require a
simulation proof. The charged theorem reduces the former to V1 fits with
explicit overhead. No exhaustive evaluation or general lower bound at
this budget is claimed.

## Reproduction

Run from the repository root with the pinned Lean toolchain. Use trusted
challenge inputs for the splice replay, which builds instrumented source.

```sh
bash proofs/check-v1.sh
bash research/replay_splice.sh extracted/c.C extracted/d originals/book1 bits.csv
build=$(mktemp -d)
mkdir "$build/proofs"
export LEAN_PATH="$build"
for unit in Primitives Length ChampionBudget; do
  lean -o "$build/proofs/$unit.olean" "proofs/$unit.lean"
done
lean --run proofs/ChampionBudgetTests.lean
python3 minarc.py decompress expansion/trial restored -j 1
python3 -m research.champion_budget champ.zpaq extracted bits.csv expansion restored five
```

For the last command use the 9,216-byte probe trace from the splice
replay, the original
[expansion](EXPANSION.md) workspace and the F42 package with its check
directory. This audit intentionally pins the original package hashes.
New compiler or archiver outputs may differ.
