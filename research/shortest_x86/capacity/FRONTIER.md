# Expert count and capacity

Run from the repository root using Linux x86-64, GCC 14.2, binutils 2.44
and Lean 4.19 on PATH. Only run images compiled locally from trusted source.

    python -m research.shortest_x86.capacity.frontier /path/to/book1 --jobs 7
    python -m unittest research.shortest_x86.capacity.test_frontier

The opt-in benchmark keeps the smaller autonomous defaults unchanged.
Every row is a parallel, equally weighted ensemble. Capacity means expert
count times recurrent width. It is a proxy for model size, not equal CPU
time. At each count we hold capacity at 768 or 1536, then hold width at
27 to increase capacity in proportion to the count. These fixed capacities
divide evenly across all five counts. The 32×27 control reproduces the
previous winner. Training uses output rates 6/64, 9/64 and 12/64 with
the same 1/64 embedding update, seed rule and raw input throughout.

Plans are [mode, count, width, rate numerator]. Sizes include the stream
and complete static executable, measured under -Oz, then -Oz with
-fno-tree-ter or -fno-inline. Subtract stream from size for all reader
costs including ELF headers, padding, framing, initialization and model
code. No external state or trained weights are supplied. RAM is the
writable data segment including output, excluding stack and file mappings.

Frontier.lean checks the grid and capacity relationships. The Python
driver generates a Lean certificate for all 135 complete prices and
the 15 within-cell minima. Each cell winner is checked by executing
its selected build with empty environment, empty working directory and
no input, comparing all output bytes. The ledger records the hashes in
cell order. Measurements and machine implementation are external to Lean.
No optimum is claimed outside this grid or for transformed Calgary.

## book1 results

Each cell gives complete bytes and the best rate numerator over 64.
The 768- and 1536-unit columns use widths 768/k and 1536/k respectively.

| Experts | 768 units | 1536 units | Width 27 |
|---:|---:|---:|---:|
| 32 | 244879 (6) | 245062 (6) | 244865 (6) |
| 48 | 245137 (9) | 244900 (6) | 244879 (6) |
| 64 | 245456 (9) | 244891 (6) | 244883 (6) |
| 96 | 246319 (9) | 245116 (9) | 244881 (6) |
| 128 | 247258 (12) | 245452 (9) | 244881 (6) |

The 768-unit and 1536-unit data segments occupy 106,415,875 and
207,868,675 bytes respectively at every count. At width 27, the 48-expert
stream saved two bytes but reader cost rose 16 bytes. The 128-expert
stream tied the 32-expert stream and used 461,500,675 writable bytes
versus 119,097,475. The minimum at 128×6 falls on the upper rate
boundary. All width-27 winners fall on the lower boundary, so these
measurements alone do not identify the continuous optimum.
