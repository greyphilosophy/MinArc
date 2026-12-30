# Unified x86 search, round 17

The Linux x86-64 Calgary witness is **572,982 bytes**. Register selection
saved four bytes, a computed pointer saved two, reusing the output address
saved nine, and a zero already produced on the write loop's exit saved one.
The reference is the 572,998-byte synthesis reader. The compressed data did
not change. This is an opt-in research command, separate from General's
archive format and normal encoding path.

## Run from the repository root

Use Python 3.10+, GNU binutils, GCC/G++, Linux procfs and the repository
Lean toolchain. The check and tiny commands need no corpus or local cache.

```sh
python -m pip install -r research/shortest_x86/requirements-x86.txt
python -m optimization.x86 tiny 010102
python -m optimization.x86 check
python -m optimization.x86 inspect MinArc-Calgary-572998.run 232 955
python -m optimization.x86 calgary MinArc-Calgary-572998.run calgary trace.bin OUT
python -m optimization.x86 replay OUT/winner.run calgary
```

Use a private working directory. The input reference is pinned to SHA-256
`0e5b05128ed0649d27c4ad12cda7f7fc043451cc37a58b1022291899e3d932d7`.
The little-endian 16-bit records of the round 12 trace are 2p+y. Recover
the 36,044,992-byte cache with the command in [round 14](APPROXIMATE.md).
The search checks all hashes and reproduces the starting ELF from
[unified.S](unified.S) before applying rewrites. It writes winner.S,
winner.run, frontier.json and round17.json. Reuse OUT to resume intact
price regions. The full native replay command is separate and accepts
only the committed winner. The input to inspect is never executed.

## Proof boundaries

* [semantic_lift.py](semantic_lift.py) retains every instruction byte,
  records dependencies, treats calls, returns and syscalls as barriers,
  and computes conservative flag liveness. The reference had 214 instructions
  across 83 forms and zero unknowns. The winner had 217 instructions across
  83 forms. To require Rattle's strict dispatch audit, pass its built library
  via --rattle and configure RATTLE_LEAN as in the parent README. The optional
  model was unavailable for this run. Dispatch alone would not prove the
  complete program equivalent. The record marks unproved instructions.
* [equivalence.py](equivalence.py) discovers repeated pointers, affine
  offsets and equal zeros under the pinned loop and call contracts. One
  restored pointer may feed the next saved expression. Three stack
  substitutions, one affine substitution and one zero substitution give
  32 regions. They are combined with 90 ordered assignments to the two
  legacy registers from ten virtual registers. Other physical assignments
  follow a deterministic completion. Stack slots must be private, mapped
  and preserved. R11 is clobbered by the syscall. Unmodeled effects and
  other assignments stay outside this certificate.
* [The reusable frontier](../../optimization/semantic.py) groups equivalent
  continuations and compares stored bytes, instruction count, extra stack
  depth and memory operations. The GNU assembler measured all 2,880 code
  prices with local branches relaxed. The rest of the linked file is fixed.
  Actual links and inner images were checked for all four representatives.
  [SemanticSearch.lean](SemanticSearch.lean) proves abstract address, stack,
  zero, register and bound rules. Generated Lean terms check the minimum
  of the measured rows. The compiler, register mapping of particular machine
  operations and correspondence with native bytes are empirical inputs.
* [Bidirectional search](inverse_search.py) joins states by emitted length
  and AL, using separate byte and step bounds. Lean proves both minima for
  the straight-line MOV AL, INC/DEC AL, STOSB and RET grammar. A 32-byte
  Calgary prefix took 97 bytes. The full target needs 8,328,781 bytes in
  this sublanguage, closing that region without enumerating its programs.
  This cost omits the shared tiny64 runner. A runner can only add bytes.
* [Arithmetic reachability](unified_payload.py) looks backward from the
  terminal interval. It re-encodes the pinned forecasts and independently
  decodes all 18,022,496 decisions with both 200 and 197 as the final
  arithmetic byte. Values 197 through 209 are feasible. The 3,977,515
  forced bits exclude 497,186 earlier boundaries by four-byte mismatch
  and four more by partial-prefix mismatch. The 497,190-byte minimum
  depends on the fixed forecasts, coding convention and following stream.
  Lean checks interval and boundary lemmas. Trace fidelity and the long
  prefix scan are computational inputs. New predictive models remain open.

## Full costs and reconstruction

| File component | Bytes |
|---|---:|
| ELF and program headers | 232 |
| Outer instructions | 707 |
| Constant bank and name | 50 |
| Mask digits | 105 |
| Packed inner reader and seismic headers | 12,940 |
| Seismic data | 37,781 |
| Main arithmetic stream | 497,190 |
| Side information | 5,702 |
| Picture stream | 18,275 |
| **Total** | **572,982** |

| Total bytes | Static outer instructions | Additional stack bytes | Additional stack accesses |
|---:|---:|---:|---:|
| 572,982 | 217 | 8 | 6 |
| 572,985 | 216 | 8 | 4 |
| 572,988 | 215 | 8 | 2 |
| 572,991 | 214 | 0 | 0 |

The [receipt](round17.json) records **57.829 CPU seconds** and 56.800
wall seconds, including setup 1.432, reverse search 3.141, arithmetic
10.821, pricing 7.568, four linked finalists 3.693, proof 31.146 and
remaining audit work. Peak process RSS was 571,684 KiB. Static instruction
counts are not execution times. The extra stack operations occur once
per program. No runtime speedup is claimed.

Verification is compositional. We checked all 14 originals and the
3,141,622-byte combined target. The actual launched inner executable for
each finalist was compared byte for byte with the reference. It also
matched the previously replayed 588,492-byte delta8_6 inner executable
(SHA-256 694dacf95043a26ab4634baf91342e31cbeab450f12def9e311b972ce2880a2a).
The process was stopped after this handoff. We rely on the earlier native
Calgary replay for the second stage. No fresh full runtime was measured.
The output SHA-256 is 3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124.

Charging the historical teacher build and capture (10.287 + 1,721.868),
forecast generation and validation (151.484), regional build (9.739)
and prior full verification (1,103.652) once gives about 3,054.86 CPU
seconds including this search. The prior pilot search without zero
sharing used 36.978 CPU seconds. Development, tests, other historical
searches and pilot runs are excluded from the benchmark total.
