# Shtuka state search on full Calgary

The finite linked minimum is **571,258 bytes**, one byte below the
571,259-byte positional reader. Predictor 10 and picture 2 are unchanged.
The positional reader uses CLD and reads and writes a full mask word at
the current destination. SCASQ rereads that valid word and increments RDI
by eight in two bytes. Its flags are dead. LOOP ignores flags and the
next SHL or SUB overwrites them. We shorten the backward displacement
and relocate the five affected loader fields. The independent handoff
check compares the SHA-256 of each recovered inner ELF to the branch
manifest before scoring it.

| Stored component | Bytes |
|---|---:|
| Loader including headers and 85 mask digits | 1,079 |
| Packed reader and seismic prefix | 13,241 |
| Main arithmetic stream | 496,335 |
| Seismic | 37,781 |
| Side | 4,573 |
| Picture | 18,253 |
| Implicit zeros | −4 |
| Complete ELF | 571,258 |

## Scope of the state experiment

The six generated forms use the pinned plan 10 source with the same
floating-point operation order. Each replays all 18,022,496 cached
decisions. The emitter removes the label before forecasting. Each complete
trace matches the original digest. The common replay reproduces the main
stream byte for byte, including 8,064 inferred decisions. No diagnostic,
teacher cache, proof, or input archive is shipped.

* Conjugate reads and updates by permuting rows inside aligned groups
  of eight. Zero initialization is invariant and the update uses the
  pointer selected by the forecast.
* Quotient the two history registers by retaining 16 and 10 low bits.
  These cover all reads by this model. The quotient discards information
  and is justified separately from invertible changes.
* Double the suffix values and unscale before use. The largest shifted
  value fits in 17 bits.
* Generate rotations by powers of the same one-step permutation. The
  closed form adds the exponent modulo eight. Eight steps check a cycle.
* Compare canonical observations of the bit basis and row residues,
  then require the full forecast digest before sharing arithmetic work.
  The signature alone is insufficient for arbitrary programs.

| Form | CPU seconds including compilation |
|---|---:|
| Identity | 22.270 |
| Rotate once | 20.619 |
| Suffix | 18.526 |
| Scaled suffix | 18.548 |
| Scaled suffix, three turns | 47.558 |
| Scaled suffix, eight turns | 23.324 |

Each diagnostic was 21,408 bytes. These are cached encoder builds.
The search reuses the canonical linked predictor for this equivalence
class. It does not compare packed prices of six newly compiled inner
decoders. No byte saving is attributed to these state representations.

Setup took 10.157 CPU seconds, the shared arithmetic replay 1.545 and
the exhaustive loader search 98.231. Together with the screens this
is 260.776 CPU seconds (212.276 user and 48.500 system).
The sum of stage wall times is 263.713 seconds. Some stages ran
concurrently. This is a warm search, excluding historical generation of
the checkpoints and traces, extraction, CI and development probes. Two
early standalone attempts (control and new image) received SIGKILL
before timing was saved. Their CPU is unknown and excluded.

## Certificate and reproduction

State.lean imports the recursive engine and checks abstract relabeling,
trace simulation, suffix arithmetic, scaling, rotation reversibility,
canonical reuse and a minimum over the 42 recorded base prices crossed
with three loader savings. The Python audit ties those prices to the
manifest, checks all 126 entries and verifies the winner receipt. Lean
trusts the measured inputs and does not model the compiler, ELF execution
or SHA-256. The minimum applies only to these linked images. Only the
winner needs a full native replay. The other handoffs check compatibility
with the pinned inner images.

From research/shortest_x86, using trusted inputs as in BRANCHES.md:

    python3 frontier_cli.py shtuka --audit
    python3 frontier_cli.py shtuka INPUTS NEW_DIRECTORY
    python3 classes/verify_native.py NEW_DIRECTORY/winner.run CALGARY native.json

The live command executes checkpoint code and runs the standalone
winner without stdin or environment variables. Verification requires
the whole corpus digest and each individual file digest in manifest
order. The last command optionally compares raw original bytes.
Run bash proofs/check-v1.sh from the repository root for Lean and tests.

## Verification of this run

The published result uses composition. The two loaders handed off
byte-identical 587,126-byte inner files with the same argv, empty environment
and closed input. The control's successful native receipt in branch_results.json
records 1,672.123 CPU seconds and the full Calgary output digest. We separately
checked the reference bytes against all 14 manifest entries and that digest.
This depends on deterministic execution of the inner file. No fresh standalone
output was obtained for the new loader. The live command requires a successful
standalone run to write a new receipt.

The extra direct handoff comparison and reference checks cost 6.707 CPU
seconds. Two further new-image native runs were killed after 328.125 and
1,104.657 CPU seconds (436.035 and 1,219.639 wall seconds, 603,928 and
647,576 KiB peak RSS). Measured CPU including those interruptions totals
1,700.265 seconds, a lower bound given the two unmetered attempts above.
No new successful standalone decode timing is claimed.
