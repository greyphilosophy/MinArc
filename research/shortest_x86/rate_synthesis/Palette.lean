import Rates

/-!
Two-rate sharing in the local integer objective. Pair search requires 153
cost scans. For a fixed pair, independent assignment minimizes the sum with
one comparison per coordinate. There is no term here for a variable-length
encoding of the assignment or interactions between coordinates in an actual
arithmetic coder. Those require separate measurement.
-/
namespace Palette

def unitCost (g h : Int) (q : Nat) : Int := Rates.objective g h (↑q - 8)

def pick (g h : Int) (a b : Nat) : Nat :=
  if unitCost g h a ≤ unitCost g h b then a else b

def assign (gs : List Int) (h : Int) (a b : Nat) :=
  gs.map (fun g => pick g h a b)

def cost (gs : List Int) (h : Int) (qs : List Nat) : Int :=
  (List.zipWith (fun g q => unitCost g h q) gs qs).sum

def uses (qs : List Nat) (a b : Nat) := ∀ q ∈ qs, q = a ∨ q = b

-- The two witnesses are unordered and need not be distinct or present.
-- This includes empty sequences and sequences with a single shared rate.
def feasible (gs : List Int) (qs : List Nat) :=
  gs.length = qs.length ∧ ∃ a b : Nat, a ≤ 16 ∧ b ≤ 16 ∧ uses qs a b

def pairs : List (Nat × Nat) :=
  (List.range 17).flatMap fun b => (List.range (b+1)).map fun a => (a,b)

theorem pair_coverage (a b : Nat) : (a,b) ∈ pairs ↔ a ≤ b ∧ b ≤ 16 := by
  unfold pairs
  constructor
  · intro hm
    obtain ⟨j,hj,hmap⟩ := List.mem_flatMap.mp hm
    obtain ⟨i,hi,eq⟩ := List.mem_map.mp hmap
    have hi' := List.mem_range.mp hi
    have hj' := List.mem_range.mp hj
    change (i,j) = (a,b) at eq
    simp only [Prod.mk.injEq] at eq
    omega
  · intro ha
    exact List.mem_flatMap.mpr ⟨b,List.mem_range.mpr (by omega),
      List.mem_map.mpr ⟨a,List.mem_range.mpr (by omega),rfl⟩⟩

set_option maxRecDepth 4096 in
theorem count : pairs.length = 153 := by decide

theorem distinct : pairs.Nodup := by decide +kernel

theorem tie_low {g h : Int} {a b : Nat} (hab : a ≤ b)
    (eq : unitCost g h a = unitCost g h b) : pick g h a b = min a b := by
  simp [pick, eq, Nat.min_eq_left hab]

theorem choose_cost (g h : Int) (a b : Nat) :
    unitCost g h (pick g h a b) = min (unitCost g h a) (unitCost g h b) := by
  unfold pick
  split <;> omega

theorem assignment_valid (gs : List Int) (h : Int) (a b : Nat)
    (ha : a ≤ 16) (hb : b ≤ 16) : feasible gs (assign gs h a b) := by
  refine ⟨by simp [assign],a,b,ha,hb,?_⟩
  intro q hq
  obtain ⟨g,_,he⟩ := List.mem_map.mp hq
  subst q
  unfold pick
  split <;> simp

-- For every fixed pair, solve the entire assignment without a power-set scan.
theorem per_pair (gs : List Int) (h : Int) (a b : Nat) (qs : List Nat)
    (len : gs.length = qs.length) (u : uses qs a b) :
    cost gs h (assign gs h a b) ≤ cost gs h qs := by
  induction gs generalizing qs with
  | nil =>
    cases qs with
    | nil => exact Int.le_refl _
    | cons => simp at len
  | cons g gs ih =>
    cases qs with
    | nil => simp at len
    | cons q qs =>
      have l : gs.length = qs.length := by simpa using len
      have hq := u q (by simp)
      have head : unitCost g h (pick g h a b) ≤ unitCost g h q := by
        rw [choose_cost]
        rcases hq with rfl|rfl <;> omega
      have tail := ih qs l (fun r hr => u r (by simp [hr]))
      exact Int.add_le_add head tail

-- Every feasible sequence is dominated by a directly computed member of the menu.
theorem covers {gs : List Int} {qs : List Nat} (h : Int) (ok : feasible gs qs) :
    ∃ p ∈ pairs, cost gs h (assign gs h p.1 p.2) ≤ cost gs h qs := by
  obtain ⟨len,a,b,ha,hb,u⟩ := ok
  by_cases hab : a ≤ b
  · exact ⟨(a,b), (pair_coverage a b).mpr ⟨hab,hb⟩, per_pair gs h a b qs len u⟩
  · exact ⟨(b,a), (pair_coverage b a).mpr ⟨by omega,ha⟩,
      per_pair gs h b a qs len (fun q hq => (u q hq).symm)⟩

def Optimal (gs : List Int) (h : Int) (a b : Nat) (qs : List Nat) : Prop :=
  0 < h ∧ a ≤ b ∧ b ≤ 16 ∧ qs = assign gs h a b ∧ feasible gs qs ∧
  ∀ alt, feasible gs alt → cost gs h qs ≤ cost gs h alt

def check (gs : List Int) (h : Int) (a b : Nat) (qs : List Nat) : Bool :=
  let c := cost gs h qs
  decide (0 < h ∧ a ≤ b ∧ b ≤ 16 ∧ qs = assign gs h a b) &&
    pairs.all fun p => decide (c ≤ cost gs h (assign gs h p.1 p.2))

theorem checked {gs : List Int} {h : Int} {a b : Nat} {qs : List Nat}
    (test : check gs h a b qs = true) : Optimal gs h a b qs := by
  simp only [check, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true] at test
  obtain ⟨⟨pos,hab,hb,eq⟩,low⟩ := test
  refine ⟨pos,hab,hb,eq,?_,?_⟩
  · rw [eq]
    exact assignment_valid gs h a b (by omega) hb
  · intro alt ok
    obtain ⟨p,hp,hle⟩ := covers h ok
    exact Int.le_trans (low p hp) hle

end Palette
