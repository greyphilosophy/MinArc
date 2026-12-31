# Calgary payload accounting

Run `python3 -m unittest research.gap.test_ledger` from the repository root.
The primitive-language checks run these tests and compile
`proofs/PayloadGap.lean`. The tests read the two historical MinArc traces
from `evidence/order-trace.json` and use synthetic reference events to
exercise the parser. They require no corpus, external decoder or network.

The original payload used 616,052 bytes. Changing the order and refitting
used 615,841 bytes. Per-file renormalizations saved 1,700 bits before
12 extra framing bits, leaving 211 bytes saved. This comparison measures
the older causal encoder. It does not predict savings for current models.

## Optional full reference measurement

In GitHub Actions select **Calgary 511909 payload trace** and **Run workflow**.
The job fetches a pinned archive, instruments the reference decoder and
verifies the 14 output hashes. It then generates and checks a concrete Lean
witness. Allow up to six hours. Only a successful run establishes the
full comparison. A failed run can still upload partial logs.

To check a successful artifact locally, place its JSON and Lean files under
`evidence/` and `proofs/` as packaged, then run `python3 research/gap/ledger.py`.
The Lean identities account for signed differences and stream framing.
The measurements, compiler and output hashes remain external evidence.
