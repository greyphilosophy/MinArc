import proofs.RegionData

namespace MinArc.Recorded
open MinArc.Joint MinArc.Optimize MinArc.Competition

theorem floor : Bound [] menu 155030140 :=
  dual (rs := prices) (by decide +kernel)

theorem attained : fitsMenu menu witness ∧ payload witness = 155030140 :=
  ⟨(checked (fees := []) (m := menu) (p := witness) (by decide +kernel)).1,
   by decide +kernel⟩

theorem miss (p : Plan) (ok : fitsMenu menu p) (extra : Nat) :
    88000000 + 67030140 + extra ≤ payload p + extra :=
  floor_all floor ok extra

theorem necessary (r fee : Nat) (cap : r + fee ≤ 88000000) :
    ¬ Covered menu r (67030139 + fee) :=
  outside floor cap (by omega)

-- The extra byte matters. At the exact gap the target size is covered.
theorem boundary : Covered menu 88000000 67030140 :=
  ⟨witness, attained.1, Nat.le_of_eq attained.2⟩

#print axioms miss
#print axioms necessary
#print axioms boundary
end MinArc.Recorded
