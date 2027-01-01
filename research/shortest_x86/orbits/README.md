# Fixed-point Julia and Mandelbrot predictors

The control is the existing width-64, depth-32 fixed recall model. Each
variant runs on all 18,022,496 signal rows. No signal cache or model file
ships with the executable. A Q4 pair comes from the two low five-bit
fields of the decoded bit history, centered at 16. Iterate at most six
times with signed division toward zero, stopping outside radius two.
While the loop runs each coordinate has magnitude at most 32, so even
the products and doubled cross term fit comfortably in signed 32 bits.

* Feature adds the Julia real coordinate divided by 256 to the last
  hidden contribution, with constant (-12,2) in Q4 units.
* Partition starts at zero with the history pair as the constant.
  The update and prediction share an escape-time row (0 through 6).
* Residual replaces right child contributions with right minus left at
  strides 1, 2, 4 and 8. The final learner uses these contrasts.
* Weights seeds the 128 correction entries from Julia orbits of slot
  indices multiplied by 73. The weights then adapt normally.
* Joint applies the prior, feature, contrasts and routing in that order.

This tests self-similarity within one hidden vector. No image transform
or side residual stream is needed. The integer lifting lemma concerns
exact differences. Float contrasts need no inverse because the coder
transmits original outcomes. The Lean proofs cover the integer model
and finite prices. They do not prove the compiler, ELF or float model.

## Reproduction

Run from the repository root with Python 3.11+ on Linux x86-64.

```sh
python3 research/shortest_x86/frontier_cli.py orbits audit
python3 -m unittest research.shortest_x86.orbits.test_orbits
lean research/shortest_x86/orbits/Orbits.lean
lean research/shortest_x86/orbits/Prices.lean
python3 research/shortest_x86/frontier_cli.py orbits bench NEW_DIRECTORY SEED CALGARY SIGNALS
```

Use the same pinned 571,239-byte seed, 14 Calgary files and expanded
signal cache as recall-depth. Use build to rebuild the winner only or
native to also execute it in an empty directory, with empty environment
and closed input. Bench checks both reader orientations and both packing
keys per predictor. The minimum packed size provides a lower bound for
each measured family during selection. This saves no forecasting work
and does not exclude untested constants, depths or combinations.

## Complete Calgary prices

The packed charge includes the reader and first 4,800 geo bytes.
The remaining fixed charge is 37,467 geo + 4,573 side + 18,249 raster
+ 1,080 framing bytes. Each row reports its smallest complete layout.

| Predictor | Main | Packed | Total | Change |
| --- | ---: | ---: | ---: | ---: |
| Fixed recall | 493023 | 14781 | 569173 | 0 |
| Julia feature | 493028 | 14822 | 569219 | +46 |
| Mandelbrot partition | 493028 | 14811 | 569208 | +35 |
| Recursive differences | 493142 | 14814 | 569325 | +152 |
| Generated weights | 493023 | 14885 | 569277 | +104 |
| Joint | 493174 | 15011 | 569554 | +381 |

All 24 prices include the complete ELF. Only the winning ELF was
replayed end to end. It recovered all 3,141,622 bytes exactly in
1,671.749 seconds at 798,748 KiB peak child RSS. The five new pricing
runs used 2,976.192 CPU seconds, with 499.469 historical control CPU
seconds reused. Replay used 1,669.902 CPU seconds after an interrupted
attempt (signal 9, 134.809 CPU seconds), or 4,780.903 new measured CPU
seconds including pricing. This excludes shared input preparation,
an incomplete setup, development, proofs and CI. Runs overlapped.
