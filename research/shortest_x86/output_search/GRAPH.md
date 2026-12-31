# Independent predictor graph search

Run from the repository root with the Linux toolchain in PREDICTION.md.
Use trusted inputs and toolchains. The search executes native code.

```sh
python3 -m optimization.x86 output-discover /path/to/calgary fresh-output
cd research/shortest_x86/output_search
python3 test_graph.py
python3 graph_check.py --image /path/to/fresh-output/winner.run
lean -DwarningAsError=true Graph.lean
lean -DwarningAsError=true GraphMinimum.lean
```

A single file under 16 MiB can also be used. The published checker
targets the Calgary run. The graph starts from independent model 9.
The finite grammar crosses three counter laws (cap, threshold, floor,
right shift), two context lags, two fourth-bank routes and two learning
shifts. On a hit the counter increments to its cap. Above threshold the
opposite count becomes floor plus its shifted value. The three laws are
(255,5,4,2), (63,3,2,2) and (255,2,1,1).

The generator pairs the previous byte with lag 2 or 5. The hash of
that pair feeds a feature, a word-conditioned feature and an extra
mixer row selected by XOR with high-nibble history or the current
partial byte. These three uses share one calculation. The topology
template and shared expression are supplied. The search selects the
lag, route, update law and shift (12 or 13) jointly.

All 24 packets were screened on the first 32,768 bytes. Only the first
minimum per route advanced. Both chose the original law, lag 2 and shift
13. Lean checks those sample minima and separately checks the complete
prices below. No full-corpus bound covers the other 22 configurations.
The proofs cover abstract transitions, causal composition, sharing,
local updates and integer loss sums. Compilation, execution and floating
point diagnostics are external evidence.

| Reader | Packet | Overhead | ELF | Native CPU s | Row CPU s |
|---|---:|---:|---:|---:|---:|
| Independent control | 700403 | 2085 | 702488 | 161.044 | 191.382 |
| Nibble history | 699292 | 2212 | 701504 | 26.242 | 42.536 |
| Partial byte | 701247 | 2233 | 703480 | 64.194 | 81.181 |

All three emitted the 14 files in manifest order, 3,141,622 bytes exactly.
Total search CPU was 420.012 s including screening (104.894 s), compiling,
encoding, linking, native checks and selection. Peak child RSS was 73,344
KiB. Single-run timing varied under load and does not establish speedup.

## Diagnostic teacher

With NumPy and the historical forecast whose digest is recorded in
../stream_attack.json, run diagnose.py CALGARY FORECAST null for the
control or pass '[0,2,0,13]' as the last argument for the winner.
The teacher is excluded from search and decoding. For obj1 and obj2,
remove one framing byte each and require identical outcome bits before
comparing ideal log losses. No alignment is assumed for other files.

The teacher used 50,520.91 ideal bytes across these files. The control
used 68,427.30 and the winner 68,056.73. The winner gained 381.36 on
obj2 and lost 10.79 on obj1. This is a partial diagnostic on different
history streams, not an exact attribution of the ELF difference.

Both diagnostics added 89.215 CPU s for a combined 509.227 CPU s.
Peak diagnostic parent RSS was 296,012 KiB. These costs exclude historical
teacher generation, postprocessing, Lean, regression tests and CI.
