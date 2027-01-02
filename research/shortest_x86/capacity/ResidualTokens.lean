import Std

namespace MinArc.ResidualTokens

abbrev Bytes := List UInt8

inductive Symbol where
  | literal (b : UInt8)
  | phrase (i : Fin 16)

def emit (m : UInt8) : Symbol → Bytes
  | .literal b => if b = m then [m, 0] else [b]
  | .phrase i => [m, UInt8.ofNat (i.val + 1)]

def expand (d : Fin 16 → Bytes) : Symbol → Bytes
  | .literal b => [b]
  | .phrase i => d i

def readOne (m : UInt8) (d : Fin 16 → Bytes) : Bytes → Bytes × Bytes
  | [] => ([], [])
  | b :: rest =>
    if b = m then
      match rest with
      | [] => ([], [])
      | i :: tail =>
        if i = 0 then ([m], tail)
        else if h : i.toNat - 1 < 16 then (d ⟨i.toNat - 1, h⟩, tail)
        else ([], [])
    else ([b], rest)

theorem step (m : UInt8) (d : Fin 16 → Bytes) (s : Symbol) (tail : Bytes) :
    readOne m d (emit m s ++ tail) = (expand d s, tail) := by
  cases s with
  | literal b =>
    by_cases h : b = m <;> simp [emit, expand, readOne, h]
  | phrase i =>
    have lt : i.val + 1 < 256 := by omega
    have e : (UInt8.ofNat (i.val+1)).toNat = i.val+1 := by
      simp [UInt8.toNat_ofNat, Nat.mod_eq_of_lt lt]
    have ne : UInt8.ofNat (i.val+1) ≠ 0 := by
      intro h
      rw [h] at e
      simp at e
    simp only [emit, expand, List.cons_append, List.nil_append, readOne, if_pos rfl, if_neg ne, e, Nat.add_sub_cancel, dif_pos i.isLt, if_true]

-- Position-dependent prices are evaluated at the remaining suffix.
def cost (d : Fin 16 → Bytes) (price : Bytes → Symbol → Nat) :
    List Symbol → Nat
  | [] => 0
  | s :: ss => price (expand d s ++ ss.flatMap (expand d)) s + cost d price ss

theorem lower (d : Fin 16 → Bytes) (p : Bytes → Symbol → Nat) (v : Bytes → Nat)
    (zero : v [] = 0)
    (edge : ∀ s x, v (expand d s ++ x) ≤ p (expand d s ++ x) s + v x)
    (ss : List Symbol) : v (ss.flatMap (expand d)) ≤ cost d p ss := by
  induction ss with
  | nil => simp [cost, zero]
  | cons s ss ih =>
    exact Nat.le_trans (edge s _) (Nat.add_le_add_left ih _)

theorem optimal (d : Fin 16 → Bytes) (p : Bytes → Symbol → Nat) (v : Bytes → Nat)
    (zero : v [] = 0)
    (edge : ∀ s x, v (expand d s ++ x) ≤ p (expand d s ++ x) s + v x)
    (a b : List Symbol) (same : a.flatMap (expand d) = b.flatMap (expand d))
    (tight : cost d p a = v (a.flatMap (expand d))) :
    cost d p a ≤ cost d p b := by
  rw [tight, same]
  exact lower d p v zero edge b

def decode (m : UInt8) (d : Fin 16 → Bytes) : Nat → Bytes → Bytes
  | 0, _ => []
  | _+1, [] => []
  | n+1, b :: bs =>
    let r := readOne m d (b :: bs)
    r.1 ++ decode m d n r.2

theorem roundtrip (m : UInt8) (d : Fin 16 → Bytes) (ss : List Symbol)
    (n : Nat) (fuel : ss.length ≤ n) :
    decode m d n (ss.flatMap (emit m)) = ss.flatMap (expand d) := by
  induction ss generalizing n with
  | nil => cases n <;> rfl
  | cons s ss ih =>
    cases n with
    | zero => simp at fuel
    | succ n =>
      have h := step m d s (ss.flatMap (emit m))
      have nonempty : emit m s ≠ [] := by
        cases s with
        | literal b => by_cases he : b = m <;> simp [emit, he]
        | phrase i => simp [emit]
      simp only [List.flatMap_cons]
      cases e : emit m s with
      | nil => contradiction
      | cons b bs =>
        rw [e] at h
        simp only [List.cons_append] at h ⊢
        rw [decode, h]
        exact congrArg (expand d s ++ ·) (ih n (by simpa using fuel))

-- Packet savings must pay for all additional reader bytes.
theorem breakEven (reader packet extra next : Nat) :
    reader + extra + next < reader + packet ↔ next + extra < packet := by omega

-- Independent windows may overlap. Their summed positive gains are an
-- upper bound on the gain of any selected subset at frozen prices.
def gain (xs : List Nat) := (xs.map (fun x => x - 3072)).sum

theorem windowBound {chosen all : List Nat} (h : chosen.Sublist all) :
    gain chosen ≤ gain all := by
  induction h with
  | slnil => exact Nat.le_refl _
  | cons a _ ih =>
    simp only [gain, List.map_cons, List.sum_cons] at *
    omega
  | cons₂ a _ ih =>
    simp only [gain, List.map_cons, List.sum_cons] at *
    omega

def Minimum (xs : List Nat) (n : Nat) : Prop :=
  n ∈ xs ∧ ∀ x ∈ xs, n ≤ x

def book1 : List Nat := [244855, 244791, 244919, 246153, 246105, 246185, 246259, 246211, 246291, 246213, 246165, 246245]
theorem book1Min : Minimum book1 244791 := by
  unfold Minimum
  simp [book1]

def obj2 : List Nat := [81784, 81720, 81848, 82429, 82381, 82461, 82581, 82533, 82613, 82670, 82622, 82702]
theorem obj2Min : Minimum obj2 81720 := by
  unfold Minimum
  simp [obj2]

def pic : List Nat := [54966, 54902, 55030, 55590, 55542, 55622, 55471, 55423, 55503, 55522, 55474, 55554]
theorem picMin : Minimum pic 54902 := by
  unfold Minimum
  simp [pic]

end MinArc.ResidualTokens
