# Competing output updates on book1

Run from the repository root with Lean 4.19.0 and GCC 14.2 on Linux x86-64.
Choose a fresh output path. Keep images local.

    python -m research.shortest_x86.capacity.competition /tmp/cal/book1 /tmp/winner.run --jobs 7 > /tmp/competition.json
    python -m unittest research.shortest_x86.capacity.test_competition

This opt-in search uses the differentiated 32 × 27 reader from CONVERGE.md.
A plan is (steering numerator in 64ths, spread, adaptive vote).
The existing C++ reader divides STEER by four, so the driver passes numerator/16.
All plans start at rate 1 and switch at the next byte after 32768 bit misses.
Zero spread keeps the existing control. Otherwise j modulo four determines
an expert's late output learning rate in units of 1/512.

* Fast uses 8+s and slow uses 8−s.
* Reversal uses 8+s on a changed bit at this tree node, 8−s on a repeat,
  and 8 on first sight. History includes the early phase.
* Damped uses 8−s when the ensemble is strictly inside (3/8,5/8), else 8.

At s=8 some output updates freeze. Recurrent learning continues. The adaptive
vote runs from the beginning, with each cohort's mean weighted by the reader's
positive logistic approximation applied to its trust score. After decoding,
update trust by discounting by 255/256, adding ensemble squared error minus
cohort squared error, then clipping to ±15. This is a heuristic with no
Bayesian regret guarantee. All parameters and state initialization are in
the reader. No stream of rates, votes, or cohort labels is sent.

## Full book1, 768771 bytes

| Steering | Spread | Vote | Packet | Reader | ELF |
|---|---:|---|---:|---:|---:|
| 60/64 | 0 | control | 238395 | 1944 | 240339 |
| 60/64 | 7 | adaptive | 237653 | 2408 | 240061 |
| 62/64 | 3 | adaptive | 237526 | 2408 | 239934 |
| 63/64 | 0 | control | 237552 | 1944 | 239496 |

The best competing packet saves 26 bytes over the winning control, while
the reader costs 464 extra. The winning control improves the earlier ELF
by 843 bytes. Its writable segment is 119097475 bytes versus 119098531
for the adaptive finalist, including output, excluding stack. File totals
include the terminated packet, ELF headers, alignment, constants, model,
decoder and stdout code. Compilation, offline search and proofs are outside
the file. Timings in seconds are indicative under concurrent load.

The exploratory menu grew after inspecting initial results. The certificate
covers exactly 28 plans × 3 reader builds, including five controls. It does
not cover the full Cartesian product or establish generalization. Lean checks
rate properties, an exact algebraic score identity, menu coverage, cost
accounting and minimality given the observed sizes. It does not verify
floating point, GCC, the ELF or measurements. The optimizer runs the selected
image with empty environment, empty working directory and closed input
from /dev/null, comparing all stdout bytes to the source.

To recheck just the recorded measurements without re-encoding, run from
the repository root with Lean on PATH.

    python - <<'PY'
    import json, subprocess, tempfile
    from pathlib import Path
    from research.shortest_x86.capacity import competition as c
    root = Path(c.__file__).parent
    report = json.loads((root/'competition-book1.json').read_text())
    index, text = c.certificate(report['rows'])
    assert index == report['winner']
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'Check.lean'
        path.write_text((root/'Competition.lean').read_text()+text+'#print axioms measured\n')
        subprocess.run(['lean', path], check=True)
    PY

For the checked-in report we additionally replayed the original control,
the best competing reader and the spread-seven reader at 60/64. Non-null
decode times mark successful byte comparisons.

## Reusing predictions and steering residuals

The second ledger covers 15 plans × 3 builds. One control also appears in
the original 28 plans. Both searches include the same 239496-byte minimum
with identical ELF SHA-256. The menus are exploratory and finite.

    python -m research.shortest_x86.capacity.reuse /tmp/cal/book1 /tmp/reuse.run --jobs 7 > /tmp/reuse.json
    python -c 'from research.shortest_x86.capacity import reuse; reuse.verify_ledgers()'
    python -m unittest research.shortest_x86.capacity.test_competition research.shortest_x86.capacity.test_reuse

The second command checks both checked-in ledgers with Lean without a
benchmark. The original optimizer and menu remain available.

| Full book1 | Packet | Reader | ELF | Writable segment |
|---|---:|---:|---:|---:|
| Original adaptive winner | 237526 | 2408 | 239934 | 119098531 |
| Fused adaptive votes | 237526 | 2392 | 239918 | 119098531 |
| Best residual competition | 237687 | 2040 | 239727 | 119097475 |
| Control | 237552 | 1944 | 239496 | 119097475 |

**Fused votes.** Plan [248,3,"fused"] retains four cohorts, adaptive trust
and spread 3/8 at steering 248/256. Each prediction contributes to its vote
as soon as it is available. Lean proves the traversal identity for arbitrary
pure prediction and accumulation functions without changing summation order.
The original and fused ELF packet suffixes matched byte for byte on book1.
Packet SHA-256 is 60384156a61c3f9a68ce78ca564cbaeec0d1fa3927a8b1a40b0be338593628f3.

**Residual competition.** Plans [t,s] use steering t/256. Zero spread
selects the existing reader. Other plans use the arithmetic mean and two
late rates. After decoding the current bit, reuse the steering difference
p[j]−q to tell whether the expert gave the actual outcome more mass than
the ensemble. Winners use (128+s)/8192, others including ties use
(128−s)/8192. No trust scores or per-node history are stored. The plan
[252,−1] slows successful experts slightly and speeds up the rest. Its
reader saves 368 bytes against the original adaptive winner while the
packet grows 161 bytes, saving 207 overall. Versus the control both the
packet (+135) and reader (+96) cost more. Positive spreads in the initial
sweep were particularly costly on this input.

The initial coarse rates in eighths were re-expressed exactly in 128ths.
Lean checks this rescaling, the ranking test, rate bounds, steering
identity and cost comparison in exact arithmetic. Steering 248 is reserved
for the fused plan in the Lean menu, with other triples encoding steering,
spread magnitude and negative sign. For both ledgers the proof assumes
measured lengths. It does not certify floating-point execution. Timings are
wall seconds under varying shared load and should not be compared as speed
measurements. The winner, best residual plan and fused plan were tested
with standalone byte comparisons. Executables stay local.
