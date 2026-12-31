import Std
namespace Intervals
-- A path of prefix sums is specified up to an additive constant.
abbrev Path := Nat → Int
def bit (p : Path) (i : Nat) := p (i+1) - p i
def binary (n : Nat) (p : Path) := ∀ i, i<n → 0 ≤ bit p i ∧ bit p i ≤ 1

-- At a run boundary one can change just this prefix value and keep all
-- increments binary. This includes the first and last vertex.
def turn (n : Nat) (p : Path) (i : Nat) : Bool :=
  decide (i=0 ∨ i=n ∨ bit p (i-1) ≠ bit p i)

def points (n : Nat) (p : Path) := (List.range (n+1)).filter (turn n p)
def runs (n : Nat) (p : Path) := (points n p).length - 1

theorem perturb (p : Path) (n i : Nat) (hn : n>0) (ok : binary n p)
    (mem : i ∈ points n p) :
    ∃ t : Path, binary n t ∧ (∀ j, j ≠ i → t j = p j) ∧
       ∃ a, a < n ∧ bit t a ≠ bit p a := by
  simp [points,turn] at mem
  let v : Int := if (i=0 ∧ bit p i=1) ∨ (i>0 ∧ bit p (i-1)=0) then 1 else -1
  have nz : v ≠ 0 := by unfold v; split <;> decide
  let t : Path := fun j => if j=i then p j+v else p j
  have away : ∀ j, j≠i → t j=p j := by intro j h; simp [t,h]
  have up : i<n → bit t i = bit p i-v := by
    intro _
    simp [bit,t]
    omega
  have down : 0<i → bit t (i-1) = bit p (i-1)+v := by
    intro h
    unfold bit
    rw [Nat.sub_add_cancel h,away (i-1) (by omega)]
    simp [t]
    omega
  refine ⟨t,?_,away,?_⟩
  · intro j hj
    have bj := ok j hj
    by_cases e : j=i
    · subst j
      rw [up hj]
      by_cases z : i=0
      · unfold v; split <;> omega
      have := ok (i-1) (by omega)
      unfold v; split <;> omega
    by_cases e' : j+1=i
    · have h : j=i-1 := by omega
      rw [h,down (by omega)]
      rw [h] at bj
      unfold v; split <;> omega
    unfold bit
    rw [away _ e',away _ e]
    exact bj
  · by_cases z : i=0
    · exact ⟨i,by omega,by rw [up (by omega)]; omega⟩
    · exact ⟨i-1,by omega,by rw [down (by omega)]; omega⟩

theorem cardinal (a b : List Nat) (h : a.Nodup) (inc : ∀ x ∈ a, x ∈ b) :
    a.length ≤ b.length := by
  induction a generalizing b with
  | nil => simp
  | cons x xs ih =>
    rw [List.nodup_cons] at h
    have xb := inc x (by simp)
    have s : ∀ y ∈ xs, y ∈ b.erase x := by
      intro y hy
      have ne : y ≠ x := by rintro rfl; exact h.1 hy
      exact (List.mem_erase_of_ne ne).mpr (inc y (by simp [hy]))
    have l := ih (b.erase x) h.2 s
    rw [List.length_erase_of_mem xb] at l
    cases b with
    | nil => simp at xb
    | cons => simp at l ⊢; omega

abbrev Interval := Nat × Nat
def endpoints (qs : List Interval) := qs.flatMap fun z => [z.1,z.2]
theorem size (qs : List Interval) : (endpoints qs).length = 2*qs.length := by
  induction qs with
  | nil => rfl
  | cons z zs ih => simp [endpoints] at ih ⊢; omega

-- Even exact counts cannot distinguish the perturbation. A rounded
-- count can't provide more information than its exact counterpart.
theorem lower (n : Nat) (p : Path) (qs : List Interval) (hn : 0<n)
    (ok : binary n p)
    (unique : ∀ t, binary n t → (∀ z ∈ qs, t z.2-t z.1=p z.2-p z.1) →
      ∀ a, a<n → bit t a=bit p a) :
    runs n p / 2 + 1 ≤ qs.length := by
  have cover : ∀ i ∈ points n p, i ∈ endpoints qs := by
    intro i hi
    apply Classical.byContradiction
    intro missing
    obtain ⟨t,bt,away,a,ha,diff⟩ := perturb p n i hn ok hi
    apply diff
    apply unique t bt _ a ha
    intro z hz
    have nz : z.1 ≠ i ∧ z.2 ≠ i := by
      constructor <;> intro h <;> apply missing <;> unfold endpoints <;>
        apply List.mem_flatMap.mpr <;> exact ⟨z,hz,by simp [h]⟩
    rw [away _ nz.1,away _ nz.2]
  have nd : (points n p).Nodup := List.Pairwise.filter _ List.nodup_range
  have c := cardinal _ _ nd cover
  rw [size] at c
  have pos : 0 ∈ points n p := by simp [points,turn]
  have h : (points n p).length > 0 := List.length_pos_of_mem pos
  unfold runs
  omega

-- Orient the first bit as zero. Certifying each one-run as full and the
-- whole interval as having at most their combined length forces all gaps.
theorem fillGaps (inRuns outside total declared : Nat)
    (partition : total=inRuns+outside) (full : inRuns=declared)
    (cap : total≤declared) : outside=0 := by omega

theorem constructionCost (r : Nat) (ones : Nat)
    (alternating : r=2*ones ∨ r=2*ones+1) : ones+1 = r/2+1 := by omega
end Intervals
