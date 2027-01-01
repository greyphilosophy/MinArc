import WidthTiers
namespace WidthTiers.Recall
-- At width 64 the clock coefficient is (64+i)/128.
theorem clockRange (i : Nat) (h : i < 64) :
    64 ≤ 64+i ∧ 64+i < 128 := by omega

-- Any signed-byte dot product prefix with the 32-bit age penalty
-- stays within signed 32-bit range.
theorem scoreBounds (n age : Nat) (dot : Int)
    (hn : n ≤ 64) (ha : age ≤ 32)
    (lo : -(127 * 128 * (n : Int)) ≤ dot) (hi : dot ≤ 128 * 128 * (n : Int)) :
    -2147483648 ≤ dot - 80 * age ∧ dot - 80 * age ≤ 2147483647 := by omega

-- Eight archived models followed by the ungated 64-wide pair.
def charges : List (Nat × Nat) := [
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
  (493593, 14562),
  (493118, 14783),
  (493118, 14781),
  (493118, 14804),
  (493118, 14799)]
def totals := charges.map fun p => price p.1 p.2
theorem minimum : totals.length = 36 ∧ 569268 ∈ totals ∧
    totals.all (fun n => decide (569268 ≤ n)) = true := by decide
def four (i : Nat) := (totals.drop i).take 4
theorem matched :
    (four 16).min? = some 569278 ∧ (four 32).min? = some 569268 ∧
    (569278 : Int) - 569268 = (10) := by decide
end WidthTiers.Recall
