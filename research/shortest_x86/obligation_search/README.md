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

## Stateful profile

    python3 -m optimization.x86 proof-search input.bin new-directory --grammar state
    PROOF_LEAN=lean python3 -m unittest research.shortest_x86.test_proof_search
    python3 -m unittest research.shortest_x86.test_state_emulator

The last command uses optional Unicorn. The grammar is a sibling of the
earlier profiles. It reuses all WideALU AL updates in structured kernels.
It does not inherit a claim about arbitrary raw machine code.

The runner supplies RAX=RDX=0, RCX=target length, DF=0, a disjoint
output at RDI and a literal source at image+3 in RSI. The program may
clobber RBX and EBP. C3 is a success sentinel charged as one step.
A literal is F3 A4 C3 followed by all bytes. A kernel has optional table
address setup, initialization, a repeated body, STOSB, backward LOOP,
C3 and its inline table. Exactly one byte is emitted per outer iteration.
The body is limited to 125 bytes by rel8. The init and loop together
including STOSB, LOOP and C3 are capped at 255 bytes in this profile.

| Capability | Semantics and search |
| --- | --- |
| Persistent registers | AL and DL survive stores. ADD, XOR, XCHG and DL updates support coupled recurrences. Second differences suggest initial DL and its increment. |
| Branches | CMP followed by JE, JNE, JB or JAE can skip a MOV. The model computes ZF and CF for unsigned comparisons and charges the executed path. A reset hypothesis uses the first stride mismatch. |
| Indexed memory | A seven-byte RIP-relative LEA locates the table. MOV AL,[RBX+RDX] indexes up to 256 paid bytes. Period candidates use a DL increment and conditional reset. Out-of-range reads fail. |
| Wider arithmetic | MUL DL, a multiply plus wrapping 16-bit ADD and high-byte extraction, and unsigned AX/DL division. Search intersects feasible bias or dividend intervals. Zero divisors and quotient overflow fail. |
| Nested loops | MOV EBP,imm32, a straight body, DEC EBP and JNZ run 1 through 255 times per outer iteration. The independent RCX counter is untouched. Search tests additive and XOR accumulations. |

The interpreter tracks executed instructions, including taken branches,
counter setup, stores and the exit sentinel. Fuel defaults to max(64,16*n+2).
Every byte of the raw image counts, including immediates, displacements,
address setup and table data. The external runner, ELF overhead and OS
are outside the cost model. Flags, AH and EBP are scratch. Any operation
that consumes one first defines it. The kernel cannot read RCX as data,
the output history, or unrelated memory. These restrictions are essential
to the proof. Adding persistent state requires a new capacity bound.

### Proof discovery and evidence

The old single-AL successor exclusion is deliberately disabled. The
search learns a zero-start relation from AL operations and reuses it
only for kernels shorter than eight bytes after proving a classification
in Lean. It also searches continuation widths 2, 3, 4, 8 and 16 in up
to 65,536 starting positions. After storing a fixed AL there are at most
256 DL values. From each, the same body and immutable table determine
one continuation of each fixed width, irrespective of the outer index.
A 257th distinct continuation therefore excludes every kernel, including
untried ones. Failure to find this evidence leaves the search incomplete.

Python verifies the target digest and observations and records positions.
Lean checks strict ordering and cardinality of the actual continuation
list and proves the bound conditional on those windows occurring.
For synthesized kernels Lean checks encoding and initialization, and
also time and output for up to 64 bytes and 512 steps. Larger upper
bounds rely on interpreter replay. Candidate generation is heuristic.
An open interval is never a certified minimum. Keep all outputs private,
including generated certificates containing target-derived windows.

### Full Calgary run

Concatenate the 14 files in research/calgary.sha256 order after checking
each digest. The 3,141,622-byte input had SHA-256
3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124.
At default fuel the search found 257 two-byte continuations after byte
32 by zero-based offset 6038. The capacity proof excluded kernels before
enumeration. The remaining literal is 3,141,625 bytes and 3,141,624
modeled steps. Unicorn reproduced all target bytes up to the RET sentinel.
This measures the stateful grammar only. It does not benchmark the
standalone neural compressor.

### Semantic family exclusion (wide ALU)

Run from the repository root with Lean on PATH.

```sh
printf '\000\001\002\004\010\020' > /tmp/changes.bin
python3 -m optimization.x86 proof-search /tmp/changes.bin /tmp/cut --grammar alu --fuel 24
```

For a program strictly below literal cost, the output count forces one
store per iteration and none outside the loop, except for a straight
all-zero store block. The stored AL determines its successor. Conflicting
successors therefore exclude every cheaper program, even if the first
two outputs agree. This test runs before building the primitive orbit table.

With at most one AL update per iteration the entire orbit obeys a
single law. Immediate operands disappear from constant modular differences,
period-two recurrences and idempotence. The other five laws describe the
individual shift and rotate operations. A bit mask records the laws
compatible with each observed triple. Dynamic programming finds a smallest
subset whose intersection is empty, keeping the earliest witness for each
mask. Lean checks exclusion from the observed bytes independent of the
Python masks and search order. Minimality of the observation subset is
not a premise of the proof.

In the example, 0,1,2 preserves only constant differences. 1,2,4
preserves only left shift and left rotate. Together they force at least
two updates, a store and a loop instruction per iteration. At 24 steps
the nine-byte literal wins. At 25 steps the proof allows an eight-byte
loop and the optimizer reports an open gap. Budget is a model parameter.
The result does not transfer to a loop with hidden register state,
memory lookup or flag-dependent control flow.

### Stateful family bounds

```sh
python3 -m optimization.x86 proof-search INPUT NEW_DIRECTORY --grammar state
```

The stateful screen works on the target before assembling candidates.
Report field `cuts` contains observations for the three supported templates.
The generated certificate checks each implication relative to the actual
stream. As in the main search, Python binds the observations to the input.
The unrestricted stateful lower bound remains separate from these local
bounds. A surviving family may still fail to produce the requested data.

* **AL and DL.** For ADD AL,DL followed by ADD DL,imm8 the difference
  between consecutive outputs is DL. Its own difference is constant
  modulo 256. Four consecutive observations can rule out every starting
  pair and immediate.
* **Flags.** After ADD AL,imm8, CMP and a conditional skip of MOV AL,v,
  each edge has a fixed increment or a fixed destination. A matching of
  three distinct increments to three distinct destinations excludes all
  initial states, immediates, tests and choices of JE/JNE/JB/JAE. The
  matching is sufficient. Its absence does not establish feasibility.
* **Indexed memory.** A successful load indexed by DL followed by address
  increment and optional conditional reset emits a table member. For D
  distinct target bytes, the charged image needs at least D+17 bytes
  (D data, seven address setup, three load, three increment and four
  output/loop/return). Reset and initialization can only add bytes.
  The proof requires successful execution. Trap completion cannot supply
  a missing table entry. The search skips this template when the bound
  meets or exceeds the incumbent, retaining the incumbent on ties.

The general 256-future check takes priority. It allows any supported
combination of instructions, including nested blocks. Flags are produced
and consumed within the comparison templates. Tables are read-only.
Neither hidden mutable memory nor flags that persist across iterations
are covered by that check.
