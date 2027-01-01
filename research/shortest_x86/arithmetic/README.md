# Translation validation for MinArc arithmetic coding

This experiment covers one reproducible SysV x86-64 build of the production
header at merge 85cc01e. The driver uses AC directly. It emits the encoded
bytes only after successfully decoding and checking the end of the stream.
No binary is stored in Git.

## Reproduce from repository root

Use Lean 4.19.0, Debian g++ 14.2.0-19 (including OpenMP and zlib headers),
GNU binutils 2.44, Python 3 and libz3.so.4 on Linux x86-64.

```sh
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/proofs"
export LEAN_PATH="$work"
for n in Coder Machine Bits Refinement Safety X86 X86Flow
do
  lean -DwarningAsError=true --root=. -o "$work/proofs/Arithmetic$n.olean" "proofs/Arithmetic$n.lean"
done
python3 research/shortest_x86/arithmetic/verify.py --mutations
```

The validator builds with -std=c++17 -O2 -fno-inline and links with
-no-pie. Other flags, compilers or header changes can produce different
instructions. An object mismatch requires a fresh review of the disassembly,
relocations, cut points and contracts. Never refresh the manifest solely to
make a mismatch disappear.

## What the proof establishes

For valid sequences of (probability, bit) pairs, start with a fresh encoder
and decoder, the same probabilities on both sides, successful vector
operations, and 32 * symbol_count + 41 < 2^64. The observations are the
packed output, decoded symbols, intervals and normal termination with valid
padding. The encoder's unused x field is deliberately outside the projection.
The decoder's initial x is the first 32 bits. The result is conditional on
the instruction lifting and memory contracts below.

* The theorem execute_mid (namespace MinArc.ArithmeticCoder.X86, defined
  in proofs/ArithmeticX86.lean) decodes the literal 30-byte
  shared instruction sequence. The object check matches it at encoder
  offset 0x1c and decoder offset 0x21. The theorem covers arbitrary incoming
  RAX/RDX with zero-extended lo, hi and p already loaded. Unobserved flags
  are overwritten before use. rcx_ok handles the compiler's reordering of
  the 64-bit span calculation.
* bypass, mask_ok, js_ok, store_ok and padding_cmp establish the arithmetic
  interpretation of TEST, XOR/JS, the combined little-endian load and mask,
  the 32-bit predecessor and the unsigned padding comparison.
* In ArithmeticX86Flow.lean, traceEnc_eq and traceDec_eq cover every loop
  iteration. exit_at_bound proves the return guard is active by 32 back
  edges. enc_eq and dec_eq refine one symbol. projected_roundtrip lifts
  that result to arbitrary valid sequences, including exact wire equality.
  The earlier fits, capacity and safe_input results supply the stream bounds.
* verify.py checks the correspondence between the disassembly and these
  projected transitions with separate SMT bit-vector queries. For each
  branch it walks both successors to the next cut point. The midpoint
  postcondition is established before replacing ECX with an arbitrary
  interior midpoint. The encoder and decoder loop heads are 0xb9 and 0xaa.
  Each path must either stop or restore the live registers and memory for
  the next iteration. E3 toggles the appropriate bits and increments the
  encoder pending count. The other paths emit the leading bit or read one
  bit. The encoder mismatch path ends at the abort call.
* Helper cut points are emit+0x30, get+0x40 and put+0x62. The emit loop
  counts down and writes the complement. Reads and writes advance the
  cursor, with read widths 1 through 32. Writes use a zero-initialized
  byte at alignment. The partial-byte check proves the selected bit is
  readable, the existing prefix survives, and unused bits stay zero.
  The finalizer emits with one extra pending bit and writes 32 zeros.
  Validation stops at the error block for malformed padding or short input.
* object.txt pins each disassembled body and relocation target. The linked
  driver is checked instruction by instruction along normal paths, including
  direct call destinations. The size and indexing helpers have separate
  byte checks. The driver actually calls both instantiations, finish and
  check_end. Twelve independent differential runs use the Python reference
  from test_arithmetic_coder.py. These tests supplement the symbolic checks.

## Trust boundary and results

The two Lean modules pass the repository axiom guard. The object validator
is a separate trusted component. It uses GNU objdump, a restricted Python
symbolic interpreter and Z3, with a manually specified correspondence between
SMT expressions and Lean definitions. Only the common midpoint block has
a byte interpreter in Lean. There is no Lean proof of the entire ELF loader,
instruction decoder or SMT translation. The model assumes ordinary sequential
execution, valid disjoint objects and stack, correct ABI and library behavior,
successful allocation and no asynchronous mutation. It abstracts vector
back/push_back, stack bookkeeping, exception construction and unwinding.
The model treats the input as a mathematical list of valid symbols and
does not validate probability generation or the driver's parsing. This
result cannot be transferred to an inlined release or contest executable
without validating its own code.

Baseline run produced 38 unsatisfiable counterexample queries. Three patched
object copies bypass the digest gate on purpose. The solver found a
counterexample for each change, at encoder +0x34 (SHR), decoder +0x72
(XOR), and get +0x5d (AND). Unknown solver results fail validation.
