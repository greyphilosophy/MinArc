# Calgary teacher experiment

The control is the 571,537-byte x86-64 candidate from MinArc PR 72. Its object streams double the learning rate. Its 496,660-byte arithmetic stream includes the obj2 omission rules. The full baseline package before the eight bytes of loader savings was rebuilt from the control tape. Its SHA-256 digest matches the prior receipt.

## Result

The full build is 571,350 bytes, saving 187 bytes. Reaching 570,999 would take another 351 bytes. The winning plan is named `twice`. It doubles the update on order zero in addition to the retained object-stream adjustment. It scales updates by 0.5 for rows in mask 15387 and by 1.5 for the others. An independent column mask 103617 uses the same two factors. Three small decisions replace the need to run three separate learner banks. The result changes only the residual mixer.

| Component | Previous | Selected |
|---|---:|---:|
| Main | 496,660 | 496,418 |
| Packed decoder and prefix | 13,154 | 13,209 |
| Side | 4,573 | 4,573 |
| Seismic | 37,781 | 37,781 |
| Picture | 18,275 | 18,275 |
| Loader less four omitted zeros | 1,094 | 1,094 |
| Total | 571,537 | 571,350 |

The adaptive teacher is a proposal mechanism. Its ideal gain over this control was only 8.27 bytes before the object omissions. The winner moved farther from the teacher in KL divergence. With 25% teacher and 75% observed loss, both sign masks happen to match the observed-only masks. In the row-only comparison the equal-weight and teacher-heavy variants were worse. The results establish a better Calgary program, without isolating a benefit from the soft labels. They do not establish rediscovery of the Parsons monitor.

## Linked comparisons

All rows use the same loader before compaction. The two compact totals above account for eight additional bytes removed from each loader layout.

| Trial | Stream | Packed prefix | Total |
|---|---:|---:|---:|
| twice | 496,418 | 13,209 | 571,358 |
| bothOrder | 496,441 | 13,207 | 571,379 |
| uneven | 496,502 | 13,194 | 571,427 |
| both | 496,539 | 13,190 | 571,460 |
| order | 496,630 | 13,154 | 571,515 |
| row | 496,630 | 13,154 | 571,515 |
| equal | 496,640 | 13,154 | 571,525 |
| wider | 496,602 | 13,199 | 571,532 |
| column | 496,647 | 13,164 | 571,542 |
| control | 496,660 | 13,154 | 571,545 |
| quiet | 496,655 | 13,161 | 571,547 |
| prefix | 496,668 | 13,161 | 571,560 |
| feature | 496,669 | 13,162 | 571,562 |
| sharper | 496,673 | 13,194 | 571,598 |
| teacher75 | 496,713 | 13,157 | 571,601 |
| pure | 496,847 | 13,159 | 571,737 |
| change | 497,753 | 13,155 | 572,639 |

## Training

Use the adaptive three-rate forecaster as the teacher. It sees the same x86 inputs as the student, unlike the separate order-one count experiment on raw bytes. It assigns half, normal and double learning rates to three copies of a residual mixer and redistributes 1/1,024 of the posterior mass uniformly per bit. The student has one bank of weights. The teacher is used offline, so the reader does not receive teacher parameters, state or choices.

The student baseline forecasts were checked bit by bit across 18,022,496 decisions. For each decision the forward pass stores the student probability and the local slope of the piecewise log-odds approximation. The reverse pass propagates the effect of changing one update on all subsequent decisions that touch those weights. It evaluates two losses, one against teacher probabilities and one against actual bits. Treat integer coding and rounding as a subsequent measurement. These gradients are local approximations. gradient_check.py independently checks the smooth logistic recurrence on a synthetic trajectory.

For normalized update e = rate * (bit - p), feature vector x and future adjoint g, the derivative with respect to a multiplicative step is e times the dot product of g with x, summed over active rows. The reverse recurrence also includes the derivative of the update through p. Input features, teacher predictions, context selection and decoded history are held fixed. The ranker requires the teacher and actual gradients to agree on the direction of each binary rule and orders them by geometric mean magnitude. Candidate magnitudes were selected for experiments. Row and feature masks use one quarter teacher and three quarters observed loss and reduce steps for positive derivatives. This mixing weight was a design choice.

## Tables

