import proofs.ImageRefinement

/-! PR 57 added an automatic selection stage while these models were being
    evaluated. It retained all 54 measured wires. These fees describe that
    revision of the command line and the default automatic encoder. -/

namespace ImageRefinement
set_option maxHeartbeats 6000000
set_option maxRecDepth 20000

def cliGrowth : Nat := 34889 - 33412
def automaticSources : Nat := 53 + 3213 + 5893 + 13815 + 4304 + 2639 + 4934 + 1319
def withCLI (fee : Nat) := fee + cliGrowth
def withSelection (fee : Nat) := withCLI fee + automaticSources

theorem routed_reader :
    deploymentCost combinedRows (withCLI 188285) (withCLI 200573) = 2381060 :=
  by decide

theorem routed_reader_minimum :
    deployed combinedRows (withCLI 188285) (withCLI 200573) 2381060 ∧
    ∀ n, deployed combinedRows (withCLI 188285) (withCLI 200573) n → 2381060 ≤ n := by
  rw [← routed_reader]
  exact deployment_minimum _ combined_valid _ _

theorem routed_install :
    deploymentCost combinedRows (withSelection 799020) (withSelection 852268) = 3048353 :=
  by decide

theorem routed_install_minimum :
    deployed combinedRows (withSelection 799020) (withSelection 852268) 3048353 ∧
    ∀ n, deployed combinedRows (withSelection 799020) (withSelection 852268) n → 3048353 ≤ n := by
  rw [← routed_install]
  exact deployment_minimum _ combined_valid _ _

end ImageRefinement
