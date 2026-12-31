# Joint pricing of Calgary predictor coefficients, masks and whitespace

This optional x86-64 search takes the exact 571314-byte positional image
from [#88](https://github.com/greyphilosophy/MinArc/pull/88). Its SHA-256
is pinned in build.py. Use Python 3.11+ and Lean 4.19 from research/shortest_x86.

```sh
python3 -m unittest test_weighted_joint
lean -DwarningAsError=true synthesis/Joint.lean
python3 frontier_cli.py weighted-joint control.run Calgary events new-output --replay
```

Calgary is the 14-file concatenation from round15.json. Supply the same
5975784-byte events file as precision/search.py. Omit --replay to price
without running native code. The build and tests need no new target-side
library. The CLI checks both input digests and all corpus members. Only
the pinned winner can execute. The tables and event cache are search inputs.

## Search

* Keep all twelve physical IEEE words fixed. Move RSI among aligned words
  that have a terminating zero within the pool for memfd_create. The cursor
  must also reach the packed input and all indexed loads with signed bytes.
  Compare adding the immediate 0x3f800000 and reading the identical bits of
  1.0. Anchoring at 1.0 shortens its own load by one byte and the integer
  addition by three. No numerical predictions change.
* Reconstruct the 32 masks in order. Read a seven-bit rank and one boundary
  bit, escaping rank zero. Add a byte bias then rotate left. Charge the
  actual LAHF/SAHF pair when rotating, preserving carry across arithmetic.
  All 2048 bias/rotation choices were inverted and independently decoded.
  Rotation 5 with bias 192 cuts nine escapes to two, costing four extra
  instruction bytes. The net saving is three. Requires LAHF/SAHF in long mode.
* Replay 248986 whitespace decisions with adaptive counts. Each final
  four-byte word in [0xb18e374a,0xb3e34b7d] keeps the decoder inside the
  same interval. For each length 1 through 4 solve the congruence for
  borrowing the start of the picture. Emit a second write of the picture
  after rewinding the cursor. The three feasible lengths cost 12 extra
  bytes each, saving 1, 2 or 3 data bytes. The unchanged stream wins.

There are 10436 feasible coefficient/table layouts and four independent
side prices including unchanged. Additivity prices 41744 combinations.
Only the winning layout needs emission for each side option. The single
winner retains every byte starting at the packed prefix.

| Component in bytes | Input | Selected |
|---|---:|---:|
| ELF, decoder, constants excluding table loop | 973 | 969 |
| Mask loop | 22 | 26 |
| Mask digits | 85 | 78 |
| Packed prefix | 13218 | 13218 |
| Main | 496391 | 496391 |
| Seismic | 37781 | 37781 |
| Whitespace | 4573 | 4573 |
| Picture | 18275 | 18275 |
| Implicit zero fill | -4 | -4 |
| Total | 571314 | 571307 |

All immediates, relocation fields, repeated logic and framing are included.
No additional mode tag, model or dictionary ships. The joint Lean theorem
bounds the larger set including all 12 aligned anchors, even those rejected
by the cursor and name checks. It checks the arithmetic lower bound, rotations,
inverse bias, coefficient savings, endpoint examples and attaining price.
It trusts the extracted histogram, final interval and machine-code costs.
Python checks layouts and cached side decisions. The price bound covers the specified
grammar only. It does not optimize arbitrary weights or retrain the predictor.

## Validation and incremental CPU

receipt.json records the final build including disk reads, hashes, search,
side replay and output. Including Python startup it took 6.488 CPU seconds.
The Lean check took 17.982 CPU seconds and unit tests 4.817. The three
alternative handoffs took 11.058 CPU seconds, and separate side replays
and anchor builds took 28.088. All three matched the original interval
and differed in the inner ELF only within the terminal word. Checking
coefficient alternatives took 37.869 CPU seconds including rejected probes.
The last two anchor positions lacked a terminator in the constant pool
and are excluded. All 18 remaining layouts for the selected table emitted
the same 587236-byte inner ELF as the control, with argv[0] equal to m.
Inner SHA-256 is fb47b7cdea8c6fef2672c3fa62a8cf274dbc7f84dde1888dd713c4ee2f0bb5f7.
The first standalone run stopped before output after 251.828 CPU seconds. The accounting starts with
the supplied executable and events. It excludes upstream model training,
event capture, exploratory development iterations and hosted CI.

## Manual standalone verification

The 571,307-byte search result is pending standalone verification.
CI runs the price proof and offline tests only. On an isolated x86-64 Linux
host, from research/shortest_x86, run the following with private paths.

    python3 -m synthesis.manual IMAGE CALGARY NEW_RECEIPT.json

IMAGE is the pinned winner.run, CALGARY holds all 14 original files, and
the receipt must be a new path outside the checkout. The command checks
the input hashes, runs a private copy with empty environment and closed
input, and verifies every output byte. A child failure also writes a receipt
and returns an error. Require successful exit and exact output. Keep the
image, inputs and receipt private. Record host, CPU and any emulation
separately. Emulated timing cannot establish native performance.
