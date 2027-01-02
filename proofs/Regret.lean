import proofs.Witness
import Std

/-!
Diagnostics for one exact manifest under a common accounting convention.
All language prices include the reader and any auxiliary data required by
that convention. No theorem assumes an optimum can be computed.
-/
namespace MinArc.Regret
open Witness
variable {D E X : Type} {L : Language D X} {U : Language E X}
  {x : X} {m l u w b : Nat}

-- 1. Split achieved excess into search and representation costs.
theorem splitRegret (inc : Valid L x m) (localOpt : Optimal L x l)
    (embed : Translation L U 0) (wideOpt : Optimal U x u) :
    m - u = (m - l) + (l - u) := by
  have := localOpt.2 m inc
  have h := extension embed localOpt.1 wideOpt
  omega

-- A representation deficit can be certified without either exact minimum.
theorem representationFloor (floorL : Lower L x b) (win : Valid U x w)
    (old : Valid L x l) (wide : Optimal U x u) : b - w ≤ l - u := by
  have := floorL l old
  have h := wide.2 w win
  omega

-- 2. A relaxation must cover ALL candidates being ruled out, including
-- combinations. A free operation may be modeled by a cheaper translation.
theorem relaxationCap (cover : Translation L U 0) (floorU : Lower U x b)
    (incumbent : Nat) (candidate : Valid L x l) :
    incumbent - l ≤ incumbent - b ∧ (incumbent ≤ b → ¬ l < incumbent) := by
  obtain ⟨p, hp, cost⟩ := simulate cover candidate
  have := floorU p hp
  omega

-- 3. Every description meeting the target violates at least one restriction.
-- The violated restriction can differ between descriptions.
theorem necessary {I : Type} (rules : List I) (holds : I → D → Prop)
    (bound : ∀ d, L.read d = some x → (∀ i ∈ rules, holds i d) → b ≤ L.cost d)
    (winner : Valid L x w) (small : w < b) :
    ∃ d, L.read d = some x ∧ L.cost d = w ∧ ∃ i ∈ rules, ¬ holds i d := by
  classical
  obtain ⟨d, ok, cost⟩ := winner
  refine ⟨d, ok, cost, Classical.byContradiction fun no => ?_⟩
  have all : ∀ i ∈ rules, holds i d := fun i hi =>
    Classical.byContradiction fun fail => no ⟨i, hi, fail⟩
  have := bound d ok all
  omega

-- 4. A binary dyadic forecast assigns probability 2^(-bits) to each
-- outcome. The Kraft inequality permits unused mass. The forecast sees
-- only the decoded prefix (newest first).
structure Forecast where
  bits : List Bool → Bool → Nat
  kraft : ∀ h, 2 ^ bits h true + 2 ^ bits h false ≤
    2 ^ (bits h true + bits h false)

def loss (p : Forecast) (h : List Bool) : List Bool → Nat
  | [] => 0
  | y :: ys => p.bits h y + loss p (y :: h) ys

-- Signed log2 likelihood ratio of alternative to baseline.
def gain (q p : Forecast) (h : List Bool) : List Bool → Int
  | [] => 0
  | y :: ys => ((q.bits h y : Int) - p.bits h y) + gain q p (y :: h) ys

theorem telescope (q p : Forecast) (h ys : List Bool) :
    gain q p h ys = (loss q h ys : Int) - loss p h ys := by
  induction ys generalizing h with
  | nil => simp [gain, loss]
  | cons y ys ih => rw [gain, loss, loss, ih]; omega

-- Extra bits include framing, implementation, termination and padding.
-- Require exact charged byte identities and successful alternative replay.
theorem residualWin (q p : Forecast) (ys : List Bool) (extraQ extraP : Nat)
    (base : Valid L x m) (alt : Valid L x w)
    (qCost : 8 * m = loss q [] ys + extraQ)
    (pCost : 8 * w = loss p [] ys + extraP)
    (net : (extraP : Int) - extraQ < gain q p [] ys) :
    Valid L x m ∧ w < m ∧ ¬ Optimal L x m := by
  rw [telescope] at net
  have lt : w < m := by omega
  exact ⟨base, lt, fun opt => Nat.not_le_of_lt lt (opt.2 w alt)⟩

