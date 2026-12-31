# Blind detector search and Calgary executable

Run these commands here. The unit tests include a synthetic distribution change, actual wire decoding and checks on the stored measurements. The separate strict command exits nonzero while either research goal remains unmet.

```sh
python3 -m unittest -v
lean -DwarningAsError=true Regime.lean
python3 test_regime.py
```

## What the search found

Only Calgary enters discover.cpp. The training program estimates the benefit of discounting counts in the next block, screens geometric smoothing scales with single, additive and subtractive states, and ranks a shortlist and refinements by sequential training loss. The grammar supplies smoothing, cooldowns and the discount action. It receives no alarm labels or reference coefficients. Each decision affects subsequent bytes only. The 64 rows include repeated trials.

The winner smooths byte loss with weight 1/3 and fires above 9.709906896433548 bits with 3,402 intervening bytes. This is a single average. Even selecting a signed pair would only be a first structural test. Full rediscovery would require matching behavior, including the reset after a trigger.

The evaluation-only monitor starts both states at 2, waits 4,096 bytes, uses rates 1/32 and 1/512, then triggers when the fast state exceeds the slow one by more than 1.85 bits. It copies fast to slow and restarts the wait. Both arms quarter stale counts on the same order-one bit predictor. Parsons also adapts neural learners in his system. No full compressor comparison follows from this control.

| Packet | No action | Reference | Learned | Savings vs reference |
|---|---:|---:|---:|---:|
| Calgary | 1,478,620 | 1,304,566 | 1,304,271 | 295 |
| Canterbury | 1,107,851 | 977,863 | 947,296 | 30,567 |

These sizes assume an installed common reader. Each includes four length bytes and a selector. The learned packet also pays 21 parameter bytes. Controls have fixed settings. The comparator decodes all arithmetic streams and wire.cpp separately serializes and reads the selected packet. Canterbury measures transfer with Calgary parameters frozen. It has been examined in prior experiments. CPU seconds were 34.3484 for training, 10.3659 for comparison and 7.25187 plus 5.47943 for wire checks.

```sh
for f in discover compare wire refine; do
  g++ -O3 -std=c++17 -ffp-contract=off "$f.cpp" -o "$f"
done
./discover "$CALGARY" >training 2>cost
./compare policy "$CALGARY" "$CANTERBURY" >compare.log 2>compare.cost
./wire policy "$CALGARY" Calgary.bin
./wire policy "$CANTERBURY" Canterbury.bin
# Separate exploratory fit of all shortlisted families
./refine "$CALGARY" training >refinement
./compare refined "$CALGARY" "$CANTERBURY"
```

On the pinned x86 predictor, screen.cpp instead doubled mixer learning rates for the next 256 bytes after alarms. All 18,022,496 interval decisions round-tripped. Control reproduced the original 497,026 bytes exactly. Reference cost 497,029 and learned cost 497,026 before implementation overhead. Neither was included.

## Executable evidence

| Variant | Complete bytes |
|---|---:|
| Width checkpoint | 571,740 |
| Fitted type widths | 571,700 |
| Object transform checkpoint | 571,670 |
| Both | 571,626 |
| Both with smaller loader | 571,618 |

The final file charges 1,098 loader bytes, 13,138 packed bytes, 496,757 main, 4,573 side, 37,781 geo and 18,275 picture bytes, less four trailing zero bytes supplied by the ELF mapping. All 30 actual loader handoffs produced the identical inner image. Cached forecast replay of the combined reader matched all 3,141,622 input bytes. A fresh standalone decode remains unverified. Lean verifies arithmetic over the measured set and lazy discounts. It does not establish global optimality or machine-code equivalence.

The optional x86 scripts are checkpoint experiments. They require external Calgary traces, the matching decoder workspace and sibling shortest_x86 modules. Keep the supplied hashes in results.json for validation. In the working directory use raw, widths (128 bytes), events, wrap, main, mapstream and forecast from the typeset and obj2 experiments. Set PYTHONPATH to include research and the checkpoint dependencies. Run with assertions enabled.

```sh
g++ -O3 -std=c++17 "$SRC/width.cpp" -o width
./width >width.log
python3 "$SRC/link_width.py" "$CHECKPOINT" "$BASE" . fitted
python3 "$SRC/combine.py" "$CHECKPOINT" "$BASE" . combo
python3 "$SRC/compact.py" "$INTEGER_CHECKPOINT" combo/pack/packed best.run >compact.json
```

The integer checkpoint is 93150b6d2db9e0272e777c40d039f25d0bc3bf57. Sibling module SHA-256 values follow.

```
7f878dd8838c321335d90b03000e7fed56233d42a6689c249d5d38dbe09976be  typeset.py
f7a76e695979fa45fd226c98da2e7c4c3bbc60b2f635600fbe55452edb402238  fork_search.py
478fe033bdefe5fd79e2aab4bb154c678fd970e09eed9d2c87d6f7bd77954940  stream_attack.py
6e7866b5347587ec74aea0fc1c7e2fcb67e13be77dbbbf0fab924cf612217ec0  adaptive_expert.h
```

## Wider search and timing of alarms

The second pass priced 12 variants of each of the first 24 candidates on Calgary. The unconstrained winner adds two averages. Restricting selection to fast minus slow gives a useful comparison, but cannot count as independent rediscovery. Neither learned detector copies the fast state to the slow state on an alarm.

| Rule | Calgary savings | Canterbury savings | Calgary matches | Canterbury matches |
|---|---:|---:|---:|---:|
| Original single | 295 | 30,567 | 82 / 233 | 18 / 76 |
| Additive winner | 2,581 | 4,219 | 35 / 233 | 11 / 76 |
| Best fast minus slow | 831 | 27,765 | 80 / 233 | 15 / 76 |

Savings are packet bytes against the same reference above. Each rule runs on its own evolving predictor. Matches pair each alarm at most once within 256 bytes either way. The denominator counts reference alarms. The stored arrays use tolerances 0, 32 and 256. Even equal counts can hide poor overlap.

Run python3 transfer.py to audit the stored records. To rebuild, run the primary experiment above with both wire outputs redirected into wire.log in corpus order (combine stdout and stderr). Then run the following in the same directory with SRC pointing to research/regime and absolute corpus paths.

```sh
g++ -O3 -std=c++17 -ffp-contract=off "$SRC/overlap.cpp" -o overlap
./overlap --test
./refine "$CALGARY" training >refinement 2>refinement.cost
python3 "$SRC/transfer.py" --select refinement
for r in refined signedrule; do
  log=${r%rule}
  ./compare "$r" "$CALGARY" "$CANTERBURY" >"$log.log" 2>"$log.cost"
  ./wire "$r" "$CALGARY" "$r-Calgary.bin" >"$r.wire" 2>&1
  ./wire "$r" "$CANTERBURY" "$r-Canterbury.bin" >>"$r.wire" 2>&1
done
./overlap "$CALGARY" "$CANTERBURY" >overlap.log 2>overlap.cost
python3 "$SRC/transfer.py" . >repeated.json
```

The original 288 trials used 366.394 CPU seconds, the two additional comparisons 75.0572, the four additional wire checks 21.47654 and the timing comparison 8.10435. CPU measurements vary by run. These experiments change no default codec.
