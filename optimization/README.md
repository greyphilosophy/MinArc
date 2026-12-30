# Exact optimization with shared costs

The [x86 semantic optimizer](../research/shortest_x86/UNIFIED.md) is available through `python -m optimization.x86`.

Choose one alternative per site. Each alternative supplies its local cost and all required setup IDs, including transitive prerequisites. A setup costs its fee once across the plan. Use one unit throughout and include all framing, selectors and residual data. Use only alternatives that reconstruct the same target and whose interactions fit this additive model.

Run from the repository root with Python 3.10+ and the pinned Lean toolchain.

```sh
python3 -m optimization.optimizer optimization/sharing.json --method dp
bash optimization/verify.sh optimization/sharing.json --proof /tmp/Sharing.lean
bash proofs/check-v1.sh
```

In [sharing.json](sharing.json) each site costs 6 directly or 3 using setup 0. One use costs 8. Two cost 11 together, beating 12. Indices start at zero. The wrapper checks Lean before printing JSON. The plain Python command reports unchecked results. Use a fresh file for each proof.

| Technique | Guarantee and scope |
| --- | --- |
| dual | Allocate each fee among sites and sum the cheapest adjusted costs. Lean caps each debit at the unspent balance. A match with a feasible cost proves optimality. A gap leaves the optimum open. |
| closure | Each site needs a direct choice and at most one dependent alternative. A minimum cut selects profitable alternatives with their prerequisites. Flow supplies dual prices checked against the chosen plan. |
| dp | Reuse suffix solutions keyed by position and unpaid setups. The branch rule checks each retained alternative against its child bound. |
| Equivalence and dominance | DP and branch discard an option only if a retained option costs no more and uses a subset of its setups. Separately, simplify cancels V1 reverse pairs and scan/delta inverses. Lean proves contextual rewrite traces preserve execution and never increase length. |
| branch | Bound each suffix and stop when no improvement is possible. Lean checks the lower bound for every discarded subtree. |

Auto uses closure where applicable and branch elsewhere. Worst-case search remains exponential. Deep menus can exceed Python recursion limits. A triangle of three unit fees with one endpoint required per edge has optimum 2 and integer split bound at most 1.

[Optimize.lean](../proofs/Optimize.lean) verifies certificate rules. The emitted proof checks the original menu, feasibility, cost and lower bound. Only a tight certificate claims a minimum. Python, the mapping from measurements to menu entries, and the completeness of the supplied alternatives remain outside the proof. This research tool leaves the production encoder unchanged.

[History](history.py) replays published byte counts. The 15-region experiment allows arbitrary tree choices and charges each tree once plus a common 567 bytes. It omits any extra switching metadata, giving mixed plans a favorable comparison. The winner uses one tree and matches a recorded archive. The 36-file test chooses among separate complete archives per file. Neither test re-encodes the corpus. The existing round-trip workflow separately exercises the codec.

The approach builds on Rissanen's MDL principle, Bellman's dynamic programming, Picard's maximum closure formulation, Edmonds and Karp's flow algorithm, and Land and Doig's branch and bound. See [research credits](../RESEARCH.md).
