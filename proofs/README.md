# Minimum-size partition certificates

The design question is whether the model savings from sharing a fit pay for the resulting payload. For each allowed interval, measure the available alternatives. A single interval from start to finish represents whole-file fitting when the input fits the native limit. A sequence of adjacent intervals represents independent fits. Choose by total bytes alone.

## Search space and costs

- Boundaries start at byte zero, advance by `--grid-bytes` (default 8 MiB), and include EOF. Every positive span of at most 1 GiB between these boundaries is considered. Grid 1 admits every byte boundary, but the number of spans grows quadratically before the span limit. Start with small inputs.
- Each span starts with fresh model state. The encoder measures literals, uses a two-byte repeat for constant spans and skips modeled packets when the literal already beats the minimum header plus stream overhead. For other spans it tries Flex Joint 2 with the extension on each fitted tree. The underlying fitter can skip a fit when its work queue is too large. The proof covers the resulting options, including literal fallback.
- For every distinct recorded length per interval, the encoder emits an edge with its length plus 40 bytes. The dynamic program keeps a cheapest predecessor for each endpoint. It stores one winning packet per endpoint on disk during search. CPU and memory never enter the score.
- MNP1 uses the MNA1 little-endian layout with magic MNP1. The 48-byte file header includes the maximum permitted member length. A frame stores two 32-bit lengths, a 32-byte member digest and the packet. Positive member lengths may vary. The decoder checks their sum against the original length and verifies the complete output digest. Older MNA1 readers cannot read MNP1.
- Archive sizes exclude the separately stored Lean evidence. No evidence, model cache or original file is required for decoding. If distributing the proof, account for its size separately.

## What Lean proves

[Optimal.lean](Optimal.lean) defines a Plan inductively. The empty plan costs 48 bytes. Appending an edge adds its full framed length. For every edge from i to j of cost w the verifier checks

    price[j] ≤ price[i] + w

Since price[0] is 48, induction shows that every plan reaching vertex j costs at least price[j]. A second induction checks an actual route from zero to EOF with the claimed archive size. Equality of that size with the final price gives both attainability and a lower bound. This certificate stays valid regardless of which algorithm found the route.

Each generated .lean file contains the generic theorem, byte offsets and archive digest in comments, measured edges, chosen route, prices and a concrete theorem checked using kernel reduction. Vertex numbers index the offsets. The script uses no Mathlib, native_decide or admitted lemmas. Run `lean archive.min.lean` with the pinned version on a trusted, locally generated script. Lean files are executable source. Check the archive hash separately with `sha256sum archive.min`.

The theorem quantifies over the supplied graph. Python supplies the grid, candidate measurements, correspondence to bytes and archive digest. Lean does not verify their completeness or accuracy, the C++ codec, or the link between the hash comment and a particular file. The encoder checks the written size and decodes to verify the source digest before publishing. The regression tests also compare actual recovered bytes. Different fitting algorithms, new predictors or shared state across members could yield smaller archives.

## Reproduction

From the project root with Lean 4.19.0 available, run

```bash
bash core/build.sh
lean proofs/Optimal.lean
python3 test_optimal.py
```

For 1,024 copies of byte 97 followed by 1,024 of byte 98, use a 1,024-byte grid. The two repeat frames cost 42 bytes each, giving 132 bytes with the header. In the development run the best single frame cost 142 bytes, giving 190 bytes total. The negative tests introduce a cheaper direct edge and remove the witness route independently. Lean must reject both.

For many intervals, the proof file, kernel recursion and memory use can become limiting. A failed check stops publication. Coarsening the grid changes the claim. A certificate for a coarser grid cannot rule out cheaper boundaries between grid points.

The pre-merge partition prototype used MNA2 with a fixed 1 GiB maximum span. Readers recognize that exact legacy combination. Residual MNA2 uses a fixed chunk size of at most 64 MiB. New partition archives use MNP1 to keep these wire formats distinct.

## Repository-wide axiom audit

Run `python3 -m unittest proofs.test_audit_axioms` and
`python3 proofs/audit_axioms.py` from the repository root with the pinned
toolchain. Set `AUDIT_JOBS=1` to limit parallelism. The separate
`bash proofs/check_bridge_axioms.sh` command fetches the pinned Rattle
dependency and requires elan with Lean 4.33.1 installed. The isolated
Mathlib analytical package under `proofs/mathlib/` is audited separately with
`bash proofs/check_mathlib_axioms.sh` (see [proofs/mathlib/README.md](mathlib/README.md)).
The Primitive language workflow requires both audits and the original conformance job.

The main audit discovers tracked Lean sources with Git and regenerates
RegionData for Recorded. It builds temporary copies with isolated import
paths because different experiments reuse module names. Put imports and
anonymous examples at the start of their own lines. The audit turns examples
into private definitions in those copies so their proof terms survive.
It walks kernel dependencies of safe declarations, including private helpers
and proofs inside definitions. A compilation error or missing audit marker
fails the job. Temporary benchmark outputs outside the tracked tree are
outside this check.

The ordinary allowlist is propext, Classical.choice and Quot.sound.
Compiler evaluation adds trust in Lean's compiler. The main audit checks
local uses of Lean.ofReduceBool for the bv_decide certificate verifier.
Other native computations are confined to the reviewed files in
[native-evaluation.sha256](native-evaluation.sha256). Those files still
undergo the complete forbidden-axiom check. Prefer kernel proofs. Before
updating a digest, review the changed source and its native evaluations.
Remove the entry when the last native check is eliminated. The Rattle
bridge has no compiler exception. These checks assume trusted toolchains
and CI scripts and do not certify C++ execution or benchmark inputs.
