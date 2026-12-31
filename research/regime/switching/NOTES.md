# Switching between adaptation rules

From this directory run python3 verify.py PACKET_DIRECTORY with a C++17 compiler and OpenMP headers installed. The verification compiles unpack.cpp in a temporary directory, reconstructs both corpora from just the two packets and compares SHA-256 against the earlier corpus records. The decoder uses the shared Bank implementation. Use the same compiler floating-point settings for replay.

| Corpus | Best individual | Mixture | Saved | Reference |
|---|---:|---:|---:|---:|
| Calgary | 1,301,985 | 1,279,244 | 22,741 | 1,304,566 |
| Canterbury | 947,296 | 938,981 | 8,315 | 977,863 |

The probabilities are averaged with initially equal weights. Every recovered bit reweights each model by the probability it assigned to that bit. After a byte each model updates its own alarm state and one part in 4,096 of the mixture weight is redistributed uniformly. No sequence of model choices is transmitted. The fixed share was chosen before running either packet. Each packet includes 4 length bytes, a format tag, one share exponent and three 21-byte policy descriptions. This is an installed-reader experiment with roughly three times the predictor state. Calgary was used to fit policies and Canterbury had already been examined. The arithmetic baseline here is much larger than MinArc General.

To regenerate the packets from raw inputs, run from lab/post with paths to the two concatenated corpora.

```sh
g++ -O3 -std=c++17 -ffp-contract=off blend.cpp -o blend
./blend "$CALGARY" 12 Calgary.mix
./blend "$CANTERBURY" 12 Canterbury.mix
```

The packet builds including decode checks used 16.4559 and 8.4956 CPU seconds. Additional standalone decodes used 3.68749 and 5.57969 seconds. Prior training and comparison costs are recorded separately in the regime receipts. Timing excludes compilation.

## Independent x86-64 screens

The following tests use pinned intermediate traces from the earlier x86 experiment. These large traces and external packaging environments are not included. Key inputs are listed in hashes.txt. No change to the default codec or claim of a new executable record follows from a smaller stream.

* mixer.cpp replays the additive and subtractive gates on 18,022,496 decisions. Actions 0, 1 and 2 double the update rate for 256 bytes, quarter global weights, and quarter all weights respectively. The six trials used 139.986 CPU seconds. The additive detector triggered only once. The best stream saved 14 bytes before decoder costs.
* momentum.cpp applies a causal correction from observed minus expected mistakes with optional exponential forgetting. Its 27 trials used 76.52 CPU seconds. The best stream saved two bytes before decoder costs.
* rates.cpp mixes the original, double and half learning rates using fixed share per bit. The best tested share was 1/1,024. The 497,026-byte control dropped to 496,919. A separate implementation in three.h reproduced the same stream. After skipping 8,064 implied bits of obj2, the stream was 496,651 bytes versus 496,757 for the control. The linked reader cost 180 extra packed bytes, for a net loss of 74 bytes against the same 1,102-byte loader. The complete experimental build measured 571,700 bytes. The loader handoff was checked, and the captured stream was decoded and checked bit by bit. No fresh full executable decode was performed. Timing for trace generation, interval replay, and linking is recorded in rates.log, emit.log and linked.json. The map step was not separately timed.
* single.cpp tests simpler one-bank rates. The rows in single.log contain the candidate number, cumulative stream offsets by file, total before implied bits, CPU seconds for the mixer pass and stream size after implied bits. Each mapped stream was decoded against all decisions. Mapping time is excluded. The sequence tests control, half, double, double for files 10 and above, half for files 10 and above, half below 10, double below 10, 1.25 and 0.75.

Switching.lean checks the exact rational fixed-share normalizer after clearing denominators, its lower bound, and the measured packet arithmetic. It makes no equivalence claim about floating-point execution. Run lean -DwarningAsError=true Switching.lean. The additional verification with verify.py is logged in verified.log.

## Replaying the stream screens

From a scratch copy of this directory under lab/post, supply forecast and wrap as listed in hashes.txt. Set SIGNALS and LEVELS to the corresponding input files. Use g++ -std=c++17 -O3 -ffp-contract=off -I.. -I../../old -I/path/to/MinArc/research/regime/switching for each .cpp below and name the binary after the source. Add -DJUMPS for map.cpp. The map tool overwrites mapstream in the current working directory.

```sh
./momentum <plan
for action in 0 1 2; do
  for rule in 1 2; do
    printf "mix-$rule-$action 0 0 2%s\n" "$(printf ' 1%.0s' {1..33})" | ./mixer "$SIGNALS" "$LEVELS" 18022496 "$rule" "$action"
  done
done
./rates "$SIGNALS" "$LEVELS"
./emit "$SIGNALS" "$LEVELS" >combo.tape
cmp combined-control rates-10
./map <combo.tape
for i in {0..8}; do
  ./single "$SIGNALS" "$LEVELS" "$i" >trial.tape
  ./map <trial.tape
done
```

The optional link.py also needs the original sibling experiment checkout at ../../old, the matching combo/reader build, the three-rate mapstream and /tmp/risk/b0. Keep the input checkouts separate from regenerated files. The portable packet verification does not require these inputs.

## Single-mixer result

Candidate 3 changes the gradient step of the existing mixer only for file indices 10 and 11, the two object streams. In the original decoder those are the only streams reaching the mixer with fnu at least 10. This uses a decoder-visible file index. It needs no extra selector. The rule came from a screen on the same Calgary data, so no separate generalization claim is made.

| Component | Prior | New |
|---|---:|---:|
| Main | 496,757 | 496,660 |
| Packed prefix | 13,138 | 13,154 |
| Side | 4,573 | 4,573 |
| Geo | 37,781 | 37,781 |
| Picture | 18,275 | 18,275 |
| Loader minus omitted zeros | 1,094 | 1,094 |
| Complete | 571,618 | 571,537 |

All 30 loader variants passed the handoff check. The chosen executable is run3/best.run. A new forecast tape was produced from the same upstream signals and PPM levels with the changed learning rate. The cached reader reconstructed the exact Calgary concatenation. Native end-to-end decoding of the packaged executable has not been verified. The integer minimum is bounded by the 30 measured loader variants of this reader. The other policies were screened by stream bytes. They were not all packaged.

To repeat this checkpoint with the external input workspace, save the mapped stream of candidate 3 as main-3. Run python3 link_single.py 3 with the sibling Python dependencies available. Run ./single "$SIGNALS" "$LEVELS" 3 >run3/forecast and python3 replay.py. For compact3.py give the matching integer_constraints checkpoint directory, run3/pack/packed and run3/best.run as arguments. The packed input offset changed by 16 bytes and the compact script checks the new loader and inner digests. Run in a fresh output directory, moving the tracked run3 receipts aside first. The original receipts are included for comparison.

## Repository checks

From the switching directory run python3 check_receipts.py and optionally pass the saved executable path to check its digest. Run python3 -m unittest test_packets to compile the mixture and round-trip a small input without external traces. The policies folder holds the three Calgary selections recorded by the parent study. Large packets, executable images and sibling x86 inputs are external to Git. For optional stream screens compile directly from this source tree using the sibling checkpoint include paths and run the binaries in the scratch directory with a copy of policies. Keep the relative path to dynamics_interval.h intact. The sibling headers adaptive_expert.h, fork_fields.h and fork_jump.h are required for the corresponding screens.
