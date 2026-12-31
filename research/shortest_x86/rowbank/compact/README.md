# Seven-bank packed layout search

Hold PR 113 plan 5, the transposed state table and the 496256-byte
arithmetic stream fixed. Screen 40 GCC settings including the control
against a same-length placeholder stream. The prefix packer sees only
the code and the 4800 seismic header bytes. The arithmetic stream is
outside its input. Recheck the full 16-way crossing of the four best
individual switches on the real payload. The control must match PR 113
byte for byte. The switches affect the inner translation unit only.

From the project root with GCC 14.2.0 on Linux x86-64 use the 571239
packet seed, original Calgary files and matching signals and levels.

```
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" row-layout bench NEW_DIR CALGARY SEED CACHE
python3 "$cli" row-layout audit
python3 "$cli" row-layout cached NEW_DIR CALGARY
python3 "$cli" row-layout native NEW_DIR CALGARY
```

Mask 15 wins at 571078. The packed region drops from 13305 to 13139.
The other bytes comprise 1080 loader and masks, 37781 seismic samples,
496256 main, 4573 line breaks and 18249 picture. Four implicit zeros
are restored by the mapping. The search option and trace cost no bytes
in the delivered ELF. The packed region includes headers and constants.
Lean checks switch enumeration, accounting and the minimum over the 16
recorded prices. The compiler, stream generation, measurements and
reconstruction checks are empirical.

CPU seconds include user and system time. Recreating the signals, levels
and reference from the pinned seed cost 825.772. All 14 SHA-256 checks
passed. The 40 initial probes took 129.459 and a 16-way dry run 52.828.
The real search took 102.092 including trace checks, full forecasting,
arithmetic round trip, compilation, packing and loader handoff.
Cached reconstruction took 89.712. These stages overlap in wall time.
Tool setup, repository operations, interactive inspection and CI are
outside these benchmark costs.
