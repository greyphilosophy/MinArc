# Seven-bank packed layout search

Hold PR 113 plan 5, the transposed state table and the 496256-byte
arithmetic stream fixed. Screen 40 GCC settings including the control
against a same-length placeholder stream. The prefix packer sees only
the code and the 4800 seismic header bytes. The arithmetic stream is
outside its input. Recheck the full 16-way crossing of the four best
individual switches on the real payload. The control must match PR 113
byte for byte. Use compiler command-line flags. The switches affect the inner translation unit only.

From the project root with GCC 14.2.0 on Linux x86-64 use the 571239
packet seed, original Calgary files and matching signals and levels.

```
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" row-layout bench NEW_DIR CALGARY SEED CACHE
python3 "$cli" row-layout audit
python3 "$cli" row-layout cached NEW_DIR CALGARY
python3 "$cli" row-layout native NEW_DIR CALGARY
```

Mask 15 wins at 571083. The packed region drops from 13305 to 13144.
The other bytes comprise 1080 loader and masks, 37781 seismic samples,
496256 main, 4573 line breaks and 18249 picture. Four implicit zeros
are restored by the mapping. The search option and trace cost no bytes
in the delivered ELF. The packed region includes headers and constants.
Lean checks switch enumeration, accounting and the minimum over the 16
recorded prices. The compiler, stream generation, measurements and
reconstruction checks are empirical.

## Validation and cost

The standalone verification ran the unmodified ELF with no input,
empty environment and no forecast cache. An independent rebuild produced
the same SHA-256. Both cached and native runs reproduced all 3141622
bytes, checked against the 14 manifest hashes. Exit status and stderr
length were zero. Peak native RSS was 758808 KiB.

| Stage | CPU seconds | Wall seconds |
|---|---:|---:|
| Restore trace and corpus from pinned seed | 825.772 | 828.734 |
| Initial 40 probes | 129.459 | 127.772 |
| Placeholder crossing | 52.828 | 51.969 |
| Rejected source directive search | 102.092 | 102.706 |
| Rejected cached replay | 89.712 | 89.930 |
| Short diagnostic probes | 293.993 | 292.403 |
| Recheck 16 directive startups | 143.344 | 143.386 |
| Rebuild and check 16 command-line startups | 93.840 | 92.968 |
| Final command-line search | 87.351 | 86.346 |
| Final cached replay | 67.271 | 67.270 |
| Final standalone child | 792.185 | 795.033 |

The earlier pragma implementation stalled before output. I stopped
its direct run after about 77 minutes. Its final CPU usage was unavailable.
The timing rows therefore give a lower bound. Stages overlap in wall
time. Timings cover benchmark work, excluding developer tools and CI.
The final search includes cache verification, full forecasting, arithmetic
round trip, compilation, packing and handoff. The 40 probes (screen.txt)
and dry.txt used source pragmas and a placeholder stream. Those sizes
are excluded from the certified set. Cached replay bypasses forecasting
and cannot substitute for a direct run. Only the minimum was verified
end to end. Other command-line builds have size and startup checks only.
