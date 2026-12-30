import Std

namespace Five

-- 1. EAX result only. Flags are dead. The forced forms share the same register.
inductive Scale where
  | shift
  | multiply

def bytes : Scale → List Nat
  | .shift => [193,224,11]
  | .multiply => [105,192,0,8,0,0]

def scale (x : BitVec 32) : Scale → BitVec 32
  | .shift => x <<< 11
  | .multiply => x * 2048

theorem shortestScale (x : BitVec 32) (k : Scale) :
    scale x k = scale x .shift ∧ (bytes .shift).length ≤ (bytes k).length := by
  cases k
  · exact ⟨rfl, Nat.le_refl _⟩
  · constructor
    · simp only [scale]
      bv_decide
    · decide

-- 2. Packed counts are ten bits each. Both guards compute exactly the same
-- Boolean without signed product overflow. Linked prices are checked below.
theorem guard (a b : Nat) (ha : a < 1024) (hb : b < 1024) :
    a*b < 2^31 ∧ (a*b = 0 ↔ a = 0 ∨ b = 0) := by
  exact ⟨Nat.lt_of_le_of_lt (Nat.mul_le_mul (show a ≤ 1023 by omega)
    (show b ≤ 1023 by omega)) (by decide), Nat.mul_eq_zero⟩

-- 3. One common row boundary for three zero prefixes, or separate cuts.
-- The other four columns are always dense. First nonzero indices are inputs.
def storage (a b c : Nat) := 4*256 + (256-a) + (256-b) + (256-c)

theorem prefixBound (a b c : Nat) (ha : a ≤ 217) (hb : b ≤ 214) (hc : c ≤ 214) :
    1147 ≤ storage a b c ∧ (a = b → b = c → 1150 ≤ storage a b c) := by
  unfold storage
  omega

theorem attained : storage 217 214 214 = 1147 ∧ storage 214 214 214 = 1150 := by decide

theorem restore (col : Nat → Nat) (cut i : Nat) (zeros : ∀ j < cut, col j = 0) :
    (if i < cut then 0 else (fun k => col (cut+k)) (i-cut)) = col i := by
  by_cases h : i < cut
  · simp [h, zeros i h]
  · simp [h, Nat.add_sub_of_le (Nat.le_of_not_lt h)]

-- 4. Priority exposes the counter ID, including the single-sided case.
-- At state zero the table has both counts zero. No other source of state
-- may be consulted by the proposed replacement priority readout.
def priority (i a b : Nat) :=
  if a*b = 0 then (2048*(a+b)+i)*256 else 2048*(a+b)+i

def recover (p : Nat) := if p % 256 = 0 then (p/256)%2048 else p%2048

theorem observable (i a b : Nat) (hi : i < 256) (hz : i = 0 → a*b = 0)
    (h : a+b ≤ 2046) :
    recover (priority i a b) = i ∧ priority i a b < 2^31 := by
  unfold priority recover
  split <;> split <;> omega

theorem capacity (xs codes : List Nat) (enc dec : Nat → Nat)
    (uniq : xs.Nodup) (fits : ∀ x ∈ xs, enc x ∈ codes)
    (back : ∀ x ∈ xs, dec (enc x) = x) : xs.length ≤ codes.length := by
  induction xs generalizing codes with
  | nil => simp
  | cons a xs ih =>
    obtain ⟨fresh, nd⟩ := List.nodup_cons.mp uniq
    have h := fits a (by simp)
    have rest := ih (codes.erase (enc a)) nd (by
      intro x hx
      have ne : enc x ≠ enc a := by
        intro eq
        have same := congrArg dec eq
        rw [back x (by simp [hx]), back a (by simp)] at same
        exact fresh (same ▸ hx)
      exact (List.mem_erase_of_ne ne).mpr (fits x (by simp [hx])))
      (fun x hx => back x (by simp [hx]))
    rw [List.length_erase_of_mem h] at rest
    have := List.length_pos_of_mem h
    simp only [List.length_cons]
    omega

theorem stateBound (seen : Nat → Bool) (a b enc read : Nat → Nat) (n : Nat)
    (hz : a 0 = 0) (h : ∀ i < 256, a i + b i ≤ 2046)
    (fits : ∀ i < 256, seen i → enc i < n)
    (ok : ∀ i < 256, seen i → read (enc i) = priority i (a i) (b i)) :
    ((List.range 256).filter seen).length ≤ n := by
  rw [← List.length_range (n := n)]
  apply capacity _ _ enc (recover ∘ read) (List.Pairwise.filter seen List.nodup_range)
  · intro i hi
    obtain ⟨r, v⟩ := List.mem_filter.mp hi
    exact List.mem_range.mpr (fits i (List.mem_range.mp r) v)
  · intro i hi
    obtain ⟨r, v⟩ := List.mem_filter.mp hi
    have lt := List.mem_range.mp r
    rw [Function.comp_apply, ok i lt v]
    exact (observable i _ _ lt (by intro e; simp [e, hz]) (h i lt)).1

-- 5. Linked prices, never a sum of separately optimized fragments.
abbrev Key := Nat × Nat × Nat × Nat
def menu : List Key := (List.range 3).flatMap fun op =>
  (List.range 2).flatMap fun expr => (List.range 3).flatMap fun layout =>
    (List.range 2).map fun flags => (op,expr,layout,flags)

theorem coverage (o e l f : Nat) (ho : o < 3) (he : e < 2) (hl : l < 3) (hf : f < 2) :
    (o,e,l,f) ∈ menu := by
  exact List.mem_flatMap.mpr ⟨o,List.mem_range.mpr ho,List.mem_flatMap.mpr
    ⟨e,List.mem_range.mpr he,List.mem_flatMap.mpr ⟨l,List.mem_range.mpr hl,
      List.mem_map.mpr ⟨f,List.mem_range.mpr hf,rfl⟩⟩⟩⟩

abbrev Row := Key × Nat
def minimum (rows : List Row) (price : Nat) : Bool :=
  rows.any (fun r => r.2 == price) && rows.all (fun r => price ≤ r.2)

theorem whole (rows : List Row) (p : Nat) (complete : rows.map Prod.fst = menu)
    (check : minimum rows p = true) (key : Key) (hk : key ∈ menu) :
    (∃ k, (k,p) ∈ rows) ∧ ∃ cost, (key,cost) ∈ rows ∧ p ≤ cost := by
  rw [← complete] at hk
  obtain ⟨⟨_, cost⟩, mem, rfl⟩ := List.mem_map.mp hk
  simp only [minimum, Bool.and_eq_true, List.any_eq_true, List.all_eq_true,
    beq_iff_eq, decide_eq_true_eq] at check
  obtain ⟨⟨k,c⟩, win, eq⟩ := check.1
  exact ⟨⟨k,eq ▸ win⟩,cost,mem,check.2 _ mem⟩

end Five
