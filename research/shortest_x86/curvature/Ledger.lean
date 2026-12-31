import Curvature
open Curvature
def rows : List Row := [
  ⟨"control", 496757, 13127⟩,
  ⟨"transfer", 496566, 13197⟩,
  ⟨"diagonal", 496537, 13202⟩,
  ⟨"joint", 496533, 13201⟩,
  ⟨"causal", 496527, 13223⟩,
  ⟨"shared", 496528, 13206⟩,
  ⟨"high", 496527, 13220⟩]
def best : Row := ⟨"joint", 496533, 13201⟩
theorem smallest : Minimum rows best := by apply checked; decide
theorem size : total best = 571520 := by decide
theorem improvement : total best + 150 =
    total ⟨"control", 496757, 13127⟩ := by decide
#print axioms smallest
#print axioms joint_optimal
