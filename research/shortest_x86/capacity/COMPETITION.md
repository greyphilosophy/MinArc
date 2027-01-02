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
