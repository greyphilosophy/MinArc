import Std
namespace Precision

-- Round half up. The expression also works for odd n.
def q (n d k : Nat) := (d*k + n/2)/n

theorem monoDiv {a b n : Nat} (hn : n > 0) (h : a ≤ b) : a/n ≤ b/n := by
  have h' := (Nat.div_le_iff_le_mul hn).mp (Nat.le_refl (b/n))
  exact (Nat.div_le_iff_le_mul hn).mpr (by omega)

theorem step (n d x : Nat) (hn : 0 < n) (hd : d ≤ n) :
    q n d (x+1) ≤ q n d x + 1 := by
  unfold q
  rw [← Nat.add_div_right _ hn, Nat.mul_succ]
  apply monoDiv hn
  omega

theorem lipschitz (n d x y : Nat) (hn : 0 < n) (hd : d ≤ n) (h : x ≤ y) :
    q n d y + x ≤ q n d x + y := by
  induction y with
  | zero => have : x = 0 := by omega
            subst x
            exact Nat.le_refl _
  | succ y ih =>
    by_cases he : x = y+1
    · subst x
      exact Nat.le_refl _
    have := ih (by omega)
    have := step n d y hn hd
    omega

def exactOn (n d l h : Nat) := q n d h + l = q n d l + h

theorem recover (n d l h k : Nat) (hn : 0 < n) (hd : d ≤ n)
    (ok : exactOn n d l h) (hl : l ≤ k) (hh : k ≤ h) :
    l + q n d k - q n d l = k := by
  have := lipschitz n d l k hn hd hl
  have := lipschitz n d k h hn hd hh
  unfold exactOn at ok
  omega

theorem necessary (n d l h : Nat) (hn : 0 < n) (hd : d ≤ n) (hl : l ≤ h)
    (inj : ∀ x y, l ≤ x → x ≤ h → l ≤ y → y ≤ h → q n d x = q n d y → x=y) :
    exactOn n d l h := by
  induction h with
  | zero => have : l = 0 := by omega
            subst l
            rfl
  | succ h ih =>
    by_cases he : l = h+1
    · subst l
      rfl
    have prev := ih (by omega) (fun x y a b c e => inj x y a (by omega) c (by omega))
    have neq : q n d h ≠ q n d (h+1) := fun eq =>
      Nat.ne_of_lt (Nat.lt_succ_self h) (inj h (h+1) (by omega) (by omega) (by omega) (by omega) eq)
    have m : q n d h ≤ q n d (h+1) := by
      unfold q
      rw [Nat.mul_succ]
      exact monoDiv hn (by omega)
    have := step n d h hn hd
    unfold exactOn at *
    omega

def best (n l h : Nat) : Nat → Nat
  | 0 => n
  | i+1 => if q n (i+1) h + l = q n (i+1) l + h then
             min (i+1) (best n l h i) else best n l h i

theorem unitGrid (n k : Nat) (hn : n>0) : q n n k = k := by
  unfold q
  rw [Nat.add_comm, Nat.add_mul_div_left _ _ hn, Nat.div_eq_of_lt (show n/2<n by omega)]
  simp

theorem bestSpec (n l h i : Nat) (hn : 0<n) :
    0 < best n l h i ∧ best n l h i ≤ n ∧ exactOn n (best n l h i) l h ∧
    ∀ d, 0<d → d≤i → exactOn n d l h → best n l h i ≤ d := by
  induction i with
  | zero =>
    simp [best,exactOn,unitGrid n _ hn,Nat.add_comm,hn]
    intro d pos eq; omega
  | succ i ih =>
    rw [best]
    split
    · rename_i yes
      have good : exactOn n (min (i+1) (best n l h i)) l h := by
        rcases Nat.le_total (i+1) (best n l h i) with a|a
        · rw [Nat.min_eq_left a]
          exact yes
        · rw [Nat.min_eq_right a]
          exact ih.2.2.1
      refine ⟨by omega,by omega,good,?_⟩
      intro d pos le fine
      by_cases e : d=i+1
      · omega
      have := ih.2.2.2 d pos (by omega) fine
      omega
    · rename_i no
      refine ⟨ih.1,ih.2.1,ih.2.2.1,?_⟩
      intro d pos le fine
      have : d ≠ i+1 := by rintro rfl; exact no fine
      exact ih.2.2.2 d pos (by omega) fine

theorem minimal (n l h : Nat) (hn : n>0) (lh : l≤h) :
    ∀ d, 0<d → (∀ x y, l≤x → x≤h → l≤y → y≤h → q n d x=q n d y → x=y) →
      best n l h n ≤ d := by
  intro d pos inj
  have b := bestSpec n l h n hn
  by_cases hd : d≤n
  · exact b.2.2.2 d pos hd (necessary n d l h hn hd lh inj)
  · omega

