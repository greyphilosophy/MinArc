# V1 bounds and exact framed search

Run on Linux x86-64 with GCC, binutils and Python 3.12. Use fresh output
directories. INPUT is a single byte stream, in manifest order for Calgary.

```sh
python3 -m optimization.x86 primitive INPUT OUT
python3 -m optimization.x86 primitive INPUT AUDIT --validate
cmp OUT/primitive.run AUDIT/primitive.run
cmp OUT/winner.run AUDIT/winner.run
python3 -m unittest research.shortest_x86.applicability.test_primitive
bash proofs/check-v1.sh
```

## Which programs can be excluded?

For every successful V1 program of n bytes, the active vector has at most
C(n) bytes and all live vectors together have at most C(n+1) bytes.
Count repeated vectors separately. C(0)=C(1)=0 and
C(n+2)=max(C(n)+C(n+1), 1 if n=0 else 255).

The key fact is that a non-data instruction can produce at most the old
total as its active vector and can increase the total by at most the old
active length. DUP incurs that full increase. CONCAT moves stack data into
the active vector. ANS emits exactly one byte per weight on success.
Literal, byte and run constructors pay for their actual instruction and
operand lengths. See proofs/Capacity.lean for the proof against V1.exec,
the linear evaluator, exclusion theorem and a concrete Calgary-length
corollary. This covers opcodes 0 through 19 including arbitrary compositions.

A 3,141,622-byte output needs at least 24 V1 program bytes. This weak
length-only floor cannot establish Calgary optimality. It does apply to
arbitrary inputs and to the residual budget after paying for a known
length-preserving or doubling wrapper. It does not bound arbitrary ELF code.

## Which minimum is exact?

Hold the linked reader and 4096-byte output boundaries fixed. Each nonempty
block has a two-byte little-endian program length. A program consists of

* zero or more pairs [4,3], each doubling by DUP then CONCAT
* zero or one of reverse, delta, scan, rotate, Gray or XOR scan
* any sequence of byte and run constructors, ending at EOF or with a literal

Every doubling requires equal halves. Peel all possible depths and invert
each bijection. For each seed, try every literal cut. Within a constant
prefix group, each 255 bytes costs three, a remaining singleton costs two
and any larger remainder costs three. This is tight because a run covers
at most 255 bytes and two byte instructions already cost four. No run
crosses a change of value. A zero-length run can always be deleted.

Validation recomputes **all** seed prices independently, even after a
bound exclusion. Starting with d(EOF)=0, take the minimum of the literal
price, two plus the next suffix price and three plus each reachable
same-byte suffix price up to 255 positions away. The Lean auditLower
theorem proves the resulting edge inequalities suffice for a lower bound.
prefixWitness connects paths to actual V1 execution. The Python searches,
wrapper inversion, compiler and native reader remain outside the Lean
proof. Reproduce the computational certificate with --validate. Both
native outputs must match the input exactly with empty environment and
no stdin. Block costs add because the reader shares no predictor or
dictionary across frames. Other grammars, partitions, readers and compiler
builds are outside this minimum.

## Full Calgary

Both builds reproduced all 14 manifest files (3,141,622 bytes). The
validated run in primitive.json examined 6,713 wrapper choices, including
992 excluded in ordinary operation. The primitive executable costs
176 ELF + 719 code + 8 payload length + 1,534 frame lengths + 2,768,265
program bytes = **2,770,702 bytes**. Opcodes, seeds and operands are inside
the programs. No external dictionary or model is required. The same
framing with unrestricted V1 program lengths has a 10,107-byte accounting
floor using this fixed overhead, although the specialized reader only
implements the stated subset.

The selector retained the 1,022,532-byte standalone raw DEFLATE build
(1,020,745 stream + 1,787 overhead). This comparison includes the legacy
literal and periodic offers when applicable. It does not compare every
other MinArc optimizer. No archive default changed.

The audited search, compilation and both replays took 83.241 CPU seconds
and 115.811 seconds elapsed. Peak individual process RSS was 29,448 KiB.
CPU includes child processes. Timings exclude interpreter startup, input
loading, output persistence, separate manifest checks and proof compilation.

The ordinary run in primitive-normal.json took 33.862 CPU seconds and
64.261 seconds elapsed with 30,720 KiB peak process RSS. Both executables
matched their audited counterparts byte for byte. The audit adds a second
algorithm, so the timing difference does not isolate the benefit of pruning.
