# Aligned object-data contexts

Use the [independent predictor toolchain](PREDICTION.md) on Linux x86-64.
The search runs generated native code. Use trusted inputs and tools.

```sh
python3 -m optimization.x86 output-object /path/to/calgary fresh-output
cd research/shortest_x86/output_search
python3 test_object.py
python3 object_check.py --image /path/to/fresh-output/winner.run
lean -DwarningAsError=true Object.lean
lean -DwarningAsError=true ObjectPrice.lean
```

The encoder finds the first matching classic resource fork using a 256-byte
header layout, adjacent data and map, and the duplicate header. Both segment
bounds are compiled into the measured reader. This heuristic can miss other
formats or accept unrelated data. It neither parses instructions nor assumes
that all resources are code. The optimizer also accepts individual files
under 16 MiB containing this layout. A missing fork raises an error.

Each width (two or four) contributes four programs. They condition on
phase, preceding complete groups, byte lanes and neighboring bytes,
replacing three existing contexts and adding three. The two optional
substitutions use a masked instruction field and a modular relative target.
The original match coefficient stays in slot 17. These features only fire
inside the selected region. Learned state can affect later predictions.

A centered 64 KiB sample from the region selects the smallest arithmetic
packet per width. Both selected the unmasked history and lane variant.
The four-byte screen leader beat two-byte by 35 bytes but lost 424 bytes
on the whole linked program.

| Reader | Packet | Overhead | Complete | Native CPU s | Row CPU s |
|---|---:|---:|---:|---:|---:|
| Control | 699292 | 2212 | 701504 | 177.387 | 238.862 |
| Two-byte | 696940 | 2548 | 699488 | 22.273 | 44.320 |
| Four-byte | 697357 | 2555 | 699912 | 101.387 | 118.899 |

All three reproduced the 14 Calgary files in manifest order, 3,141,622
bytes exactly. The search used 439.712 CPU seconds, including 37.617 for
input and screening, plus compilation, encoding, linking and native checks.
Peak child RSS was 73,344 KiB. Shared-host single-run times do not
establish a speedup. Lean checks group bounds, modular arithmetic,
exchange and the measured sample and full minima. Native semantics and
prices are external evidence. The six other sample programs have no
full-corpus lower bound.

For the optional NumPy diagnostic run object_loss.py CALGARY FORECAST
with the historical forecast identified in GRAPH.md. Compare object_loss.json
with diag1.json. The teacher is absent from selection and standalone replay.

On obj2 the ideal loss fell from 58,942.17 to 56,544.45 bytes.
Obj1 stayed at 9,114.56. These are fractional loss estimates. The
actual packet shrank 2,352 bytes and the linked reader grew 336.
The diagnostic added 46.141 CPU seconds (485.853 total) and peaked
at 296,148 KiB parent RSS. Totals exclude historical teacher generation,
the previously recorded baseline diagnostic, regression tests, Lean,
report generation and CI.
