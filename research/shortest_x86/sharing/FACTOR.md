# Factoring the PR 99 Calgary reader

The winner of the shared-corrections search uses one active pointer. We
try storing it in the additional slot of the existing 16-element pointer
array. PR 104's gain matcher checks both expression bodies before outlining
them. A third choice factors out the repeated clamp. When both operations
share one function, pass the accumulator by reference so that the correction
starts from the clipped first-stage value. The seven-bank layout and byte
routes from PR 104 do not occur in this model.

Each mask sets gain (1), extra slot (2) and clamp (4) independently.
The complete executable includes 1,080 loader and mask bytes, 37,781
seismic, 496,323 main including objects, 4,573 side and 18,249 stored
picture bytes plus the packed reader. Four implicit picture zeros are
excluded. No new selector ships.

| Mask | Packed reader | File |
|---:|---:|---:|
|0|13233|571239|
|1|13235|571241|
|2|13233|571239|
|3|13236|571242|
|4|13259|571265|
|5|13238|571244|
|6|13257|571263|
|7|13238|571244|

The exhaustive pass checked the inner ELF handoff for all eight forms.
The cutoff pass took no prior packed prices. It fully packaged the control
then stopped seven later packers as they emitted byte 13,233, preserving
the earliest index on ties. All eight still incur compilation costs.
Factor.lean proves the ordered two-stage identity, slot separation, cutoff
and minimum for these measured prices. It does not verify the compiler or
decoder. The minimum is conditional on accepting the control as valid.

Both passes produced the original executable byte for byte. The existing
replay-result.json for that exact digest records a trace-assisted match
of all 3,141,622 bytes. Four new standalone attempts were terminated by
signal 9 before producing output. The cause is unknown. The offline audit
checks this distinction. The live command requires an exact standalone
match and fails if the decoder is interrupted.

## Accounting

| Stage | CPU s | Elapsed s |
|---|---:|---:|
| Four-form pilot, exhaustive |29.661|30.150|
| Four-form pilot, cutoff |24.783|25.127|
| Eight forms, exhaustive |95.629|105.931|
| Eight forms, cutoff |30.782|47.019|
| Four interrupted standalone runs |1379.091|1426.924|

The measured total is 1,559.946 CPU seconds, including parent and child
costs for the searches, input checks and replay attempts. Elapsed times
overlap. Host load varied, so the timing difference should not be treated
as a stable speedup. This is a checkpoint benchmark. Training, checkpoint
production, earlier cached verification, editing, inspection and CI are
outside the measurements.

## Commands

From research/shortest_x86 on Linux x86-64 with procfs, Python 3.11+,
GCC 14.2 and binutils, run the offline audit or a live comparison.

```sh
python3 frontier_cli.py factor99
python3 frontier_cli.py factor99 CONTROL CALGARY NEW_DIRECTORY
```

CONTROL is the 571,239-byte PR 99 winner. CALGARY contains all 14 files
in the repository manifest. The live run writes both search ledgers and
native.json, including the exit status, elapsed seconds and CPU usage.
