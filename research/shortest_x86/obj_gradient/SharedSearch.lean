import Std

namespace SharedSearch
-- Sort the pilot events with their membership flags attached. Dropping every
-- false flag leaves a sublist, even if scores tie. Run in both directions.
def ordered (asc : Bool) (a b : Int) := if asc then a ≤ b else b ≤ a

theorem sumLast (xs : List Int) (x : Int) : (xs ++ [x]).sum = xs.sum + x := by
  induction xs with
  | nil => simp
  | cons a xs ih => simp [ih, Int.add_assoc]

theorem extreme {xs ys : List Int} (asc : Bool) (h : xs.Sublist ys)
    (sorted : ys.Pairwise (ordered asc)) :
    ordered asc (ys.take xs.length).sum xs.sum := by
  induction h with
  | slnil => cases asc <;> simp [ordered]
  | @cons xs ys a h ih =>
    obtain ⟨ha, ht⟩ := List.pairwise_cons.mp sorted
    have step := ih ht
    cases xs with
    | nil => cases asc <;> simp [ordered]
    | cons b bs =>
      have len : bs.length < ys.length := h.length_le
      have edge := ha _ (List.getElem_mem len)
      simp only [List.length_cons, List.take_succ_cons, List.sum_cons]
      rw [List.length_cons, List.take_succ, List.getElem?_eq_getElem len] at step
      simp only [Option.toList_some, sumLast, List.sum_cons, List.sum_nil] at step
      cases asc <;> simp only [ordered, Bool.false_eq_true, if_false, if_true] at edge step ⊢ <;> omega
  | cons₂ a h ih =>
    have step := ih (List.pairwise_cons.mp sorted).2
    simp only [List.length_cons, List.take_succ_cons, List.sum_cons]
    cases asc <;> simp [ordered] at step ⊢ <;> omega


-- Any additional forecaster can only remove events from an intersection.
theorem restrictHeads (hit : Nat → Bool) (k n : Nat) (h : k ≤ n)
    (all : ∀ i, i < n → hit i = false) : ∀ i, i < k → hit i = false :=
  fun i hi => all i (Nat.lt_of_lt_of_le hi h)

-- At the kth order statistic c the two threshold bounds are tight,
-- including ties. No independence assumption on the selection of events.
def excess (c : Int) (xs : List Int) := (xs.map fun x => max 0 (x-c)).sum
def deficit (c : Int) (xs : List Int) := (xs.map fun x => max 0 (c-x)).sum

theorem envelope {xs ys : List Int} (h : xs.Sublist ys) (c : Int) :
    (xs.length : Int)*c - deficit c ys ≤ xs.sum ∧
    xs.sum ≤ (xs.length : Int)*c + excess c ys := by
  induction h with
  | slnil => simp [deficit, excess]
  | cons a h ih =>
    simp only [deficit, excess, List.map_cons, List.sum_cons] at *
    omega
  | cons₂ a h ih =>
    simp only [deficit, excess, List.map_cons, List.sum_cons, List.length_cons,
      Int.natCast_add, Int.natCast_one, Int.add_mul, Int.one_mul] at *
    omega

-- A lower bound on ideal saving must also pay for harm off the target,
-- interval rounding and code. All fields are in a common integer unit.
theorem pays (target harm rounding code mainBefore mainAfter : Int)
    (bound : target - harm - rounding ≤ mainBefore - mainAfter)
    (margin : harm + rounding + code < target) :
    mainAfter + code < mainBefore := by omega

-- Control, then programs 0 through 47. The third field is an empirical
-- lower envelope in millionths of an ideal byte for the severe cohort.
def prices : List (Nat × Nat × Int) := [
  (492931, 14817, 0),
  (492790, 14978, -68377049),
  (492746, 14978, -35626890),
  (492753, 14989, -43729487),
  (492747, 14985, -16477997),
  (492752, 14987, -40711125),
  (492757, 14987, -16723474),
  (492762, 14992, -26121770),
  (492777, 14991, -4372236),
  (492844, 14985, -74346111),
  (492785, 14993, -39022899),
  (492803, 14994, -49107212),
  (492783, 14993, -20706665),
  (492790, 14993, -43715233),
  (492783, 14993, -20103032),
  (492784, 14997, -33992334),
  (492790, 14989, -11217809),
  (492790, 14987, -68377049),
  (492746, 14986, -35626890),
  (492753, 14997, -43729487),
  (492747, 14993, -16477997),
  (492752, 14995, -40711125),
  (492757, 14996, -16723474),
  (492762, 15001, -26121770),
  (492777, 15000, -4372236),
  (492772, 14993, -50306933),
  (492745, 14983, -23755526),
  (492750, 14992, -29329313),
  (492755, 14991, -6090595),
  (492754, 14991, -27439845),
  (492767, 14991, -8513681),
  (492768, 14996, -12820406),
  (492788, 14988, 4479842),
  (492802, 14979, -647776),
  (492775, 14986, -12724559),
  (492742, 14989, 37601914),
  (492742, 14989, 109532402),
  (492795, 14987, -489162),
  (492774, 14987, -6312815),
  (492744, 14996, 59208977),
  (492745, 14996, 133760897),
  (492801, 14982, -620237),
  (492775, 14998, -9445540),
  (492741, 14990, 49974246),
  (492741, 14990, 122277726),
  (492822, 14986, -373683),
  (492808, 14998, 320138),
  (492785, 14997, 82448031),
  (492787, 14995, 158892923)]

def cost (r : Nat × Nat × Int) := r.1 + r.2.1 + 61369

theorem minimum :
    prices.length = 49 ∧
    prices[2]? = some (492746,14978,-35626890) ∧
    prices[44]? = some (492741,14990,122277726) ∧
    prices.all (fun r => decide (569093 ≤ cost r ∧
      (0 < r.2.2 → 569100 ≤ cost r))) = true := by decide

end SharedSearch