-- 5. The extension family may include bundles. Rank measures extension
-- complexity separately from the fully charged price used for feasibility.
def reaches (A : Language D X) (target : X) (budget : Nat) :=
  ∃ n, Valid A target n ∧ n ≤ budget

theorem leastExtension {I : Type} (family : I → Language D X)
    (rank : I → Nat) (chosen : I) (hit : Valid (family chosen) x w)
    (fits : w ≤ b)
    (exclude : ∀ i, rank i < rank chosen → Lower (family i) x (b + 1)) :
    reaches (family chosen) x b ∧
      ∀ i, reaches (family i) x b → rank chosen ≤ rank i := by
  refine ⟨⟨w, hit, fits⟩, ?_⟩
  rintro i ⟨n, ok, size⟩
  exact Nat.le_of_not_lt fun lt => Nat.not_le_of_lt
    (Nat.lt_succ_of_le size) (exclude i lt n ok)

theorem extensionGain (embed : Translation L U 0)
    (old : Optimal L x l) (new : Optimal U x u) :
    u ≤ l ∧ (0 < l - u ↔ ∃ n, Valid U x n ∧ n < l) := by
  refine ⟨extension embed old.1 new, fun h => ⟨u, new.1, by omega⟩, ?_⟩
  rintro ⟨n, ok, lt⟩
  have := new.2 n ok
  omega

namespace Examples
-- Synthetic prices. Neither single feature helps, both together save a
-- byte, and choosing the expensive description wastes another byte.
def menu (features : Nat) : Language Bool Unit where
  read := fun _ => some ()
  cost := fun d => if d then 4 else if features < 2 then 3 else 2

def includeBoth : Translation (menu 0) (menu 2) 0 where
  send := id
  correct := fun _ _ h => h
  bound := by intro d; cases d <;> decide

theorem best (k : Nat) : Optimal (menu k) () (if k < 2 then 3 else 2) := by
  refine ⟨⟨false, rfl, rfl⟩, ?_⟩
  rintro _ ⟨d, _, rfl⟩
  cases d <;> simp [menu] <;> split <;> decide

example : 4 - 2 = (4 - 3) + (3 - 2) :=
  splitRegret (m := 4) ⟨true, rfl, rfl⟩ (best 0) includeBoth (best 2)

example : 4 - 3 ≤ 4 - 2 ∧ (4 ≤ 2 → ¬ 3 < 4) :=
  relaxationCap includeBoth (best 2).2 4 (best 0).1

example : ∃ d, (menu 2).read d = some () ∧ (menu 2).cost d = 2 ∧
    ∃ i ∈ [true, false], ¬ (i = true → d = true) := by
  apply necessary (L := menu 2) (b := 3) [true, false]
    (fun i d => i = true → d = true) _ (best 2).1 (by decide)
  intro d _ rules
  have hd : d = true := rules true (by simp) rfl
  subst d
  decide

def fixed (n : Nat) (h : 2 ^ n + 2 ^ n ≤ 2 ^ (n + n)) : Forecast :=
  ⟨fun _ _ => n, fun _ => h⟩

example : Valid (menu 0) () 4 ∧ 3 < 4 ∧ ¬ Optimal (menu 0) () 4 :=
  residualWin (fixed 17 (by decide)) (fixed 1 (by decide))
    [true] 15 23 ⟨true, rfl, rfl⟩ (best 0).1 rfl rfl (by decide)

example : reaches (menu 2) () 2 ∧ ∀ i, reaches (menu i) () 2 → 2 ≤ i := by
  apply leastExtension menu id 2 (best 2).1 (by decide)
  intro i hi
  have h := (best i).2
  simpa [show i < 2 from hi] using h

end Examples
end MinArc.Regret
