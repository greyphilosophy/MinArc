-- Generated from results.json by mixed_runs.certificate.
namespace MixedRunPrices
theorem cost0_0 : 493602 + 42267 + 14474 + 849 + 18253 = 569445 := by decide
theorem cost0_1 : 493602 + 42267 + 14481 + 849 + 18253 = 569452 := by decide
theorem cost1_0 : 493755 + 42267 + 14719 + 849 + 18253 = 569843 := by decide
theorem cost1_1 : 493755 + 42267 + 14711 + 849 + 18253 = 569835 := by decide
theorem cost2_0 : 493754 + 42267 + 14717 + 849 + 18253 = 569840 := by decide
theorem cost2_1 : 493754 + 42267 + 14710 + 849 + 18253 = 569833 := by decide
theorem cost3_0 : 493751 + 42267 + 14702 + 849 + 18253 = 569822 := by decide
theorem cost3_1 : 493751 + 42267 + 14687 + 849 + 18253 = 569807 := by decide
theorem cost4_0 : 493751 + 42267 + 14713 + 849 + 18253 = 569833 := by decide
theorem cost4_1 : 493751 + 42267 + 14709 + 849 + 18253 = 569829 := by decide
theorem cost5_0 : 493552 + 42267 + 14476 + 849 + 18253 = 569397 := by decide
theorem cost5_1 : 493552 + 42267 + 14458 + 849 + 18253 = 569379 := by decide
theorem cost6_0 : 493706 + 42267 + 14751 + 849 + 18253 = 569826 := by decide
theorem cost6_1 : 493706 + 42267 + 14735 + 849 + 18253 = 569810 := by decide
theorem cost7_0 : 493706 + 42267 + 14749 + 849 + 18253 = 569824 := by decide
theorem cost7_1 : 493706 + 42267 + 14733 + 849 + 18253 = 569808 := by decide
theorem cost8_0 : 493703 + 42267 + 14720 + 849 + 18253 = 569792 := by decide
theorem cost8_1 : 493703 + 42267 + 14709 + 849 + 18253 = 569781 := by decide
theorem cost9_0 : 493703 + 42267 + 14724 + 849 + 18253 = 569796 := by decide
theorem cost9_1 : 493703 + 42267 + 14735 + 849 + 18253 = 569807 := by decide
def allBuilds : List Nat := [569445, 569452, 569843, 569835, 569840, 569833, 569822, 569807, 569833, 569829, 569397, 569379, 569826, 569810, 569824, 569808, 569792, 569781, 569796, 569807]
theorem allBuildsMinimum : 569379 ∈ allBuilds ∧
    allBuilds.all (fun n => 569379 ≤ n) = true := by decide
def mixed : List Nat := [569843, 569835, 569840, 569833, 569833, 569829, 569826, 569810, 569824, 569808, 569796, 569807]
theorem mixedMinimum : 569796 ∈ mixed ∧
    mixed.all (fun n => 569796 ≤ n) = true := by decide
def posterior : List Nat := [569445, 569452, 569843, 569835, 569840, 569833, 569822, 569807, 569833, 569829]
theorem posteriorMinimum : 569445 ∈ posterior ∧
    posterior.all (fun n => 569445 ≤ n) = true := by decide
def clocks : List Nat := [569397, 569379, 569826, 569810, 569824, 569808, 569792, 569781, 569796, 569807]
theorem clocksMinimum : 569379 ∈ clocks ∧
    clocks.all (fun n => 569379 ≤ n) = true := by decide
def posteriorMixed : List Nat := [569843, 569835, 569840, 569833, 569833, 569829]
theorem posteriorMixedMinimum : 569829 ∈ posteriorMixed ∧
    posteriorMixed.all (fun n => 569829 ≤ n) = true := by decide
def clocksMixed : List Nat := [569826, 569810, 569824, 569808, 569796, 569807]
theorem clocksMixedMinimum : 569796 ∈ clocksMixed ∧
    clocksMixed.all (fun n => 569796 ≤ n) = true := by decide
end MixedRunPrices
