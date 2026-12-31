# Output-driven x86-64 search

See [independent arithmetic synthesis](PREDICTION.md) for the 702,488-byte
Calgary reader and the 21-program comparison.

These commands are opt-in. Run from the repository root on Linux x86-64
with Python 3.11+, GNU C++17, binutils and Lean 4.19. Use fresh output
directories. A target file needs no prior compressor. A directory selects
Calgary in the order and with the digests in research/calgary.sha256.

```sh
python3 -m optimization.x86 output-search /path/to/file out
python3 -m optimization.x86 output-mutate /path/to/file mutated
python3 -m optimization.x86 output-search /path/to/calgary base --control /path/to/571314.run
python3 -m optimization.x86 output-mutate /path/to/calgary sweep
d=research/shortest_x86/output_search
python3 "$d/audit.py" /path/to/calgary base/result.json sweep/mutations.json /path/to/571314.run
python3 "$d/test_output.py"
lean -DwarningAsError=true "$d/Search.lean"
python3 "$d/certificate.py"
```

The control is optional and must have SHA-256
`6276048f2113d68554a544f7d98c96d5dbeac514644613365d21c3c12b74896f`.
If interrupted after selection, use
`python3 "$d/replay.py" /path/to/calgary base /path/to/571314.run`.
The reader and linker are trusted. The commands execute generated native
code. The standalone readers write binary data to standard output. The
certificate command only reads the published ledgers and Lean source.

## Search contract

1. Starting with the empty output, synthesize a straight-line program
   of literals, byte-affine runs (including constant runs) and calls to
   earlier output ranges. Overlap is legal. Each recovered prefix is a
   possible machine state. The full output buffer and its cursor suffice
   because every instruction initializes its own working registers.
2. For each position retain only the last prior four-byte hash slot,
   checking every byte before admitting a copy. A collision can lose a
   useful match. Suffix costs run backward. Prefix costs run forward and
   meet them on every edge crossing the midpoint, including edges that
   skip it. The separate C++ oracle computes forward costs to the end.
3. Write L for the literal boundary and S for the copy boundary.
   Tags below L carry tag+1 literal bytes. Tags below S in the remaining
   range carry a start and step, emitting tag-L+3 bytes. The upper tags
   copy tag-S+4 bytes using a little-endian 24-bit distance. Compact mode
   uses 15 low bits plus a continuation flag and optional high byte.
   Distances at least 2^23 are excluded in compact mode. Input length
   must be in [1, 2^24). All reader code and packet bytes are linked and
   charged. The assembly assumes the encoder produced a valid packet.
4. Four initial feature subsets use L=128 and S=192. Separately, 16
   seeded proposals change a boundary or distance mode, reparse the
   target, specialize the reader and reprice the entire program. The
   Metropolis acceptance rule allows uphill steps. Repeated states are
   cached and the best image survives even if the walk moves away.
5. Add six Linux-specific layouts of the pinned checkpoint. Move complete
   startup instructions to the ignored offset and address fields of
   PT_GNU_STACK. Preserve stack permissions, memory size and alignment.
   For nonzero cuts a short jump rejoins the code. Check the forward
   register and stack facts against backward requirements at each cut.
   This models only the five startup instructions. The subsequent loader,
   address fixes and Linux behavior require native validation. Only the
   cheapest layout is replayed. Unreplayed larger images cannot undercut
   a successful winner. No claim is made about their validity.

## Scope of the certificate

Lean proves composition and reconstruction in the abstract semantics,
a suffix-sharing rule, retention under arbitrary proposals, lower bounds
from edge inequalities and finite price comparisons. The checked table
includes the ELF overhead. The oracle, compiler, kernel, hardware, native
comparisons and extracted prices are external evidence. The two shortest
path implementations certify packet size in their restricted edge graph.
The complete ELF comparison is over the emitted images. Linker padding
may depend on packet size. Unseen grammar configurations, different match
sources, alternate decoders and arbitrary machine programs remain open.
CPU time is reported separately from file size. There is no time cap
or claim of CPU optimality.

## Calgary measurements

| Program | Packet | Linked overhead | Total bytes |
|---|---:|---:|---:|
| Literals | 3,166,166 | 4,450 | 3,170,616 |
| Add affine runs | 2,742,972 | 4,468 | 2,747,440 |
| Add copies to literals | 1,751,717 | 4,483 | 1,756,200 |
| All three operations | 1,742,777 | 4,503 | 1,747,280 |
| Best mutation | 1,469,330 | 4,510 | 1,473,840 |

The winning independent program uses L=96, S=192 and compact distances.
It executes 74,339 literal operations, 5,601 affine runs and 364,378 copies.
Shorter distance codes produced the largest measured step. At L=112 and
S=208 that change alone saved 270,176 linked bytes. The walk accepted four
uphill moves. The experiment does not establish that uphill moves were
necessary. All 17 direct builds (16 distinct images) reproduced the
3,141,622-byte target. The forward oracle agreed on every packet size.

The smallest of the six additional layouts is 571,300 bytes. The startup
prefix occupies 14 bytes plus a two-byte bridge in existing header space.
The compressed stream and inner algorithm are unchanged. Running

```sh
python3 "$d/handoff.py" /path/to/571320.run /path/to/571314.run /path/to/calgary
```

compares all six actual native loader handoffs against the reference in
reference.json. All yielded the same 587,236-byte inner executable and
argument vector. The reference full decode was measured previously and is
excluded from this run's CPU totals. No benchmark inputs are committed.

The best independent program is still 902,540 bytes larger than the
relocated checkpoint. The important next experiment is to price copies
and arithmetic prediction in the same grammar. This run does not
rediscover the incumbent predictor or demonstrate global optimality.

## Cost ledger

The winning complete executable exited 0 and reproduced all 14 files
byte for byte. Its output SHA-256 was
`3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124`.
Peak replay RSS was 757,952 KiB.

| Phase | User s | System s | Wall s |
|---|---:|---:|---:|
| Initial search, assembly, linking and direct replays | 33.725 | 3.440 | 37.562 |
| Mutation including fresh builds and replays | 52.535 | 8.699 | 61.920 |
| Independent forward audit | 41.960 | 1.963 | 52.025 |
| Resumed full winner verification | 1016.411 | 8.069 | 1040.574 |
| Additional native handoff comparisons | 18.454 | 5.530 | 24.763 |

The first four phases cost 1,166.801 CPU seconds. With the extra
handoff check the total was 1,190.786 CPU seconds. The native portion
of winner verification used 1,024.008 CPU seconds. These are summed
phase measurements, excluding generation of the inherited checkpoint,
development, Lean compilation, tests, JSON serialization after sampling
and failed attempts. Peak resident memory is a per-process maximum.

Additional work outside that successful pipeline included 19.916 CPU
seconds for a second direct build with identical hashes and three
SIGKILL interruptions before native output. Two interrupted decodes
consumed 391.466 and 789.456 measured CPU seconds including recorded
wrapper work where available. The other interrupted decode lost its
process meter. Total session CPU is therefore unknown. No time from a
failed attempt was counted as a completed decode.
