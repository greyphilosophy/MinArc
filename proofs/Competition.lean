import proofs.Optimize

namespace MinArc.Competition
open MinArc.Joint MinArc.Optimize MinArc.Knowledge MinArc.V1

-- A bound under free setup remains valid at any nonnegative overhead.
def payload (p : Plan) := (p.map Choice.localCost).sum

theorem floor_all {m : Menu} {k : Nat} (lb : Bound [] m k)
    {p : Plan} (ok : fitsMenu m p) (extra : Nat) : k + extra ≤ payload p + extra := by
  have h := lb p ok
  simp [pay, charge] at h
  exact Nat.add_le_add_right h extra

-- A candidate is represented to tolerance d if some menu plan matches its
-- payload to within d bytes or does better. No assumption about its syntax.
def Covered (m : Menu) (r d : Nat) :=
  ∃ p, fitsMenu m p ∧ payload p ≤ r + d

theorem outside {m : Menu} {k target r overhead d : Nat} (lb : Bound [] m k)
    (win : r + overhead ≤ target) (small : target + d < k + overhead) :
    ¬ Covered m r d := by
  rintro ⟨p,hp,le⟩
  have := floor_all lb hp 0
  omega

-- This gives a way to transfer a bound to an entire family when a
-- translation to menu plans with bounded expansion has actually been proved.
theorem transfer {α : Type} {m : Menu} {k d : Nat} (lb : Bound [] m k)
    (r extra : α → Nat) (translate : ∀ a, Covered m (r a) d) (a : α) :
    k + extra a ≤ r a + extra a + d := by
  obtain ⟨p,hp,le⟩ := translate a
  have := floor_all lb hp 0
  omega

abbrev overhead (x : Bill) := x.stored + x.generator + x.framing
abbrev Efficient (a b : Bill) :=
  (a.residual : Int) - b.residual > (overhead b : Int) - overhead a

theorem efficient_iff (a b : Bill) : Efficient a b ↔ b.total < a.total := by
  unfold Efficient overhead Bill.total
  omega

-- Even perfect relabeling of a residual as generator code cannot help.
theorem relabel (a : Recipe) : ¬ Efficient a.bill a.absorb.bill := by
  rw [efficient_iff, (absorb_spec a).2.2]
  exact Nat.lt_irrefl _

-- Four measured costs on the same input. This allows predictor interactions.
abbrev Quartet (base a b both : Nat) := base ≤ a ∧ base ≤ b ∧ both < base

theorem interaction (base a b both : Nat) (ha : base ≤ a) (hb : base ≤ b) :
    Quartet base a b both ↔
    (a : Int) + b - base - both > (a - base : Nat) + (b - base : Nat) := by
  unfold Quartet
  omega

-- Fixed prediction, equal lengths, full-byte XOR differences.
def diff (p x : Bytes) : Bytes := List.zipWith (fun a b => a ^^^ b) p x

def fixup (p e : Bytes) : Option Bytes :=
  if p.length = e.length then some (diff p e) else none

private theorem xor_twice (a b : UInt8) : a ^^^ (a ^^^ b) = b := by
  simp [← UInt8.xor_assoc]

theorem invert (p x : Bytes) (h : p.length = x.length) :
    (diff p x).length = p.length ∧ diff p (diff p x) = x := by
  induction p generalizing x with
  | nil => cases x <;> simp_all [diff]
  | cons a p ih =>
    cases x with
    | nil => simp at h
    | cons b x =>
      simp only [List.length_cons, Nat.succ.injEq] at h
      obtain ⟨l,e⟩ := ih x h
      simp [diff] at l e ⊢
      simp [xor_twice, e, h]

theorem unique_error (p x e : Bytes) (h : p.length = x.length) :
    fixup p e = some x ↔ e = diff p x := by
  constructor
  · unfold fixup
    split
    · rename_i he
      intro ok
      rw [← Option.some.inj ok, (invert p e he).2]
    · simp
  · rintro rfl
    simp [fixup, (invert p x h).1, (invert p x h).2]

def correct (p wire : Bytes) : Option Bytes := (decode wire).bind (fixup p)

theorem residual_price (p x : Bytes) (h : p.length = x.length) (fee target : Nat) :
    (∃ w, correct p w = some x ∧ fee + w.length ≤ target) ↔
      fee + minLength (diff p x) ≤ target := by
  obtain ⟨⟨w,dec,len⟩,bound⟩ := exact_length (diff p x)
  constructor
  · rintro ⟨v,ok,cap⟩
    unfold correct at ok
    cases he : decode v with
    | none => simp [he] at ok
    | some e =>
      rw [he, Option.some_bind] at ok
      have := bound v (he.trans (congrArg some ((unique_error p x e h).mp ok)))
      omega
  · intro cap
    refine ⟨w, ?_, by omega⟩
    rw [correct, dec, Option.some_bind, unique_error p x _ h]

