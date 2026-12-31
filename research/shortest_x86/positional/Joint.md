# Joint hidden and positional search

The winner is **571,248 bytes**. Start from the 571,259-byte control price
on main at f70745c. The rebuild matches its forecast digest and price,
with a different outer file digest. Keep the bank-score correction
(graph 2,0,1), two-byte picture patches and the best positional mask
encoding fixed for linking. The winning hidden projections lower the
main stream by 13 bytes. The packed prefix grows by six bytes on the
original layout and recovers four on the column layout. Net saving is
11 bytes. Applying the column layout to the control saves only two.

| Hidden model | Main | Whole row layout | Whole column layout |
|---|---:|---:|---:|
| Single unit | 496335 | 571259 | 571257 |
| Shared oriented magnitude | 496322 | 571252 | 571248 |
| One projection, three gates | 496322 | 571281 | 571264 |
| Three distinct gates | 496324 | 571297 | 571289 |
| Shared clip | 496351 | 571277 | 571283 |
| Shared softsign | 496352 | 571290 | 571289 |

The winning executable stores 496322 arithmetic bytes, 13243 packed
prefix bytes, 973 fixed loader bytes, 22 mask-reader code bytes,
85 digit bytes, 4573 line-break bytes, 37781 seismic bytes and 18253
picture bytes less four implicit zeros. The prefix includes code, learned
constants and seismic headers. Extra online weights use 192512 bytes of
zero-initialized memory relative to the single unit. No trace or selector
is shipped.

[units.json](units.json) carries forward the five compiled feature blocks
from the [shared experiment](https://github.com/greyphilosophy/MinArc/tree/b9afe7e423f49963ebaef7cfa6a34f71be17fdbc/research/shortest_x86/projections).
The local array is renamed to avoid hiding the second-stage scores.
The winner applies the base sign times one quarter of absolute value
to x0+x16, x16+x0/2 and x0−x7. All six models train anew over the same
18022496 cached events with labels removed before prediction. Interval
readback checks coded bits and 8064 inferred object decisions. The same
forecast serves both state-table layouts. Each of the twelve actual
loader handoffs is compared against its compiled inner ELF.

The mask values are common. The positional search in search.py checks
2304 candidate encodings and admits 583 under the existing displacement
constraint. The least code plus tokens is 107 bytes at radix 256, scale
one, unsigned offset 185. With fixed-width pointers this price adds to
each row independently. There are 6996 combinations priced by addition.
Only the twelve best-basis images are linked. Joint.lean checks the
measured price list, the product lower bound given 107, table indexing
and feature reuse given inverse masks. The basis minimum is checked
by enumeration in test_search.py. Compilers, floating point, measured
sizes, reconstruction and loader assumptions remain empirical. This
does not bound arbitrary predictor graphs or x86-64 programs.

Run from research/shortest_x86 using the original positional seed
directory plus its pinned 571320-byte packed.run, the signals and levels
cache, and all Calgary files. An optional cached picture2 stream is
digest checked. Without it the picture encoder runs first.

```sh
python3 frontier_cli.py joint-hidden OUT SEED CACHE CALGARY
python3 -m unittest positional.test_joint positional.test_search
lean -DwarningAsError=true positional/Joint.lean
python3 positional/monitor.py OUT/best.run CALGARY NEW_RECEIPT.json
```

[joint.json](joint.json)
includes per-stage timings. The warm search used 405.146585 CPU seconds.
Cached reconstruction compared all 3141622 bytes and used 149.672720 CPU
seconds. Including orchestration this took 554.864800 CPU seconds,
687.864021 wall seconds and 314812 KiB peak single-process RSS.
The initial setup attempt produced the picture stream then stopped
because the interval checker lacked its side file. That attempt was
unmetered. Historical seed and trace creation, development, proof checking
and regression tests are outside these times. The first standalone run
received signal 9 with no output after 272.865147 user and 6.789161
system seconds. The standalone and search jobs overlapped.

Two further attempts received signal 9 with zero output after 97.772080
user plus 4.748469 system seconds and 82.451780 user plus 3.583468
system seconds respectively. The three attempts consumed 468.210105
CPU seconds in total. Including the warm benchmark this is 1023.074905
CPU seconds. None of these interruptions verifies native reconstruction.

A fourth standalone attempt also received signal 9. All four [attempts](joint_attempts.json) used 705.163901 CPU seconds, bringing the measured total to 1260.028701. These attempts preceded the successful isolated replay below.

## Standalone verification passed

The [isolated job](https://github.com/greyphilosophy/MinArc/actions/runs/52917380774/job/163829071597)
verified the exact ELF digest before launch. It ran with empty environment,
closed input and no cached forecasts in the candidate directory. The
[receipt](joint_verified.json) binds the successful output to all fourteen
manifest hashes, the concatenation digest and the measured winner.
The one-off workflow was removed before merge. The local monitor compares
actual file contents and requires Linux /proc and a fresh receipt path.

The two additional local replays terminated with SIGKILL. In the
[first](joint_kill.json), at 648.86 seconds the host had 1136684 KiB
available and 77 OOM kills. At 649.27 seconds the count was 78 and
available memory had risen by 685712 KiB. Peak child RSS was 660120 KiB.
The [second](joint_kill2.json) saw two more OOM kills over 50.25 seconds.
The arrays record seconds, available KiB and host OOM kill count.
There was no swap. This strongly suggests memory pressure. The counters
are host-wide and kernel victim logs were inaccessible, so they cannot
attribute each historical signal to a specific cause.

| Measured stage | CPU seconds |
|---|---:|
| Search and cached replay | 554.864800 |
| First four interrupted children | 705.163901 |
| Two monitored interrupted children | 647.995567 |
| Successful standalone child | 183.397941 |
| Three measured verification wrappers | 2.925862 |
| Total measured | 2094.348071 |

The successful run took 183.412067 wall seconds with peak RSS 758168 KiB.
The total excludes unmetered setup and historical preprocessing as noted
above, earlier wrapper overhead, CI provisioning and unrelated tests.
The proof is local to the priced menu. Other main-branch searches have
reported smaller files.
