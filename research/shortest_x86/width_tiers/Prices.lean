import WidthTiers
namespace WidthTiers
def measured : List (Nat × Nat) := [
  (493602, 14481),
  (493602, 14482),
  (493602, 14474),
  (493602, 14471),
  (493646, 14550),
  (493646, 14543),
  (493646, 14530),
  (493646, 14531),
  (493522, 14483),
  (493522, 14478),
  (493522, 14505),
  (493522, 14500),
  (493565, 14552),
  (493565, 14549),
  (493565, 14559),
  (493565, 14559),
  (493456, 14457),
  (493456, 14458),
  (493456, 14457),
  (493456, 14453),
  (493592, 14542),
  (493592, 14535),
  (493592, 14514),
  (493592, 14513),
  (493531, 14473),
  (493531, 14469),
  (493531, 14483),
  (493531, 14479),
  (493593, 14560),
  (493593, 14553),
  (493593, 14560),
  (493593, 14562)]
def prices := measured.map fun x => price x.1 x.2
theorem attained : prices.length = 32 ∧ 569278 ∈ prices ∧
    prices.all (fun n => decide (569278 ≤ n)) = true := by decide
theorem minimum (x : Nat × Nat) (hx : x ∈ measured) : 569278 ≤ price x.1 x.2 := by
  have e : price x.1 x.2 ∈ prices := List.mem_map.mpr ⟨x,hx,rfl⟩
  exact of_decide_eq_true (List.all_eq_true.mp attained.2.2 _ e)
-- Row order is width, tier flag, orientation, key. Re-evaluate both
-- four-layout minima for every width before comparing the matched pairs.
def pairs : List (Nat × Nat) := [(569442, 569545), (569369, 569483), (569278, 569474), (569369, 569515)]
def cheapest (n : Nat) := ((prices.drop n).take 4).foldl Nat.min 1000000
theorem tierPenalty :
    pairs = (List.range 4).map (fun n => (cheapest (8*n), cheapest (8*n+4))) ∧
    pairs.all (fun p => decide (p.1 + 103 ≤ p.2)) = true := by decide
end WidthTiers
