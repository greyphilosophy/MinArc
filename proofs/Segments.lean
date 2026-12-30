import proofs.Bank

/-!
The recurrence operates on the bytes before lossless entropy coding. The DP
takes as input a fixed menu of measured records, including their payloads.
Neither zlib nor the code that proposes boundaries is part of this model.
-/
namespace MinArc.Segments

abbrev Bytes := List UInt8

inductive Law where
  | previous
  | pair
  | triple

def depth : Law → Nat
  | .previous => 1
  | .pair => 2
  | .triple => 3

structure Rule where
  law : Law
  lag : Nat
  backward : Bool

def Rule.seeds (r : Rule) := depth r.law * r.lag

-- History is most recent first. The byte at distance w has index w - 1.
def predict (r : Rule) (history : Bytes) : UInt8 :=
  if history.length < r.seeds then 0
  else
    let prior := fun k => history.getD (k * r.lag - 1) 0
    match r.law with
    | .previous => prior 1
    | .pair => prior 1 + prior 2
    | .triple => prior 1 + prior 3 - prior 2

-- A lane has two positive predictor taps and one negative tap, with
-- absent taps zero. A bias of 512 avoids borrowing from neighboring lanes.
def biased (x a b c : UInt8) := x.toNat + 512 + c.toNat - (a.toNat + b.toNat)

theorem laneRange (x a b c : UInt8) :
    2 ≤ biased x a b c ∧ biased x a b c ≤ 1022 := by
  unfold biased
  have hx := x.toNat_lt
  have ha := a.toNat_lt
  have hb := b.toNat_lt
  have hc := c.toNat_lt
  omega

theorem laneByte (x a b c : UInt8) :
    biased x a b c % 256 = (x - (a + b - c)).toNat := by
  unfold biased
  have hx := x.toNat_lt
  have ha := a.toNat_lt
  have hb := b.toNat_lt
  have hc := c.toNat_lt
  simp only [UInt8.toNat_sub, UInt8.toNat_add]
  omega

def residual (r : Rule) : Bytes → Bytes → Bytes
  | _, [] => []
  | h, x :: xs => (x - predict r h) :: residual r (x :: h) xs

def replay (r : Rule) : Bytes → Bytes → Bytes
  | _, [] => []
  | h, e :: es =>
    let x := e + predict r h
    x :: replay r (x :: h) es

theorem seeded (r : Rule) (h xs : Bytes) (n : Nat)
    (enough : h.length + n ≤ r.seeds) :
    (residual r h xs).take n = xs.take n := by
  induction n generalizing h xs with
  | zero => simp
  | succ n ih =>
    cases xs with
    | nil => simp [residual]
    | cons x xs =>
      have zero : predict r h = 0 := if_pos (by omega)
      have room : (x :: h).length + n ≤ r.seeds := by simp only [List.length_cons]; omega
      simp [residual, zero, ih (x :: h) xs room]

theorem replayResidual (r : Rule) (h xs : Bytes) :
    replay r h (residual r h xs) = xs := by
  induction xs generalizing h with
  | nil => rfl
  | cons x xs ih => simp [residual, replay, UInt8.sub_add_cancel, ih]

def orient (r : Rule) (xs : Bytes) := if r.backward then xs.reverse else xs
def correct (r : Rule) (xs : Bytes) := residual r [] (orient r xs)
def expand (r : Rule) (es : Bytes) := orient r (replay r [] es)

-- The seed bytes can come from either end, including a short final region.
theorem seedPrefix (r : Rule) (xs : Bytes) :
    (correct r xs).take r.seeds = (orient r xs).take r.seeds :=
  seeded r [] (orient r xs) r.seeds (by simp)

theorem inverse (r : Rule) (xs : Bytes) : expand r (correct r xs) = xs := by
  rw [expand, correct, replayResidual]
  unfold orient
  split <;> simp

-- Every segment starts with fresh history. Different segments may select
-- different predictors, widths, directions and boundaries.
theorem reassemble (parts : List (Rule × Bytes)) :
    (parts.map (fun (r,xs) => expand r (correct r xs))).flatten =
      (parts.map Prod.snd).flatten := by
  simp [inverse]

-- The 5-byte record header is charged on every transition. For recurrence
-- payloads, the deflated residual includes the seeds, the lag is separate.
inductive Record where
  | plain (payload : Nat)
  | recurrence (rule : Rule) (deflated : Nat)

def Record.bytes : Record → Nat
  | .plain n => 5 + n
  | .recurrence _ n => 5 + 1 + n

-- Indices name positions in an increasing list of candidate boundaries.
-- Each endpoint j+1 has a mandatory direct option from 0. Its other options
-- may start at any i ≤ j, even 0, and may share start and end boundaries.
structure Menu where
  direct : Nat → Record
  choices : (j : Nat) → List (Fin (j+1) × Record)

inductive Path (m : Menu) : Nat → Nat → Prop where
  | empty : Path m 0 0
  | direct (j : Nat) : Path m (j+1) (m.direct j).bytes
  | extend {j : Nat} {a : Fin (j+1) × Record} {k : Nat} :
      a ∈ m.choices j → Path m a.1.val k → Path m (j+1) (k + a.2.bytes)

def best (m : Menu) : Nat → Nat
  | 0 => 0
  | j+1 => Bank.cheapest (m.direct j).bytes
      ((m.choices j).map fun a => best m a.1.val + a.2.bytes)
termination_by n => n
decreasing_by exact a.1.isLt

theorem optimal (m : Menu) (n : Nat) :
    Path m n (best m n) ∧ ∀ k, Path m n k → best m n ≤ k := by
  induction n using Nat.strongRecOn with
  | ind n ih =>
    cases n with
    | zero =>
      rw [best]
      exact ⟨.empty, fun _ _ => Nat.zero_le _⟩
    | succ j =>
      rw [best]
      obtain ⟨mem, lb⟩ := Bank.minimum (m.direct j).bytes
        ((m.choices j).map fun a => best m a.1.val + a.2.bytes)
      constructor
      · rcases List.mem_cons.mp mem with h | h
        · rw [h]
          exact .direct _
        · obtain ⟨a,ha,e⟩ := List.mem_map.mp h
          rw [← e]
          exact .extend ha (ih a.1.val a.1.isLt).1
      · intro k path
        cases path with
        | direct => exact lb _ (List.mem_cons_self ..)
        | @extend _ a k ha prev =>
          apply Nat.le_trans (lb _ (List.mem_cons_of_mem _ (List.mem_map_of_mem ha)))
          exact Nat.add_le_add_right ((ih _ a.1.isLt).2 k prev) _

end MinArc.Segments
