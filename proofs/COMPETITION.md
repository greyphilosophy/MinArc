# What would it take to reach 88 million bytes?

[Recorded.lean](Recorded.lean) checks the 15 recorded enwik9 regions with all four payload columns, including the control. Each region may use any column for free. Even granting free model storage, decoding software, switching and framing, the smallest sum is **155,030,140 bytes**. A matching selection attains that sum in the relaxed model. It need not be a decodable archive.

At a target of 88,000,000 bytes and overhead H, the payload must improve on this relaxed optimum by at least **67,030,140 + H** bytes. The earlier three-tree experiment includes fees and answers a different question.

The result applies to the fixed measurements and their additive combinations. Retraining, changing predictor state across boundaries or coding errors jointly can change these costs. The theorem says nothing about the best possible arithmetic coder for new probabilities. The target is a project goal.

## Applying the proofs

[Competition.lean](Competition.lean) gives five tests.

1. **Floor.** A lower bound with free setup holds after including any nonnegative overhead. A feasible selection at that bound establishes tightness.
2. **Efficiency.** A change wins exactly when the signed reduction in residual bytes exceeds the signed increase in all other costs. V1 can move corrections into instructions without reducing total cost.
3. **Complementarity.** For independent sites sharing setups, the sum of the two standalone losses must be strictly smaller than the fee overlap. Repeated references count once per setup entry. For interacting predictors, compare four measured totals on identical data with all overhead included. The interaction theorem isolates the extra joint saving needed to overcome both losses.
4. **Representation.** Covered means that a menu plan can match a given payload cost within a stated allowance. To transfer the floor to a new predictor family, supply a proof of that comparison for every member on the same task. This is a cost comparison. It does not establish semantic equivalence or a compiler for another compressor.
5. **Correction.** Fix an equal-length prediction available to both sides. The unique XOR difference must be recovered exactly. A V1 correction meets a budget precisely when its minimum program length plus the prediction and framing fee fits. For two predictions the pair theorem includes the split header. Charge any extra mode or selector bits separately.

For example, predictions [0,0,0] and [7,7,7] for targets [1,2,3] and [6,5,4] share error [1,2,3]. Seven bytes suffice jointly. More generally, repeated modular progressions of 3 through 254 terms with a nonzero step beat the two independent V1 minima. This concerns the correction streams with the predictions fixed.

Run `bash proofs/check-v1.sh`. CI [generates the input](../optimization/competition.py) from the [region ledger](../evidence/historical-regions.csv). Lean checks each row bound, witness membership, total, and the one-byte boundary. Measurement, CSV extraction and mapping costs to valid interchangeable encodings remain external assumptions. [Tests](CompetitionTests.lean) include length mismatches, duplicate IDs, ties and a damaged split header.
