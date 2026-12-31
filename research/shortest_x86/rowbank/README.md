# Projected seven-bank synthesis

Extend architecture/seven.py's shared dispatch to the projected control
from #107. Generate bank j at upstream position a+d*j for j in [0,7).
Use the seven even positions starting at zero, the seven odd positions
starting at one or the final seven consecutive positions. Try rates
1/128 and 1/512. Accumulate 16 hidden scores against each selected row
before one shared activation. After decoding, use the final probability
for both updates. Each row grows from 20 to 36 floats. This reserves
1,540,096 extra zero-initialized weight bytes across 24,064 rows,
while dropping the separate 512-byte correction table.

From the repository root use the original #99 ELF as packet seed.
The control rebuild must match #107 in the transposed layout.

```
cli=research/shortest_x86/frontier_cli.py
python3 "$cli" rowbank bench NEW_DIR CALGARY ELF571239 CACHE
python3 "$cli" rowbank audit
python3 "$cli" rowbank cached NEW_DIR CALGARY
python3 "$cli" rowbank native NEW_DIR CALGARY
```

Each source is compiled once. Prefix loss on 262144 events orders the
full cached runs. All seven forecasts cover 18022496 events. Both layouts
are linked for each. The loader and mask cost 1080 bytes, seismic data
37781, line breaks 4573 and stored raster data 18249. The reader restores
four implicit zeros. Packed sizes include code, constants and headers.

| Transposed build | Main | Packed | Total |
|---|---:|---:|---:|
| Control | 496311 | 13236 | 571230 |
| Last seven, 1/128 | 496256 | 13305 | 571244 |

Lean proves schedule bounds, distinct positions, column separation,
integer score identities and minima over 12 and 14 recorded prices.
It does not verify floating point, compilation or native execution.
The audit checks sources, membership, layout and pricing. The screen
and evaluation use the same corpus.

Search used 536.095 CPU seconds, 687.590 wall. Cached replay added
45.811 CPU seconds, 52.832 wall, matching all 3141622 bytes. Three
standalone attempts on the identical control ELF ended with SIGKILL
and zero output. Their child CPU seconds, wall seconds and peak KiB
were (39.765,57.587,473880), (28.975,37.468,552216) and
(9.215,9.346,548248). Wrapper CPU for the two Python attempts adds
0.132 seconds. Wall times overlap. No native success is claimed.
