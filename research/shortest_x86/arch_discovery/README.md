# Recurrent architecture discovery on x86-64

The optimizer synthesizes variants of the 32-neighbor retrieval reader.
It changes the recurrent state, its connections to the word learner and
the retention coefficient used in each group of coordinates. It starts
online weights at zero. Each candidate trains on the decoded prefix.
There are no forecast files or serialized trained weights in the ELF.

## Reproduce

From the repository root with Lean 4.19.0 on PATH, run

```sh
python3 -m optimization.x86 proof-search arch-discovery plan
python3 -m optimization.x86 proof-search arch-discovery audit
python3 -m unittest research.shortest_x86.arch_discovery.test_search
```

For a private full reconstruction, use a fresh directory, the 14 originals
in research/calgary.sha256, the 569,173-byte retrieval control and the
pinned 576,719,872-byte causal SIGNALS file. Use the existing x86-64 build
environment with GCC 14.2. Store the outputs locally.

```sh
python3 -m optimization.x86 proof-search arch-discovery bench OUT CALGARY CONTROL SIGNALS --jobs 2
```

The command writes results.json and ArchitecturePrices.lean under OUT.
The plan command checks the menu without private data. The audit command
checks the committed measurements, source digests, native receipts and
generated Lean certificate. It does not rerun native training.

## Search space

* Use 64, 128 or 256 recurrent coordinates in the byte predictor and in
  the depth-32 retrieval vectors. The mixer and readout remain shared.
* Divide the coordinates into one, two or four equal contiguous banks.
  Group adjacent banks with identical retention. The distinct coefficient
  vectors, in sixteenths, are [12], [12,14] and [12,14,10,15].
  The coefficient multiplies the previous state before adding the usual
  noise and learned context rows and applying the squash function.
* Let the 64-coordinate word learner read the first slice or the ordered
  mean of corresponding coordinates from every slice. This changes its
  inputs and hence its online updates. There is no extra gradient path
  from the word learner back into the recurrent embeddings.
* Generate column and row layouts, each with prefix keys 0 and 87.

The 36 descriptions reduce to 15 distinct programs before training.
ArchitectureDiscovery.lean proves the coordinate index identity behind
bank fusion, equality of the lowered retention terms, and the word input
index bounds. A single-slice mean is emitted as identity. No reductions
are reordered. These groups do not have independent readouts or attention
heads. Network.lean supplies the term language for retention numerators.
The float operations and code generator remain native evidence.

ArchitecturePrices.lean covers the 60 measured ELFs and lifts the minimum
to all 144 nominal architecture/layout pairs through lowering. The main
length comes from a complete arithmetic encode and readback. Each ELF is
measured and its packed image checked. The search does not eliminate a
width using estimated entropy, a partial trace or a training-time limit.

## Full Calgary results

Each row gives the smallest complete executable for the indicated width
and connection, in bytes. Measurements use the same 18,022,496 decisions,
including 8,064 implied bits. This is an in-sample search.

| Width | Word input | One rate | Two rates | Four rates |
| ---: | --- | ---: | ---: | ---: |
| 64 | First slice | 569173 | 569193 | 569228 |
| 128 | First slice | 569160 | 569250 | 569147 |
| 128 | Mean | 569218 | 569150 | 569167 |
| 256 | First slice | 569142 | 569158 | **569117** |
| 256 | Mean | 569241 | 569224 | 569256 |

The winning column layout uses key 87. The same predictor with key 0
costs one byte more. Four rates lose 55 bytes at width 64 and save 25
at width 256 relative to one rate. Screening only at the smallest width
would have discarded the best combination.

| Component | Control | Winner | Change |
| --- | ---: | ---: | ---: |
| Terminated main stream | 493023 | 492931 | −92 |
| Packed reader and prefix | 14781 | 14817 | +36 |
| Other fixed costs | 61369 | 61369 | 0 |
| **Whole ELF** | **569173** | **569117** | **−56** |

The fixed charge follows the established linker accounting, with 37,467
remaining geo bytes, 4,573 side bytes, 18,249 stored raster bytes and
1,080 other fixed bytes. The prefix already includes 4,800 geo bytes.
All model choices are compiled into the measured reader. No separate
selector is needed. The first coding group's ideal charge fell about
104.33 bytes and the second rose about 12.99. The reported savings use
actual termination and packaging.

## Recovery and resource accounting

Both the winner and control ran in empty working directories with empty
environments and closed standard input. The verifier compared stdout
byte-for-byte with all 14 originals in manifest order, 3,141,622 bytes.
Each process exited zero with empty stderr. The SHA-256 of the new ELF is
`3d4033534b28c58674a55b42152df40c1282e5bbdc8d573438f690c0b6d38849`.

| Stage | CPU seconds |
| --- | ---: |
| Compiling and training 15 online predictors | 11607.48 |
| Arithmetic readback, linking and repacking | 573.83 |
| Standalone winner | 1489.49 |
| Standalone control | 2651.92 |

The recorded search used 12,181.32 CPU seconds in total, before native
verification. It reused SIGNALS, the seed's geo and side data, and the
repository build tools. Totals exclude historical input preparation,
preliminary smoke tests, Lean and orchestration. Training ran in two
parallel batches while the proofs were being developed. The checked
plan was matched against those jobs before pricing. The integrated bench
checks it before launching any jobs. The control replay overlapped
training and the winner ran afterward. Wall times (4,496.12 seconds for
the control and 1,508.14 for the winner) are unsuitable for speed ranking.
The native verifier reported child peak RSS of 798,620 and 887,972 KiB,
respectively. No private inputs, forecast streams or executables are tracked.
