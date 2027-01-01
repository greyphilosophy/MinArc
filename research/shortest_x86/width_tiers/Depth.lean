import WidthTiers
namespace WidthTiers.Depth
-- First the paired grid, then five fixed-only depths. Four layouts per cell.
def depths : List Nat := [8, 16, 32, 64, 128, 512]
def extraDepths : List Nat := [24, 36, 40, 48, 56]
def charges : List (Nat × Nat) := [
  (493191, 14769),
  (493191, 14766),
  (493191, 14780),
  (493191, 14778),
  (493186, 14785),
  (493186, 14787),
  (493186, 14771),
  (493186, 14770),
  (493087, 14762),
  (493087, 14762),
  (493087, 14775),
  (493087, 14777),
  (493084, 14779),
  (493084, 14778),
  (493084, 14767),
  (493084, 14770),
  (493023, 14781),
  (493023, 14783),
  (493023, 14797),
  (493023, 14793),
  (493020, 14793),
  (493020, 14790),
  (493020, 14805),
  (493020, 14802),
  (493028, 14779),
  (493028, 14781),
  (493028, 14796),
  (493028, 14791),
  (493031, 14792),
  (493031, 14791),
  (493031, 14805),
  (493031, 14803),
  (493072, 14775),
  (493072, 14774),
  (493072, 14796),
  (493072, 14796),
  (493072, 14778),
  (493072, 14777),
  (493072, 14787),
  (493072, 14786),
  (493122, 14770),
  (493122, 14770),
  (493122, 14779),
  (493122, 14773),
  (493118, 14783),
  (493118, 14781),
  (493118, 14804),
  (493118, 14799),
  (493049, 14776),
  (493049, 14774),
  (493049, 14798),
  (493049, 14799),
  (493018, 14799),
  (493018, 14795),
  (493018, 14793),
  (493018, 14787),
  (493020, 14800),
  (493020, 14796),
  (493020, 14794),
  (493020, 14790),
  (493023, 14799),
  (493023, 14794),
  (493023, 14793),
  (493023, 14787),
  (493023, 14799),
  (493023, 14795),
  (493023, 14795),
  (493023, 14789)]
def totals := charges.map fun p => price p.1 p.2
def minima : List Nat := [569326, 569325, 569218, 569220, 569173, 569179, 569176, 569191, 569215, 569218, 569261, 569268, 569192, 569174, 569179, 569179, 569181]
theorem coverage : totals.length = (depths.length * 2 + extraDepths.length) * 4 ∧
    minima.map some = (List.range 17).map
      (fun i => ((totals.drop (4*i)).take 4).min?) := by decide
theorem ringIndex (d cursor : Nat) (hd : d ∈ extraDepths) :
    cursor % d < d := by
  have pos : extraDepths.all (fun n => decide (0 < n)) = true := by decide
  exact Nat.mod_lt _ (of_decide_eq_true (List.all_eq_true.mp pos _ hd))
theorem attained : totals[16]? = some 569173 ∧
    totals.all (fun n => decide (569173 ≤ n)) = true := by decide
theorem oneByteMargin :
    minima[4]? = some 569173 ∧ minima[13]? = some 569174 ∧
    (minima.eraseIdx 4).all (fun n => decide (569173 + 1 ≤ n)) = true := by decide
theorem minimum (x : Nat) (hx : x ∈ totals) : 569173 ≤ x :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 _ hx)
-- The ring stores 64 signed bytes and two 32-bit words per entry.
def ringBytes (depth : Nat) := 256 * depth * (64 + 8)
theorem growth (d extra : Nat) :
    ringBytes (d+extra) = ringBytes d + 18432*extra := by
  unfold ringBytes
  omega
end WidthTiers.Depth