#print axioms floor_all
#print axioms transfer
#print axioms outside
#print axioms efficient_iff
#print axioms relabel
#print axioms interaction
#print axioms residual_price
end MinArc.Competition

namespace MinArc.Competition
open MinArc.Joint MinArc.Optimize MinArc.V1

-- Inclusion-exclusion on setup IDs. Repeating a reference does not add a fee.
def overlap (f : Fees) (a b : Choice) :=
  (f.map fun (v,i) => if uses a i && uses b i then v else 0).sum

theorem union_cost (f : Fees) (a b : Choice) :
    pay f [a,b] + overlap f a b = pay f [a] + pay f [b] := by
  have h : charge f [a,b] + overlap f a b = charge f [a] + charge f [b] := by
    induction f with
    | nil => rfl
    | cons e f ih =>
      rcases e with ⟨v,i⟩
      unfold charge overlap at *
      simp only [List.map_cons, List.sum_cons, List.any_cons, List.any_nil] at *
      cases ha : uses a i <;> cases hb : uses b i <;> simp [ha,hb] at * <;> omega
  simp only [pay, List.map_cons, List.map_nil, List.sum_cons, List.sum_nil]
  omega

theorem shared_threshold (f : Fees) (a b : Choice) (x y : Nat)
    (ha : x ≤ pay f [a]) (hb : y ≤ pay f [b]) :
    pay f [a,b] < x + y ↔ (pay f [a] - x) + (pay f [b] - y) < overlap f a b := by
  have := union_cost f a b
  omega

-- Any successful new V1 correction inside budget must cross the menu gap.
theorem correction_gap {m : Menu} {k fee target d : Nat} (lb : Bound [] m k)
    (p x w : Bytes) (h : p.length = x.length) (ok : correct p w = some x)
    (win : fee + w.length ≤ target) (small : target + d < k + fee) :
    ¬ Covered m (minLength (diff p x)) d := by
  have cap := (residual_price p x h fee target).mp ⟨w,ok,win⟩
  exact outside lb (by omega : minLength (diff p x) + fee ≤ target) small

#print axioms shared_threshold
#print axioms correction_gap
end MinArc.Competition

namespace MinArc.Competition
open MinArc.Joint MinArc.V1

-- Two fixed predictions may share structure in their corrections.
def repairPair (p q w : Bytes) : Option (Bytes × Bytes) := do
  let (a,b) ← readPair w
  let x ← fixup p a
  let y ← fixup q b
  return (x,y)

theorem pair_errors {p q x y w : Bytes} (hx : p.length = x.length)
    (hy : q.length = y.length) :
    repairPair p q w = some (x,y) ↔ readPair w = some (diff p x, diff q y) := by
  unfold repairPair
  cases h : readPair w with
  | none => simp
  | some ab =>
    rcases ab with ⟨a,b⟩
    change ((fixup p a).bind fun u => (fixup q b).bind fun v => some (u,v)) = some (x,y) ↔ _
    rw [Option.some.injEq, Prod.mk.injEq,
        ← unique_error p x a hx, ← unique_error q y b hy]
    cases fixup p a <;> cases fixup q b <;> simp

theorem pair_savings {p q x y : Bytes} (hx : p.length = x.length)
    (hy : q.length = y.length) :
    (∃ w, repairPair p q w = some (x,y) ∧
      w.length < minLength (diff p x) + minLength (diff q y)) ↔
      (header (diff p x).length).length + minLength (diff p x ++ diff q y) <
        minLength (diff p x) + minLength (diff q y) := by
  simp only [pair_errors hx hy]
  exact break_even _ _

theorem repeated_error {p q x y : Bytes} (hx : p.length = x.length)
    (hy : q.length = y.length) (n b : UInt8) (lo : 3 ≤ n.toNat)
    (hi : n.toNat < 255) (nz : b ≠ 0)
    (first : diff p x = scan 0 (List.replicate n.toNat b))
    (same : diff q y = diff p x) :
    ∃ w, repairPair p q w = some (x,y) ∧ w.length ≤ 7 ∧
      7 < minLength (diff p x) + minLength (diff q y) := by
  refine ⟨bestPair (diff p x) (diff q y), (pair_errors hx hy).mpr
    (bestPair_spec _ _).1, ?_⟩
  rw [same, first]
  exact sharing_wins n b lo hi nz

#print axioms pair_savings
#print axioms repeated_error
end MinArc.Competition
