# Conditional residual search on full Calgary

The ten linked Linux x86-64 programs in receipt.json start from the 571,335-byte hard refit identified by optimizer.BASE. The 571,332-byte winner changes only four reader literals. Moving a factor of four from column gains to row gains leaves every checked update and the main stream unchanged. The packed reader shrinks by three bytes.

| variant | packed prefix | main | file |
|---|---:|---:|---:|
| refit |13211|496410|571335|
| tail +1/8 below 128 |13246|496400|571360|
| tail +1/16 below 256 |13244|496404|571362|
| tail -1 on 1..4 |13237|496404|571355|
| prefix actions |13496|496284|571494|
| actions and +1/8 |13543|496274|571531|
| row ×1/2 |13211|496410|571335|
| row ×2 |13209|496410|571333|
| row ×1/4 |13212|496410|571336|
| row ×4 |13208|496410|571332|

Each file also includes 1089 loader bytes, 37781 geo bytes, 4573 line-break bytes and 18275 picture bytes, less four implicit trailing zeros. The packed prefix includes the decoder, constants, model and first 4800 geo bytes. Layout search prices 30 alternatives and then reuses the context-rank optimizer (85 digits and 28 code bytes). These bytes are already included. The final two loader handoffs for each row were checked against that row's inner ELF digest.

## What was tested

1. Decompose the cached 18,022,496 decisions after checking 8,064 existing obj2 omissions. Measure conditional bit loss by file and causal byte prefix. Pure cells cover 526,797 remaining decisions with only 125.332 bytes of ideal loss.
2. Minimize the projected address preserving the three actions (force zero, force one, read). All 12 coordinates are necessary. Each singleton XOR witness changes the required action. That forces 1024 bytes for a dense two-bit table before packing. This bound applies only to raw-coordinate projection and this particular action map.
3. Screen 41 feature partitions and folded-tail correction rules, then replay six full arithmetic streams with the integer coder and reader. The actions save 126 stream bytes but cost 285 packed bytes. The best correction by payload saves ten bytes and costs 35.
4. Jointly price reader and stream. Test five reciprocal dyadic scalings including identity. Recompute the complete tape from cached signals and PPM levels and check each rounded update product for every scale and gain combination.
5. Conditional.lean gives the state, projection, arithmetic and cost lemmas, including conditional pruning given a valid floor. Measured.lean proves attainment and minimality over the ten recorded pairs. The Python checks bind the prices and witnesses to the receipt. Neither feature scores nor the dense table floor eliminate other packed representations. This is a finite measured minimum. Lean does not verify the compiler, ELF semantics, floating point or input measurements.

## Check and reproduce

From research/shortest_x86 run these commands.

    python3 frontier_cli.py conditional
    python3 conditional/test_receipt.py
    lean -DwarningAsError=true conditional/Conditional.lean
    lean -DwarningAsError=true conditional/Measured.lean
    python3 frontier_cli.py conditional /path/to/winner --calgary /path/to/Calgary

The final command requires the digest-pinned executable with execute permission on Linux x86-64. It can also take a build directory instead of the single file to check all ten binaries. Use the concatenation in calgary.sha256 order. No traces are needed by the selected executable.

For the heavier research path, copy this directory to a fresh work directory and put the absolute research/shortest_x86 path on PYTHONPATH. Use Python 3.12, NumPy, iced-x86, GCC/G++ 14.2, binutils and the MinArc stream_attack build environment. Stage the external round-10 signals, PPM levels, hard-refit tape, four-byte wrap, side.hex (hex of the 4573-byte side stream) and b0/ original stream_attack decoder inputs (image, decoder.cpp, c, learned.inc, packet.S). Name the three large files signals, levels and tape. Run python3 pipeline.py there with assertions enabled. It checks pinned hashes and every rebuilt row. The caches and corpus are external. receipt.py regenerates the in-tree evidence from a completed build. cached_verify.py takes the pinned trace reader and concatenation for a separate control replay.

## Resource accounting

The benchmark stages listed in costs.json total 424.857 CPU seconds including screen, compilation, audit, ten builds, packaging, handoffs, fresh full cached replay, evidence checks and both Lean proofs. Their elapsed times sum to 850.122 seconds with overlap. Maximum recorded RSS was 1,067,788 KiB in the NumPy projection preparation. The cached reader alone took 60.634 CPU seconds and reproduced all 3,141,622 bytes and all 14 file hashes. The full-price menu was built in two batches (eight and two). The screen was timed on a repeat with matching outputs.

These are incremental costs from cached inputs. Earlier model fitting, cache production, unmetered exploration and CI are outside this figure. Drafts, duplicate pricing and a failed high-memory audit appear separately in the ledger where measured. The replacement streaming audit used 38,336 KiB. Do not infer standalone decode time from cached replay.

An independent run from staged caches reproduced all ten prices and digests, the selected executable, receipt and measured theorem. It took 375.831 CPU seconds (389.965 elapsed) plus 2.484 CPU seconds to regenerate the receipt and theorem. The per-stage breakdown in costs.json is nested within rebuild-all and should be counted only once.

During review we added a family-level relaxation. Combining the cheapest measured reader and cheapest stream separately gives floors of 571332 (refit), 571351 (corrections) and 571484 (tables). The optimizer uses these only for the recorded menu and recomputes them when prices change. It checks ties in original menu order. All rows were linked before applying this filter, so there is no claimed build-time saving.

Across both passes, repeats, reviewer checks and failed attempts, 2256.640 CPU seconds were metered before adding the independent native decode. Two draft scripts selected the wrong Python search module and failed after consuming 1071.914 CPU seconds combined. The published implementation imports context_rank explicitly and runs packaging in a separate process. Standalone measurements are reported in [PR 83](https://github.com/greyphilosophy/MinArc/pull/83).
