# Causal association on the posterior word model

The 32-coordinate schedule won on full Calgary. Coordinate i retains
a coefficient of 1/2 + i/64 before the input and squash, ranging from
0.5 through 0.984375. The decoder generates this schedule without
a transmitted parameter table. The original retention was 0.75.

| Plan | Main | Packed at best | Columns | Other layout | Best minus control |
| --- | ---: | ---: | ---: | ---: | ---: |
| Posterior control | 493602 | 14474 | 569452 | 569445 | 0 |
| Shared successors | 493551 | 14564 | 569495 | 569484 | +39 |
| Recall with words | 493273 | 14779 | 569421 | 569438 | −24 |
| Clocks | 493552 | 14458 | 569379 | 569397 | −66 |
| Wider gated state | 493583 | 14510 | 569465 | 569462 | +17 |
| Context correction | 494177 | 14592 | 570138 | 570147 | +693 |
| All five | 493988 | 15067 | 570424 | 570439 | +979 |

Both layout columns give total standalone bytes. Each price adds 61,369
fixed bytes (42,267 GEO, 18,253 picture and 849 framing and other fixed
charges after packing). The 4,800-byte prefix handled by the outer packer
is accounted for by the inherited linker's packing convention.
The 4,096-slot posterior policy is unchanged. Source generation is shared
by the trace probe and the native decoder.

* Shared successors count matching pairs in the last four successor hashes
  of the previous word and the candidate's latest predecessor. Hashes
  intentionally alias into 8,192 buckets. Zero successor hashes are ignored.
* Recall adds a separate residual for the inherited age-discounted
  quantized state search over 512 positions per preceding byte.
* Clocks vary the recurrent coefficient by coordinate.
* Gated doubles width to 64 and interpolates the old state and proposal
  using the squashed learned byte row. It shares the existing online
  updates. This is a compact gate with no separate temporal backpropagation.
* Context learns correction terms from bit errors indexed by prefix,
  parenthesis state, punctuation distance threshold, previous uppercase
  letter and file class. The parenthesis flag follows the latest delimiter.
* Joint enables all switches. The schedule acts inside the gated proposal.

## Reproduce

Use the [suffix inputs](../suffix/README.md), including the pinned PR 99
seed and teacher signals. Use a fresh output directory on x86-64 Linux.
The experiment used Debian GCC 14.2. The CLI below prices all seven plans,
replays only the minimum with empty environment and no stdin, and writes
results.json, winner.run, native.json and verified.json. CPU includes the
driver and waited child processes. Input preparation is external.

```sh
python3 -m research.shortest_x86.association.run WORK SEED CALGARY SIGNALS
python3 -m research.shortest_x86.association.audit
python3 -m unittest research.shortest_x86.association.test_association
```

The last two commands check the committed evidence and a synthetic probe.
CI does not rerun Calgary. The measured table combines three batches with
the same input checks and 18,022,496 decisions, 8,064 inferred. Arithmetic
replay checks all coded outcomes. The witness check compares all 3,141,622
output bytes against the 14 manifest-verified files in order. Lean checks
discrete abstractions and the finite minimum on the submitted costs.
It does not verify generated machine code, floating point equivalence,
or optimality beyond these fourteen prices. The other 25
nonempty switch subsets are outside the experiment.

## Cost and replay

The three completed pricing batches took 3,220.097 CPU seconds including
setup, compilation, forecasts, recoding, packing and both layouts. The
winning native replay took 1,350.767 CPU seconds, 1,452.757 elapsed seconds
and 777,884 KiB peak child RSS. Successful work totals 4,570.864 CPU
seconds. Batches overlapped in wall time. The native receipt binds the
winning SHA-256 to the output digest and exact byte comparison.

The control and recall attempts with signal 9 consumed another 926.095
and 651.421 CPU seconds respectively. Recorded CPU therefore totals at
least 6,148.380 seconds. Initial failed setup, an earlier killed control
run, an out-of-space gated attempt, input preparation and CI have no
complete CPU receipts and are excluded. The gated retry is counted.
The recall price has no successful standalone receipt. Only the
winning clocks image is certified here as independently replayed.
