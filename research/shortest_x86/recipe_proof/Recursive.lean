import Std

namespace Recursive
-- Bits 0..3 select a rate. Bits 4..6 exchange three pairs of contexts.
abbrev Key := Fin 128
inductive Recipe where
  | seed
  | flip (bit : Fin 7) (body : Recipe)
  | compose (left right : Recipe)
  | expandReader (body : Recipe)

def combine (a b : Key) : Key := ⟨(a.val ^^^ b.val) % 128, Nat.mod_lt _ (by decide)⟩

def normalize : Recipe → Key
  | .seed => 0
  | .flip bit body => combine (normalize body) (Fin.ofNat' 128 (2^bit.val))
  | .compose a b => combine (normalize a) (normalize b)
  | .expandReader p => normalize p

def expanded : Recipe → Bool
  | .seed => false
  | .flip _ body => expanded body
  | .compose a b => expanded a || expanded b
  | .expandReader _ => true

def synth (n : Nat) (k : Key) : Recipe :=
  match n with
  | 0 => .seed
  | i+1 => if k.val.testBit i then .flip (Fin.ofNat' 7 i) (synth i k) else synth i k

def canonical (k : Key) := synth 7 k
set_option maxRecDepth 4096 in
set_option maxHeartbeats 4000000 in
theorem reachable : ∀ k : Key, normalize (canonical k) = k := by decide

def fixed := 493661 + 61369
def charge (packed : Key → Nat) (p : Recipe) :=
  fixed + packed (normalize p) + if expanded p then 18 else 0

theorem plain : ∀ n k, expanded (synth n k) = false := by
  intro n k
  induction n with
  | zero => rfl
  | succ n ih => simp only [synth]; split <;> simp [expanded, ih]

theorem dominates (packed : Key → Nat) (p : Recipe) :
    charge packed (canonical (normalize p)) ≤ charge packed p := by
  unfold charge
  rw [reachable]
  simp [canonical, plain]

def settings (k : Key) : Nat × Nat :=
  let i := k.val % 16
  (if i % 2 == 0 then 115+i else 115-(i+1), k.val / 16)

def menu (jobs : List Key) := jobs.map fun k =>
  [k.val, (normalize (canonical k)).val, (settings k).1, (settings k).2]
end Recursive
