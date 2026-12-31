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

### Guild Atlas recommendations

From the repository root, point MinArc at a trusted local SQLite Atlas and
supply a registry ID and one or more seeds in that registry.

```sh
python3 -m optimization.guild "$ATLAS_DB" "$REGISTRY" "$SEED"
python3 -m unittest optimization.test_guild
lean -DwarningAsError=true proofs/Guild.lean
```

Each JSON line compares the smallest mapped visit, the best option after
measured slow terminals, and the final recommendation after Blacksmith
refinements. The reader opens a read-only snapshot per seed. It expects
`runs.layers` to contain zlib-compressed JSON with a context and visit
layers. The mapped visit index identifies the original route. Slow routes
carry their path and codec. Fused Blacksmith prices already include tables
and framing. Optional numerical receipts in `numerical_models` must match
the registry, seed and root, attest exact recovery, and reconcile the chosen
packet with the outer header and numerical layout. Trial-only prices are
excluded. Older databases without that table still work.

The optimizer ranks one window at a time by recorded packet bytes with
installed decoders shared. Ties retain the earlier option. CPU metadata
is advisory. The reader does not run codecs or certify replay, enforce a
CPU limit, or price a standalone decoder. Overlapping windows must not be
summed as an archive estimate. No database, worker or archive is modified.