end Precision

namespace Precision
theorem monotone (n d x y : Nat) (hn : n>0) (h : x ≤ y) :
    q n d x ≤ q n d y := by
  apply monoDiv hn
  exact Nat.add_le_add_right (Nat.mul_le_mul_left d h) _

-- One-sided bounds suffice. On a full interval the penultimate
-- count must round down. A whole-window cap only separates k from k+1.
theorem full (n d k : Nat) (hn : n>0) (hk : k≤n)
    (sep : q n d (n-1) < q n d n) (eq : q n d k=q n d n) : k=n := by
  by_cases h : k≤n-1
  · have := monotone n d k (n-1) hn h
    omega
  · omega

theorem cap (n d k a : Nat) (hn : n>0)
    (sep : q n d k < q n d (k+1)) (eq : q n d a=q n d k) : a≤k := by
  by_cases h : k+1≤a
  · have := monotone n d (k+1) a hn h
    omega
  · omega

theorem fullPrecision (n d : Nat) (hn : n>0) :
    q n d (n-1) < q n d n ↔ n/2+1 ≤ d := by
  have a : q n d n = d := by
    unfold q
    rw [Nat.mul_comm d n,Nat.add_comm,Nat.add_mul_div_left _ _ hn,
        Nat.div_eq_of_lt (show n/2<n by omega)]
    simp
  rw [a, ← Nat.not_le]
  unfold q
  rw [Nat.le_div_iff_mul_le hn]
  have e : d*n = d*(n-1)+d := by
    calc
      d*n = d*((n-1)+1) := by rw [Nat.sub_add_cancel hn]
      _ = _ := Nat.mul_succ _ _
  omega

-- A split of a known population k has this feasible left interval.
theorem split (k l r x : Nat) :
   (x≤l ∧ x≤k ∧ k-x≤r) ↔ (k-r≤x ∧ x≤min k l) := by omega
end Precision

namespace Precision
theorem gridSize (n d l h : Nat) (hn : 0<n) (hh : h≤n)
    (good : exactOn n d l h) : h-l ≤ d := by
  have lim := monotone n d h n hn hh
  have top : q n d n = d := by
    unfold q
    rw [Nat.mul_comm d n,Nat.add_comm,Nat.add_mul_div_left _ _ hn,
        Nat.div_eq_of_lt (show n/2<n by omega)]
    simp
  unfold exactOn at good
  omega

theorem binaryLabel (n k y : Nat) (hn : n>0) (hy : y≤1) :
    let d := best n k (k+1) n
    q n d (k+y) = q n d k + y := by
  have h := (bestSpec n k (k+1) n hn).2.2.1
  unfold exactOn at h
  rcases (show y=0 ∨ y=1 by omega) with h0|h1
  · simp [h0]
  · simp only [h1]; omega

-- Projection of a binary path onto one-runs and the intervening gaps.
-- Each pair records the length of a marked span and its observed count.
def tight (spans : List (Nat × Nat)) : Prop :=
  ∀ s ∈ spans, 0<s.1 ∧ s.2≤s.1 ∧
    q s.1 (s.1/2+1) s.2 = q s.1 (s.1/2+1) s.1

theorem marked (spans : List (Nat × Nat)) (h : tight spans) :
    spans.map Prod.snd = spans.map Prod.fst := by
  induction spans with
  | nil => rfl
  | cons s ss ih =>
    obtain ⟨pos,le,eq⟩ := h s (by simp)
    have a := full _ _ _ pos le ((fullPrecision _ _ pos).mpr (Nat.le_refl _)) eq
    have b := ih (fun z hz => h z (by simp [hz]))
    simp only [List.map_cons,a,b]

theorem unmarked (xs : List Nat) (h : xs.sum=0) : ∀ x ∈ xs, x=0 := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    simp only [List.sum_cons] at h
    intro y hy
    rcases List.mem_cons.mp hy with e|e
    · omega
    · exact ih (by omega) y e

theorem uniqueRunCounts (spans : List (Nat × Nat)) (gaps : List Nat)
    (n d k : Nat) (hn : n>0) (h : tight spans) (s : (spans.map Prod.fst).sum=k)
    (sep : q n d k < q n d (k+1))
    (same : q n d ((spans.map Prod.snd).sum + gaps.sum) = q n d k) :
    spans.map Prod.snd = spans.map Prod.fst ∧ ∀ x ∈ gaps, x=0 := by
  have a := marked spans h
  rw [a,s] at same
  have b := cap n d k _ hn sep same
  exact ⟨a,unmarked gaps (by omega)⟩
end Precision
