# Context-dependent x86-64 mask encoding

This ports the constraint and ranking method of [HutterHunting #148](https://github.com/greyphilosophy/HutterHunting/pull/148) to MinArc's Linux x86-64 loader. Its input is the digest-pinned 571,350-byte Calgary teacher experiment (twice). It operates on the actual mask bytes in the executable. No Hutter table, launcher side file or external dictionary ships with the result.

| Bytes | Reference | Selected |
| --- | ---: | ---: |
| Loader excluding digits | 994 | 1004 |
| Mask digits | 104 | 85 |
| Packed prefix including decoder | 13209 | 13209 |
| Main | 496418 | 496418 |
| Seismic | 37781 | 37781 |
| Side | 4573 | 4573 |
| Picture | 18275 | 18275 |
| Omitted zero suffix | −4 | −4 |
| Total | 571350 | 571341 |

The loader row includes the ELF headers, branch offsets, constants, and a single shared mask reader. A 28-byte loop replaces 18 bytes. All 32 masks share that loop. The arithmetic stream, packed prefix, side streams and the four implicit zeros are unchanged. No additional selector, register initialization, alignment or termination costs remain outside the file.

## Five parts of the search

1. Context sufficiency. For every one of the eight possible bit deletions, two observed source bytes collide after deletion. The witness is the byte listed under conflicts and that byte XOR the indicated bit. A stateless decoder cannot simply discard one fixed bit.
2. Symbolic inverse. The reader shifts a token right one bit, signed or unsigned. Its carry ends a mask. Invert this by doubling the value modulo 256 and appending the boundary bit. If the value lies outside the image, send a raw byte after an escape. One reserved adjacent pair names the two escape cases.
3. Equivalence. A literal and its escaped spelling write the same byte, take the same boundary branch and advance to the same logical continuation. File offsets are relocated for the selected length. Byte prices need not agree. The final program fixes all physical pointers before native replay.
4. Implicit counting and ranking. Each used seven-bit rank blocks one pair for a penalty-free escape. Count available ranks by subtraction and unrank by skipping occupied slots, starting at rank 32. For a given hole with d direct sites, there are 2^d direct/escape schedules before layout limits. The counts in prices.json are for abstract token streams. Only the shortest fit needs to be materialized.
5. Shared dependency minimization. The loop costs 28 once. Each of the 76 canonical digits needs one byte, including one for each empty mask. Signed decoding forces nine extra raw bytes. Unsigned forces 54. Any blocked hole or voluntary escape can only add bytes. There are 113 penalty-free signed holes. The chosen one emits an 85-byte stream and both cursor adjustments fit. Some longer alternatives would require wider instructions, so relaxing that restriction is a safe lower bound.

The 571341 minimum covers the unchanged control and these token schedules for the fixed 32 masks, fixed ordering, two shift modes, reserved pairs, canonical big-endian digits and fixed loop template. It does not claim a shortest possible ELF. Lean proves the inverse and context rules, shared price inequality and the measured lower bound for every reserved rank. Python checks the prices against the digit stream and the native run checks machine behavior. The Lean model trusts the input list, assembly prices and connection to the executable.

## Reproduce

Run from research/shortest_x86 with Lean 4.19 and Python 3.11+. The check requires no corpus or external solver. Full replay requires the pinned reference (see prices.json), sorted concatenation of the 14 Calgary files and a fresh work path.

```sh
lean -DwarningAsError=true context_rank/ContextRank.lean
python3 context_rank/check.py
python3 frontier_cli.py context-rank /path/to/Calgary /path/to/best.run /tmp/new-rank
```

The command restricts native execution to the known reference and selected digests and compares the entire captured stdout with the supplied hash-checked corpus. The result includes process CPU, wall time and peak child KiB. The child is run with an empty environment. inner.json records a separate comparison of the two actual Linux executable handoffs, including equal argv and no early output. Full native timing and verification are recorded in the pull request. Search and certificate processing are encoder costs only.
