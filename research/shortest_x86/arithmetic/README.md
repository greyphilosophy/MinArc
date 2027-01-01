# Lean replay of the x86-64 arithmetic coder

The proof and checker use Lean 4.19 with its standard library. They do not
invoke a disassembler, solver, Python, compiler or remote service. A C++
compiler is needed only to reproduce the particular executable.

## Claim

The theorem `MinArc.ArithmeticCoder.X86.Linked.file_certificate` in
`proofs/ArithmeticReplay.lean` quantifies over the ELF byte array.
Given successful layout and instruction checks, valid probability/bit
pairs and `32 * symbol_count + 41 < 2^64`, the projected execution
produces the same packed bytes as the reference wire, decodes the
original bits and passes the final padding check. A decoder receives
the same sequence of probabilities as the encoder. The size condition
is a sufficient bound on counters and bit positions.

The theorem uses a restricted, exact-encoding instruction semantics.
Review the opcode table and the call contracts as part of the specification.
A block is a decoding witness. Each opcode specifies its bytes and effect.
The validator checks every byte of each witness at its linked address.
The placement theorem checks relative branch and call sites. Every relative
instruction carries a kernel proof of its target computed from the signed
little-endian displacement. There are 58 blocks and 951 checked bytes.
A changed byte in a checked block invalidates the certificate, including
changes that might preserve behavior. No executable is checked into Git.

## Check the proofs

Run from the repository root. The repository-wide axiom audit also covers
these modules. The following local commands only need Lean and a shell.

```sh
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export LEAN_PATH="$work"
mkdir "$work/proofs"
for module in Coder Machine Bits Refinement Safety X86 X86Flow ISA Image IO Lanes Helpers End Paths Run Certificate Replay
do
  lean --root=. -DwarningAsError=true -o "$work/proofs/Arithmetic$module.olean" "proofs/Arithmetic$module.lean"
done
```

With those compiled modules available, supply an existing binary to
`lean --run proofs/ArithmeticReplay.lean /path/to/coder`. The checker
reads the file as data. It never executes the supplied binary. It runs
three negative controls that change a shift, XOR and byte mask in the
virtual image. The universal theorem `changed_byte` covers every
checked instruction byte.

To reproduce the test build in the same shell, use Debian x86-64 g++
14.2.0-19, binutils 2.44 and the corresponding standard, OpenMP and zlib
headers. This driver instantiates both production templates from
`core/codec.h` and provides a standalone round-trip harness.

```sh
g++ -std=c++17 -O2 -fno-inline -I. -c research/shortest_x86/arithmetic/coder.cpp -o "$work/coder.o"
g++ -no-pie "$work/coder.o" -o "$work/coder"
lean -DwarningAsError=true --run proofs/ArithmeticReplay.lean "$work/coder"
```

## Proof structure

| Modules under proofs/Arithmetic | Responsibility |
| --- | --- |
| X86, X86Flow | Midpoint, flag and mask identities, 32-step exit bound, reference trace refinement |
| ISA, Image | Linked instruction table, register and memory projection, placement and byte validation |
| Paths, Run | Symbol entry, splits, bypasses, live loop state, return values and both back edges |
| IO, Lanes, Helpers | Getter, writer, byte order, unused bits, pending emission and counter bounds |
| End, Certificate | Byte fetch, finish, terminal checks, sequence induction and exact recovery |
| Replay | ELF64 mapping checks, file theorem and optional command line checker |

## Scope and assumptions

The interpreter retains the live data and flags at the specified cut points.
It discards stack bookkeeping, scratch registers and unused flags. It assumes
the System V calling convention, disjoint valid objects, no asynchronous
mutation, and successful allocation. Memory is projected onto AC fields,
a byte buffer, and the input and output traces. The encoder's unused x
field is dead at loop heads. Calls use summaries, with separate Lean
lemmas for the arithmetic and bit helper paths. The vector back and
push_back primitives have their usual library contracts. Stack, allocator,
exception unwinding, the driver, prediction generation and the platform
loader are outside the claim. The checker inspects the file-backed code
segment of a fixed little-endian ET_EXEC layout. It does not authenticate
the whole file or establish safety for arbitrary binaries.

Other compiler versions, link layouts, optimization choices and inlined
contest builds require new witnesses. Do not relax the validator to
accommodate a changed image. Review changed instructions and reprove the
corresponding paths.
