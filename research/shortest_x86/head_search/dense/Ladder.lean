import ChampionGates

open MinArc.ChampionGates

namespace MinArc.DenseLadder

-- Raw Q24 gain, expanded floor and hindsight replay, in replay.json order.
def receipts : List (Nat × Nat × Nat) := [
  (500863400773, 462280, 462281),
  (526460490852, 462090, 462090),
  (504533513171, 462253, 462253),
  (572698065429, 461745, 461745),
  (530716439105, 462058, 462058),
  (609582423313, 461470, 461471),
  (519947879341, 462138, 462138),
  (591830658407, 461603, 461603),
  (1592986085208, 454143, 454144)]

theorem checked : receipts.all (fun r => decide (
    r.1 < 2076699793626 ∧
    Twelve.floorBytes (62547020749018 - r.1) = r.2.1 ∧
    62547020749018 - r.1 ≤ r.2.2 * 134217728)) = true := by decide

theorem targets (xs : List Extra) (main reader : Nat)
    (pin : Twelve.minimumCharge (xs.map Extra.old) = 62547020749018)
    (env : (xs.map expanded).sum ≤ main * 134217728)
    (floor replay : Nat) (h : ((xs.map gain).sum, floor, replay) ∈ receipts) :
    511909 ≤ main + reader + 61369 ∧ 507906 ≤ main + reader + 61369 := by
  have short : (xs.map gain).sum < 2076699793626 :=
    (of_decide_eq_true (List.all_eq_true.mp checked _ h)).1
  exact ⟨reject511 xs main reader 0 pin env (Nat.zero_le _) (by omega),
    reject507 xs main reader 0 pin env (Nat.zero_le _) (by omega)⟩

theorem matched_price (packed : Nat) :
    (492660 + 61369 + packed < 569079 ↔ packed ≤ 15049) ∧
    492660 + 61369 + 16597 = 570626 ∧ 570626 - 569079 = 1547 := by omega

theorem r96_price (packed : Nat) :
    (492660 + 61369 + packed < 569061 ↔ packed ≤ 15031) ∧
    16597 - 15031 = 1566 := by omega

end MinArc.DenseLadder
