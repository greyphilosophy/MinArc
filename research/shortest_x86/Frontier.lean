import Std

namespace Frontier

-- Calibrate the probability of the less likely bit, then restore the
-- original polarity. There are 4096 legal levels and no ambiguous ties.
def flip (p : Nat) := 4095-p

theorem involution (p : Nat) (hp : p < 4096) : flip (flip p) = p := by
  unfold flip
  omega

def warp (p offset slope : Nat) :=
  if 0 < p ∧ p < 6 then p+offset
  else if p ≥ 64 then p-p*(2048-p)/2^slope else p

theorem warpBound (p offset slope : Nat) (hp : p ≤ 2047) (ho : offset ≤ 2) :
    warp p offset slope ≤ 2047 := by
  unfold warp
  split
  · omega
  · split
    · exact Nat.le_trans (Nat.sub_le _ _) hp
    · exact hp

theorem polarity (p : Nat) (hp : p < 4096) :
    (if 2048 ≤ p then flip p else p) ≤ 2047 := by
  unfold flip
  split <;> omega

-- An update after a decoded label preserves the entire subsequent state
-- by induction. The teacher continues to receive labels, not adjusted odds.
def train {S : Type} (step : S → Bool → S) (s : S) (xs : List Bool) :=
  xs.foldl step s

theorem sameState {S : Type} (step : S → Bool → S) (s : S) (xs : List Bool)
    (encode decode : Bool → Bool) (inverse : ∀ y, decode (encode y) = y) :
    train step s ((xs.map encode).map decode) = train step s xs := by
  simp [List.map_map, Function.comp_def, inverse]

-- Row zero always reconstructs the previous certified program. The
-- generated table includes all choices, including unsuccessful ones.
structure Row where
  id : Nat
  main : Nat
  geo : Nat
  pic : Nat
  reader : Nat
  bootstrap : Nat
  file : Nat

def bytes (r : Row) := r.main + 5702 + r.geo + r.pic + r.reader + r.bootstrap

def admissible (size : Nat) (rows : List Row) (p : Fin size) (n : Nat) :=
  ∃ r ∈ rows, r.id = p.val ∧ r.file = n

def check (rows : List Row) (size i n previous : Nat) :=
  (rows.map Row.id == List.range size) && decide (n ≤ previous ∧ i < size) &&
  rows.all (fun r => decide (r.file = bytes r ∧ n ≤ r.file ∧
    (r.id = i → r.file = n) ∧ (r.id = 0 → r.file = previous)))

def Minimum {P : Type} (prices : P → Nat → Prop) (n : Nat) :=
  (∃ p, prices p n) ∧ (∀ p, ∃ c, prices p c) ∧ (∀ p c, prices p c → n ≤ c)

theorem minimum (rows : List Row) (size i n previous : Nat)
    (ok : check rows size i n previous = true) :
    n ≤ previous ∧ Minimum (admissible size rows) n := by
  simp only [check,Bool.and_eq_true,beq_iff_eq,List.all_eq_true,decide_eq_true_eq] at ok
  obtain ⟨⟨ids,hprev,hi⟩,valid⟩ := ok
  have present (p : Fin size) : ∃ r ∈ rows, r.id = p.val := by
    have m := List.mem_range.mpr p.isLt
    rw [← ids] at m
    exact List.mem_map.mp m
  obtain ⟨r,hr,hk⟩ := present ⟨i,hi⟩
  refine ⟨hprev,⟨⟨i,hi⟩,r,hr,hk,(valid r hr).2.2.1 hk⟩,?_,?_⟩
  · intro p
    obtain ⟨a,ha,he⟩ := present p
    exact ⟨_,a,ha,he,rfl⟩
  · rintro p c ⟨a,ha,_,rfl⟩
    exact (valid a ha).2.1

def union {A B : Type} (old : A → Nat → Prop) (new : B → Nat → Prop) :
    Sum A B → Nat → Prop
  | .inl a => old a
  | .inr b => new b

theorem expand {A : Type} {old : A → Nat → Prop} {previous : Nat}
    {rows : List Row} {size i n : Nat}
    (earlier : Minimum old previous)
    (ok : check rows size i n previous = true) :
    Minimum (union old (admissible size rows)) n := by
  obtain ⟨hle,⟨w,hw⟩,covered,bound⟩ := minimum rows _ _ _ _ ok
  refine ⟨⟨.inr w,hw⟩,?_,?_⟩
  · rintro (p|p)
    · exact earlier.2.1 p
    · exact covered p
  · rintro (p|p) c h
    · exact Nat.le_trans hle (earlier.2.2 p c h)
    · exact bound p c h

end Frontier