* profile.log gives file index, bit count, ideal teacher gain, teacher-to-student KL in byte units and the positive and negative parts of the ideal gain. It precedes obj2 omissions and arithmetic rounding. File indices 10 and 11 are the two object inputs.
* scores gives dimension, value, samples, teacher and actual gradient in bytes, then both sums of squared terms in natural units. rank.log lists the best tested split per dimension with matching signs. In fit.plan each rule gives dimension, threshold, equality flag, inversion flag and multiplier. Dimension 5 uses recent mistakes, 9 compares the just decoded bit and prior mistake flag, 14 uses the current prefix, 1 uses model order and 19 targets a feature. Decisions based on the just decoded bit affect only later predictions.
* masks.plan uses 20 for the row mask and 21 for the feature mask. The inversion field 1 assigns the complementary multiplier to the other group. Parameters are embedded as native code. The predictor receives no signal from the future.
* fit.log and masks.log give rule, main bytes, KL in byte units and trial CPU seconds. Each trial decodes the arithmetic stream and compares every bit, including 8,064 implied bits. The x86 link receipts record actual assembly and packed prefix costs. Each linked total uses the same unshortened 1,102-byte loader. Use the compact receipt for the final selected executable. Timing fields for builds include their packaging cost. They should not be added twice.

## Prior work and next experiment

[PR #65](https://github.com/greyphilosophy/MinArc/pull/65) differentiated through online updates for 272 mixer connections. [PR #74](https://github.com/greyphilosophy/MinArc/pull/74) already refit a transferred grouping at a new trajectory, checked four forward sensitivities against an independent reverse pass and priced the joint curvature step. Its 571,520-byte result used the 571,670-byte control. Those savings cannot be added to this result.

[PR #76](https://github.com/greyphilosophy/MinArc/pull/76) reports a 571,347-byte representation of this reader. [PR #78](https://github.com/greyphilosophy/MinArc/pull/78) reports 571,341 with context-ranked loader masks. Both start from this teacher image, so compare complete builds before combining the changes.

For the next refit use the actual trajectory of `twice`. Reuse the curvature machinery to tune the row, column and order-zero scales jointly. Account for the scale ambiguity between row and column products by fixing one normalization. Give the 8,064 implied decisions zero direct coding cost while retaining their state updates. Compare the same search with and without soft labels. Preserve the cheapest verified loader for the control and reprice every competing reader. Require a smaller complete ELF and a byte-exact standalone reconstruction before promoting a new result.

## Reproduction and scope

From this directory run the following checks. The optional ELF argument is the externally saved MinArc-Calgary-571350.run. The repository stores the search, proofs, receipts and digest, with no corpus or generated executable.

```sh
python3 audit.py
python3 -m unittest test_distill
python3 gradient_check.py
lean -DwarningAsError=true Measured.lean
```

To verify an external file run `python3 audit.py /path/to/MinArc-Calgary-571350.run`. The Lean proof checks arithmetic over measured integers. It does not prove machine-code semantics or global optimality.

To replay the search use a clean scratch directory at lab/distill, set SRC to this directory in the checkout, and copy the plan files into the scratch directory. The aligned inputs in inputs.txt and the external x86 checkpoint workspace from PR #72 are required. The sibling ../../old directory contains the stream_attack dependencies and fork headers. The fitted reader and payload reside under ../post/run3/reader. The raw corpus is ../raw. The packaging workspace is /tmp/risk/b0 and the integer checkpoint is /tmp/mininspect/research/shortest_x86. Keep the checkout and scratch workspace separate.

```sh
sha256sum -c "$SRC/inputs.txt"
for prog in adjoint stream profile; do
  g++ -std=c++17 -O3 -ffp-contract=off -march=native -I../../old "$SRC/$prog.cpp" -o "$prog"
done
./profile >profile.log
./adjoint >scores
python3 "$SRC/rank.py" >rank.log
python3 "$SRC/masks.py" >masks.plan
for group in control fit masks ablate steep; do
  ./stream <"$group.plan" >"$group.log"
  python3 "$SRC/link.py" "$group.plan"
done
python3 "$SRC/verify.py" twice
```

Use only the supplied plans in this experiment. The final block reader replays all five groups. Two initial full-memory runs were interrupted, and the missing trials were repeated with the block reader. Cached reconstruction uses the compiled expert to regenerate forecasts from pinned upstream signals. It then checks all Calgary bytes. The 30 layout handoffs compare the complete inner image. Native end-to-end decoding was not measured in this experiment.

## Recorded CPU seconds

The initial adjoint run used 169.3349 seconds. The 17 completed replay trials used 537.21178 seconds, excluding input setup. Building and packaging those readers used 224.685234 seconds. The row-only and final verification stages used 214.854152 and 106.734512 seconds respectively, including loader handoffs, regenerating predictions and cached replay. These are stage measurements. They exclude incomplete runs, earlier teacher capture, supporting setup and standalone native decompression.

Final executable SHA-256 is e9428e167754d4bf410501e739cb187721fa7e63b4ab526a5ff82f4e3a0e6faf. Cached reconstruction SHA-256 is 3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124 over 3,141,622 bytes. Both the candidate and regenerated probability tapes have SHA-256 c93140997ff5d35bca5f024c4f2d7783ad64289c9b0bf257b2b0b78c1508d58c.
