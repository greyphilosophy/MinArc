import Std

namespace Partition

-- Stable split for a discovery rule chosen by the encoder. The same rule
-- is regenerated from the charged parameters on the receiving side.
def split (rule : Nat → Bool) (i : Nat) : List UInt8 → List UInt8 × List UInt8
  | [] => ([], [])
  | b :: xs =>
    let p := split rule (i+1) xs
    if rule i then (b :: p.1,p.2) else (p.1,b :: p.2)

def weave (rule : Nat → Bool) (i : Nat) (n : Nat)
    (l r : List UInt8) : Option (List UInt8) :=
  match n with
  | 0 => if l.isEmpty && r.isEmpty then some [] else none
  | k+1 =>
    if rule i then
      match l with
      | [] => none
      | b::bs => (weave rule (i+1) k bs r).map (b :: ·)
    else
      match r with
      | [] => none
      | b::bs => (weave rule (i+1) k l bs).map (b :: ·)

theorem stable (rule : Nat → Bool) (i : Nat) (xs : List UInt8) :
    weave rule i xs.length (split rule i xs).1 (split rule i xs).2 = some xs := by
  induction xs generalizing i with
  | nil => rfl
  | cons x xs ih =>
    cases h : rule i <;> simp [split,weave,h,ih]

-- A prefix from another file can share a stream with the extracted lane.
theorem crossFile (a geo : List UInt8) (rule : Nat → Bool) :
    let lane := (split rule 0 geo).1
    let stream := a ++ lane
    stream.take a.length = a ∧
    weave rule 0 geo.length (stream.drop a.length) (split rule 0 geo).2 = some geo := by
  simp [stable]

-- A causal predictor can select any earlier reconstructed byte as its
-- delta reference. The state may include strides, offsets and file tags.
variable {S : Type}
def delta (p : S → UInt8) (step : S → UInt8 → S) (s : S) : List UInt8 → List UInt8
  | [] => []
  | b::bs => (b - p s) :: delta p step (step s b) bs

def restore (p : S → UInt8) (step : S → UInt8 → S) (s : S) : List UInt8 → List UInt8
  | [] => []
  | d::ds =>
    let b := d + p s
    b :: restore p step (step s b) ds

theorem inverse (p : S → UInt8) (step : S → UInt8 → S) (s : S) (xs : List UInt8) :
    restore p step s (delta p step s xs) = xs := by
  induction xs generalizing s with
  | nil => rfl
  | cons b bs ih => simp [restore,delta,UInt8.sub_add_cancel,ih]

theorem share (step : S → UInt8 → S) (init : S) (file lane : List UInt8) :
    (file ++ lane).foldl step init = lane.foldl step (file.foldl step init) :=
  List.foldl_append

structure Price where
  payload : Nat
  metadata : Nat
  machine : Nat

def Price.total (p : Price) := p.payload + p.metadata + p.machine

theorem payForMachine (a b : Price) :
    b.total < a.total ↔
    b.payload + (b.machine + b.metadata) < a.payload + (a.machine + a.metadata) := by
  unfold Price.total
  omega

-- Joint optimization. Every admissible pair is covered by its reader's
-- minimum, and every reader's minimum is covered by the global choice.
theorem joint {Cut Model : Type} (cost : Cut → Model → Nat)
    (best : Model → Cut) (m : Model)
    (per : ∀ c d, cost (best d) d ≤ cost c d)
    (overall : ∀ d, cost (best m) m ≤ cost (best d) d) :
    ∀ c d, cost (best m) m ≤ cost c d :=
  fun c d => Nat.le_trans (overall d) (per c d)

def cert (xs : List Nat) (price : Nat) :=
  xs.contains price && xs.all fun n => decide (price ≤ n)

theorem least (xs : List Nat) (price : Nat) (h : cert xs price = true) :
    price ∈ xs ∧ ∀ n ∈ xs, price ≤ n := by
  simpa [cert,List.all_eq_true] using h

end Partition
