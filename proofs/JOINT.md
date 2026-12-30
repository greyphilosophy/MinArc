# Existence and strict improvement with shared descriptions

[Joint.lean](Joint.lean) separates two questions. Does a minimum exist? Can sharing actually reduce the description length? The first holds for every pair in the model. The second depends on the data.

## An exact two-output experiment

Fix the V1 interpreter, the ordered pair format and the outer program boundary. A wire contains the byte length of the first output followed by a V1 program for the concatenation. Every leading 255 adds 255 to the cut. The first smaller byte ends the count and contributes its value. An unfinished header or a cut past the decoded data fails.

Write L for the V1 minimum and H for the byte cost of the cut. The exact joint minimum is

    H(length(x)) + L(x ++ y)

The proof checks that parsing a header reverses writing it and that every accepted header has this canonical form. Any successful body therefore costs at least L(x ++ y). The existing V1 solver attains this bound. See `body_bound`, `pair_price` and `bestPair_spec`.

The `break_even` theorem gives a necessary and sufficient condition for a strict win over separate descriptions. The expression above must be strictly below L(x) + L(y). The separate programs are given their boundaries for free. The shared description pays for its internal split.

For two copies of [1, 2, 3], the seven bytes `[3,4,3,9,2,3,1]` suffice. The first 3 is the split. The remaining instructions construct three ones, take prefix sums, duplicate the result and concatenate. Each independent V1 minimum is four bytes. The theorem `sharing_wins` extends this to two copies of the first n successive multiples of any nonzero byte modulo 256 for n from 3 through 254. Seven is an upper bound on the joint optimum in this example. A smaller joint description would also satisfy the theorem.

The nonempty pair [1] and [2, 7] costs five bytes either way. No strict improvement exists in this format. These results concern V1 descriptions and the experimental pair decoder. They do not change the archive CLI.

## Arbitrary finite sets of outputs

For each output, supply a finite menu of interchangeable encodings. Each choice carries a local cost and all required setup IDs, including transitive dependencies. The fee table has one entry per unique setup. The cost function scans each entry once and charges it if any chosen encoding uses it. Include references, residuals and any local framing in the local cost.

`complete` proves that enumeration covers exactly one choice per output. `select_optimal` proves that, given a valid baseline, selection returns an allowed plan with cost at most that of every allowed competitor. Out-of-range IDs are filtered. The baseline wins ties. `joint_exists` requires only that at least one plan is allowed. The result does not require the cost of shared definitions to be split among uses.

[Tests](JointTests.lean) include two sites with local cost 6 each or local cost 3 plus one shared setup costing 5. Either switch alone costs 14 versus 12 originally. Switching both costs 11. Lean verifies that no allowed plan costs less.

For the menu theorem, the supplier must establish semantic interchangeability, complete dependencies, and valid additive costs. The reference algorithm enumerates the Cartesian product. It proves existence and optimality without claiming efficient search. The pair proof separately verifies actual V1 reconstruction and serialized length.

Run `bash proofs/check-v1.sh` with Lean 4.19.0 from the repository root.
