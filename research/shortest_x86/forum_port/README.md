# PR 144 features on the 4096-word followers model

Run from the root on x86-64 Linux with the same private seed, manifest directory
and teacher signals as [followers](../followers/README.md). GCC 14.2 and
binutils 2.44 were used. Keep the generated corpus-bearing files private.

```sh
python3 -m optimization.x86 forum-port NEW_DIRECTORY SEED CALGARY SIGNALS
python3 -m unittest research.shortest_x86.forum_port.test_port research.shortest_x86.followers.test_followers
lean -j1 -DwarningAsError=true research/shortest_x86/forum_port/Port.lean
```

Bit 0 projects the existing smoothed PPM mass through the four signed
contrasts from PR 144. The gated ring uses normalized floating-point state
and an online prefix readout added to the recurrent feature. Bit 1 averages
the existing neural readout with step 1/16 and keeps training the fast
weights. Bit 2 augments the dedicated raster model with a prior shape
continuation, a tile continuation and a rectified agreement feature.
It uses the width already available in this reader, with the existing
up-row and patch inputs. The direct model's pitch estimator is unnecessary.
These ports reuse the host model's learning rules and numeric representation.

The four main streams each cover 18,022,496 decisions. Raster coding
is independent, so each main stream can be linked against both raster
packets. We re-encoded the original raster and checked equality against
the seed, then checked the spatial inverse against all 513,216 source bytes.
The spatial packet grew by 96 bytes. All 16 layouts passed the inner
loader handoff comparison. Only the cheapest image is selected for
standalone replay. This is an in-sample comparison on the original
Calgary data. No default was changed.

|Mask|Main|Packed region of best layout|Raster including zero tail|Columns ELF|Rows ELF|Best excess|
|---:|---:|---:|---:|---:|---:|---:|
|0|493831|14432|18253|569632|569647|0|
|1|493838|14627|18253|569834|569841|202|
|2|493830|14472|18253|569671|569674|39|
|3|493838|14658|18253|569865|569871|233|
|4|493831|14619|18349|569915|569920|283|
|5|493838|14775|18349|570105|570078|446|
|6|493830|14627|18349|569960|569922|290|
|7|493838|14822|18349|570125|570146|493|

The packed region includes the first 4,800 GEO bytes. Add 37,467
remaining GEO bytes, 4,573 break bytes and 1,080 loader and metadata
bytes. Subtract the four raster zeros supplied by the loader mapping.
No sidecar is needed. [Prices](prices.json) retain image and forecast
hashes. The bounded [Lean certificate](Port.lean) proves coverage,
attainment and comparison given the measured prices, plus idealized
feature properties. It does not prove C++ semantics or global optimality.

## Measurement scope

The four base jobs ran concurrently and the spatial links ran sequentially.
The CLI runs the same jobs serially. The eight costs in prices.json alternate
base and spatial linking for each main mask 0 to 3. They include the seed
and input checks, GEO, compilation, inference, arithmetic encoding, packing,
link and handoff. The three [raster costs](raster.json) cover baseline,
spatial encoding and the spatial inverse. The encoder experiment discarded
an extra four diagnostic zeros from both buffers before linking. The CLI
only pads when fewer than four trailing zeros are present.

CPU is parent process time plus child user and system time. Search and
raster checks took 2,665.960 CPU seconds. The [interrupted control](interrupted.json)
used another 459.393 CPU seconds before signal 9. Wall times overlap.
The accounting excludes historical teacher and seed generation, development,
tests, proof checking and CI. Peak RSS is captured for native trials only.

The [isolated replay](native.json) of the rebuilt 569,632-byte winner
ran in an empty directory with an empty environment and stdin from
/dev/null. It returned zero with empty stderr and exactly 3,141,622
bytes matching the 14 manifest files in order. Peak child RSS was
778,072 KiB. Replay took 1,385.135 CPU seconds and 1,389.160 wall
seconds. Total metered CPU including the interrupted attempt was
4,510.488 seconds. The other 15 images have handoff checks only.
