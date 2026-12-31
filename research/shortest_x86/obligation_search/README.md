# Proof search for a bounded raw x86-64 grammar

From the repository root, with the pinned Lean executable on PATH, run

    python3 -m optimization.x86 proof-search input.bin new-directory --fuel 1000
    lean -DwarningAsError=true new-directory/Certificate.lean
    PROOF_LEAN=lean python3 -m unittest research.shortest_x86.test_proof_search

The output directory must be new. Treat its contents as private. The raw
witness can include the entire input. Never execute it. The CLI uses the
existing Python interpreter in search.py for byte-exact replay and only
writes the report after Lean succeeds. Fuel defaults to max(64,3*n+2)
and must be in [n+2,2^64). One store costs one step, and the literal
copy convention costs n+2 steps. Fuel is a constraint, not a byte charge.

## Scope and evidence

Model.lean proves block composition, the counter exit and output partition,
and the arithmetic-progression invariant after the first iteration.
Machine.lean defines the instruction decoder, raw encodings and successful
structured programs (Produces). Programs are a literal copy with data,
a straight block with RET, or a prefix, a backward LOOP body, a suffix
and RET. Blocks allow STOSB, MOV AL,imm8, INC AL and DEC AL. Entry AL
is zero, RCX is the target length and stores append in order. Every byte
of the raw program counts, including immediate values, displacement,
return and literal payload. The harness supplies length and buffers.

The relaxation to Run permits extra behaviors. Lower bounds survive
this enlargement. Same and suffixDominance require matching output and
exit state with adequate cost and time. Tree.sound requires coverage
at every split. Contract and transfer specify obligations for other machines.
They do not prove refinement for the Python parser, ELF, Linux, unrestricted
x86-64, or the full MinArc compressor. No external decoder charge, ELF
metadata or learned weights are implicit in this grammar.

Rules.lean proves that two distinct consecutive tail values require a
translation, with a minimum cyclic distance. The search recursively
strengthens the store bound with a nonzero byte, then a stride and its
time/displacement constraints, then a counterexample to regularity.
It tries equivalent store phases with the cheapest initialization.
If these leave a movement gap, Reach.lean supplies necessary conditions
on the prologue and body. The search then invokes conjecture.py.

## Learning inequalities

Let j be cyclic distance between outputs 2 and 3 and r the distance
from zero to output 1. The search tries guards comparing 0, j and r
and conclusions of the form a*j + b*r + c ≤ pre + body + 3. It enumerates
a,b from 0 through 3 and c from 0 through 9, keeping only proposals that
improve the outstanding bound without exceeding the replayed witness.
This is a restricted mathematical language, not general lemma invention.

For each conjecture it tries to falsify the claim using j,r from 0 through
8 plus 16, 64, 127 and 128 and the cheapest body for each of two prologue cases. Each counterexample
eliminates all candidates it contradicts. These are points in a relaxation.
They need not correspond to programs. Passing this screen proves nothing.
The surviving guard and coefficients become a universally quantified Lean
theorem over natural numbers. The certificate then applies it to the actual
target observations. A failed Lean run produces no verified report.

For example, input bytes 42 through 73 leave [6,8] before synthesis.
The learned guard j < r and bound 2*j + 6 close that gap.

## Signed distances, nonlinear fuel and recurrences

The optimizer also searches these families when the base movement rule
leaves a gap. All require distinct second and third bytes. A resetting
loop can have an exceptional first byte and a constant tail.

* The signed search tests forms d + c*k for byte displacement d and
  displacement k before the store, requiring tightness at both endpoints.
  Reflecting the prefix gives d - 2*k. Lean proves by induction that its
  magnitude cannot exceed the number of updates, including mixed directions.
  If its residue lies strictly between j and 256-j with no prologue,
  an extra update is necessary. Starting at 255 and moving up by one
  now costs at least eight bytes for a 32-byte run. Moving down costs six.
* The fuel search fits a*n*j + b*n + h to both remaining alternatives,
  a prologue or an extra update each iteration. Lean proves the inferred
  product bound by monotonicity for positive lengths. The ascending
  case above needs 98 steps. At 97 steps the literal wins at 35 bytes.
* Translation samples yield a second-order modular recurrence for a
  single-store loop, y = 2*x - z modulo 256. The generated theorem
  checks it for arbitrary consecutive observations satisfying Phase.
  This can exclude a first triple that the older tail check skipped.

The search spaces are finite. A failure to find a conjecture leaves
the gap open. The product is a fuel constraint and never a byte charge.

The Python discover function returns an unchecked proposal. Only the CLI
checks the generated proof before publishing results. The event log preserves
the starting candidate count and counterexamples. Earlier event values are
diagnostics. Each run learns afresh. The generated theorem can be reused
directly in Lean without the screening examples.

The generated target theorem quantifies over every target of the reported
length satisfying the indexed observations. Python checks the input
facts, digests and replay. Lean checks the generic literal witness or
the concrete nonliteral witness for up to 64 bytes. Larger nonliteral
upper bounds rely on replay alone. An open interval never certifies
minimality. An empty open list in a checked report only applies to Produces.
Other environments still require simulation and accounting proofs.

## Expanded ALU profile

    python3 -m optimization.x86 proof-search input.bin new-directory --grammar alu

The default remains tiny. The opt-in WideALU.Produces semantics keep the
same entry, store, LOOP, literal and RET contract. Blocks can interleave
arbitrary stores with the following two-byte updates to AL.

| Family | Encodings |
| --- | --- |
| MOV, ADD, SUB, XOR, AND, OR immediate | B0, 04, 2C, 34, 24, 0C followed by any byte |
| INC, DEC, NEG, NOT | FE C0, FE C8, F6 D8, F6 D0 |
| SHL, SHR, SAR, ROL, ROR by one | D0 E0, D0 E8, D0 F8, D0 C0, D0 C8 |

This totals 1,545 update encodings. The formal state projects out flags
because no supported operation reads them. Carry-dependent rotates,
prefixes, other registers, general memory and unrestricted control flow
remain outside this profile. The raw interpreter also handles these unary
forms, but this certificate makes no claim about its larger search space.

The optimizer learns the smallest union of functions y = c*x modulo 256
for c in 0 through 4 covering (f(0),f(f(0))) across all update encodings.
Lean checks the generated relation for every immediate and proves the
short-program classification for arbitrary structured blocks. With distinct
first outputs and at least three observations, a loop cheaper than eight
bytes must have one store and one update, in either order. A zero-update
loop cannot change its output. The inferred relation can therefore exclude
all such short loops. A separate fuel bound charges every iteration.
An open result retains the gap. No tiny-profile bound is transferred.

Search tries both store phases, paid initialization and selected two-update
compositions. For example, the 24-byte sequence starting at zero with
x' = ROL8(x,1) XOR 129 has an eight-byte witness AA D0 C0 34 81 E2 F9 C3
at 97 steps. The affine stride-three sequence from 0 through 57 costs
six bytes at 61 steps using ADD AL,3. Older unit-step proofs do not apply.
The same privacy and replay limits described above apply to this profile.

Another automatically selected witness is a repeated output byte with two
different successors. The proof factors an arbitrary one-store body at
STOSB. The suffix and next prefix are functions of the stored AL, including
when arithmetic is non-invertible. Therefore every occurrence with a successor
must have the same successor. If the first two bytes differ, a conflict
closes the entire loop branch, independently of the number of AL updates.
This argument would require new hypotheses if other persistent state could
affect AL. Do not apply it to the general raw interpreter.
