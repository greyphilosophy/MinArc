# Joint Calgary search

The 571,236-byte result pairs the #98 seven-bank model with the transposed
table reader from #99. This is the minimum over ten models and two layouts
on the #92 control, fixed compiler and Calgary inputs. No generalization
or global minimum is claimed.

| Model | Main | Packed reader in original layout | Original ELF | Transposed ELF |
|---|---:|---:|---:|---:|
| #99 recent misses | 496323 | 13233 | 571239 | 571253 |
| #98 even rows | 496269 | 13291 | 571243 | **571236** |

The transposed reader costs 13284 packed bytes. The 54-byte main saving
against #99 pays for 51 extra reader bytes. Transposition saves seven
bytes against #98 with the identical probability trace. The original
layout reproduces #98's size and trace, not its file hash. The #99 build
pipeline regenerates both reader layouts. Each price includes 1080 loader
and mask bytes, 37781 seismic, 4573 side and 18249 stored raster bytes.
Four trailing zeros are mapped. The raw 4800-byte seismic header, compiled
model, layout and alignment are charged in the packed region. No separate
weights or selector ship. The larger row table retains #98's additional
1540096 zero-initialized bytes versus the base table.

In addition to the two controls, recompute #99's gradient permutation and
move the update-rate bits along with the roles. Cross consecutive and even
indices with residual steps 1/128 and 1/256, each with and without replacing
the first residual lookup by a three-miss key. The original pointer is
restored before the first-stage update. The control does not supply the
winning score. Rank by estimated bits on the first 262144 cached events.
Recompute all models over 18022496 events, encode and check the main
stream, then verify all 20 loader handoffs. The best prefix model, index
6, finished 25 bytes above the minimum in its cheaper layout.

Joint.lean and JointLedger.lean check the role permutation, rate bits,
row selection, temporary pointer restoration, finite coverage and minimum
on measured prices. Native execution and the measurements are empirical.
The JSON records parent, child user and child system CPU seconds plus
wall time. Setup and screening cost 60.417 CPU seconds. Total warm search
including screen, encoding, linking and handoffs used 855.180 CPU seconds
over 938.284 wall seconds. Lean checks used 8.586 CPU seconds. A failed
probe compilation used 14.276 CPU seconds. Historical checkpoint and cache
construction, tool setup, editing, transfer and CI are excluded.

Use the same prerequisites as sharing/README.md. From repository root run

```sh
python3 research/shortest_x86/frontier_cli.py shared-corrections joint-audit
python3 -m unittest research.shortest_x86.sharing.test_joint
(cd research/shortest_x86/sharing && lean -o Joint.olean Joint.lean && LEAN_PATH=. lean JointLedger.lean)
python3 research/shortest_x86/frontier_cli.py shared-corrections joint NEW_DIRECTORY CALGARY CONTROL CACHE
```

Use trusted inputs. The last command executes generated code and expects
the 571259-byte control and the signals and levels cache. It writes
winner.run and joint.json before the independent native replay.

## Standalone verification

The rebuilt winning ELF matched the measured SHA-256. The unmodified
executable ran in a fresh directory with empty environment and stdin
from /dev/null, without a trace. It exited zero with empty stderr.
All 3,141,622 bytes matched the pinned concatenation SHA-256 and each
of 14 slices matched its file digest using the offsets and lengths in
rate_synthesis/native.json. See joint_native.json for the receipt.

The successful child used 994.178 CPU s, 999.522 wall s and 758,552 KiB
peak RSS. Including the verifier and process startup, the run used
994.781 CPU s and 1000.154 wall s. Extracting the saved cache and rebuilding
only the winner used 40.391 CPU s. The CLI audit and 15 regression tests
used 1.964 CPU s. Seven earlier SIGKILL attempts plus initial orchestration
used approximately 1675.854 CPU s outside the successful benchmark.
The executable remains local.
