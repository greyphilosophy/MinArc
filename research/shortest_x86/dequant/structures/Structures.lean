import Arithmetic

/- Exact models for the five forecast components. Algebraic identities here
   concern integers (or numerator identities after clearing a common scale).
   They are independent of the numerical fidelity of the floating-point port. -/
namespace MinArc.Structures
open MinArc.Dequant.Arithmetic

namespace Hankel
abbrev Row := List Nat

-- All histories with the same compressed state share the same row of a
-- next-symbol model when the rest of the decoded context agrees.
def address (group c : Nat) := 24064 + group * 256 + c

theorem safe (s p : Nat) (hs : s < 8) (hp : p < 256) :
    24064 ≤ address s p ∧ address s p < 26112 := by
  unfold address
  omega

theorem reuse (g : Nat → Nat) (h k p : Nat) (shared : g h = g k) :
    address (g h) p = address (g k) p := by rw [shared]

-- A finite Hankel block counts overlapping concatenations of a six-bit
-- past and a three-bit continuation. The continuation is used for fitting,
-- never for looking up the current prediction.
def smooth (xs : Row) : Row :=
  xs.map fun n => (n+1)*65536 / (xs.sum+8)

def distance (a b : Row) : Nat :=
  (List.zipWith (fun x y => ((x-y)+(y-x))^2) a b).sum

def nearest (v : Row) (reps : List Row) (i : Nat) : Bool :=
  match reps[i]? with
  | none => false
  | some x => reps.all fun y => decide (distance v x ≤ distance v y)

theorem nearestSound {v : Row} {reps : List Row} {i : Nat}
    (ok : nearest v reps i = true) :
    ∃ x, reps[i]? = some x ∧ ∀ y ∈ reps, distance v x ≤ distance v y := by
  unfold nearest at ok
  cases h : reps[i]? with
  | none => simp [h] at ok
  | some x =>
    refine ⟨x,rfl,?_⟩
    simpa [h, List.all_eq_true] using ok
end Hankel

namespace LowRank
def entry (u v : Int) := u * (1+v)

-- Every 2x2 minor vanishes, regardless of the number of prior updates.
theorem rankAtMostOne (x y u v : Int) :
    entry x u * entry y v = entry x v * entry y u := by
  unfold entry
  ac_rfl

-- Both gradients use the same snapshot. Clipping is a subsequent projection.
theorem update (u v g : Int) :
    entry (u + g*(1+v)) (v + g*u) =
    entry u v + (g*(1+v))*(1+v) + (u+g*(1+v))*(g*u) := by
  unfold entry
  rw [← Int.add_assoc 1 v, Int.mul_add, Int.add_mul]
end LowRank

namespace Sparse
def sign (b : Bool) : Int := if b then -1 else 1

theorem product (b c : Bool) : sign (b ^^ c) = sign b * sign c := by
  cases b <;> cases c <;> decide

-- The address is formed before reading the current outcome.
theorem keyBound (past misses : Nat) :
    (misses%256)*4096 + past%4096 < 1048576 := by omega

theorem bounds (parity localKey : Nat) (h : parity < 8) (k : localKey < 256) :
    26112 ≤ 26112 + parity*256 + localKey ∧ 26112 + parity*256 + localKey < 28160 := by
  omega

theorem split (x y : Int) (neg : Bool) :
    x + sign neg * y = if neg then x-y else x+y := by
  cases neg <;> simp [sign] <;> omega

theorem difference (p n : Int) :
    (p+n)+(p-n) = 2*p ∧ (p+n)-(p-n) = 2*n := by omega
end Sparse

namespace Train
structure V where
  x : Int
  y : Int

structure M where
  p : Int
  q : Int
  r : Int
  s : Int

def dot (a b : V) := a.x*b.x + a.y*b.y
def right (b : M) (c : V) := V.mk (b.p*c.x+b.q*c.y) (b.r*c.x+b.s*c.y)
def left (a : V) (b : M) := V.mk (a.x*b.p+a.y*b.r) (a.x*b.q+a.y*b.s)

theorem regroup (a : V) (b : M) (c : V) :
    dot a (right b c) = dot (left a b) c := by
  simp only [dot,left,right,Int.mul_add,Int.add_mul]
  ac_rfl

-- Unit-step finite differences give the factors used for an adaptive update.
theorem perturb (a c : V) (b : M) (g : Int) :
    dot a (right {b with p := b.p+g} c) =
      dot a (right b c) + g*a.x*c.x := by
  simp only [dot,right,Int.add_mul,Int.mul_add]
  ac_rfl
end Train

namespace Born
def norm (x y : Int) := x*x + y*y

theorem constructive (a b r s : Int) :
    norm (a+r) (b+s) - norm (a-r) (b-s) = 4*(a*r+b*s) := by
  simp only [norm,Int.add_mul,Int.mul_add,Int.sub_mul,Int.mul_sub,
    Int.mul_comm r a,Int.mul_comm s b]
  omega

theorem energy (a b r s : Int) :
    norm (a+r) (b+s) + norm (a-r) (b-s) = 2*(norm a b+norm r s) := by
  simp only [norm,Int.add_mul,Int.mul_add,Int.sub_mul,Int.mul_sub]
  omega

-- Multiply the energies by four to represent the one-quarter floor.
def mass (x y : Int) : Nat := 4*(norm x y).natAbs + 1

theorem interior (u v : Nat) (a b r s : Int) (hu : 0 < u) (hv : 0 < v) :
    0 < u*mass (a+r) (b+s) ∧
    u*mass (a+r) (b+s) < u*mass (a+r) (b+s) + v*mass (a-r) (b-s) := by
  have h : ∀ x y, 0 < mass x y := fun x y => Nat.succ_pos _
  exact ⟨Nat.mul_pos hu (h _ _), Nat.lt_add_of_pos_right (Nat.mul_pos hv (h _ _))⟩
end Born

-- For each step the two implementations (wide and split multiplication)
-- agree. An interior cut always reserves a code point for both symbols.
theorem bitReplay {lo hi p x : Nat} (ordered : lo < hi) (word : hi < 4294967296)
    (bin : p < 32768) :
    let wide := lo + (hi-lo)*(2*p+1)/65536
    let split := lo + splitProduct (hi-lo) (2*p+1) 65536
    (x ≤ wide ↔ x ≤ split) ∧ lo ≤ wide ∧ wide < hi := by
  have h := weightedCut ordered bin (Nat.le_refl _) word
  dsimp only at h ⊢
  exact ⟨by rw [h.1],h.1 ▸ h.2.1,h.1 ▸ h.2.2.1⟩

-- Inductive causal synchronization for an arbitrary state and side signal.
-- Agreement of the side inputs is an explicit premise, tested on the trace.
def signals {State Side : Type} (predict : State → Side → Nat)
    (update : State → Side → Bool → State) (s : State) :
    List (Side × Bool) → List Nat
  | [] => []
  | (c,b)::xs => predict s c :: signals predict update (update s c b) xs

theorem lockstep {State Side : Type} (p q : State → Side → Nat)
    (u v : State → Side → Bool → State) (forecast : ∀ s c, p s c = q s c)
    (advance : ∀ s c b, u s c b = v s c b)
    (s : State) (xs : List (Side × Bool)) :
    signals p u s xs = signals q v s xs := by
  induction xs generalizing s with
  | nil => rfl
  | cons x xs ih =>
    rcases x with ⟨c,b⟩
    simp only [signals,forecast,advance,ih]

-- The shared loader keeps the three newest bytes and fills the five
-- other bytes with the low bytes of an earlier eight-byte load.
theorem routedHistory (x lag : Nat) :
    (x % 16777216 + (lag % 1099511627776)*16777216) % 16777216 = x % 16777216 ∧
    (x % 16777216 + (lag % 1099511627776)*16777216) / 16777216 = lag % 1099511627776 ∧
    x % 16777216 + (lag % 1099511627776)*16777216 < 18446744073709551616 := by
  omega

theorem causalLoad (i cut : Nat) (large : 25 ≤ cut) (atHeader : cut ≤ i) :
    i - 25 + 8 ≤ i := by omega

-- A selector enumeration covers all 2^5 subsets without a charge for
-- transmitting an external selector. The choice is compiled into the ELF.
def slot (a b c d e : Bool) :=
  a.toNat + 2*b.toNat + 4*c.toNat + 8*d.toNat + 16*e.toNat

theorem slotRange (a b c d e : Bool) : slot a b c d e < 32 := by
  cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> decide

structure Quote where
  id : Nat
  digits : Nat
  packed : Nat
  main : Nat
  actual : Nat
deriving DecidableEq

def price (r : Quote) :=
    232 + (if r.id < 64 then 695 else if r.id = 192 then 716 else 709) + 50 +
    r.digits + r.packed + 37781 + r.main + (if r.id < 128 then 5702 else 5242) + 18275

def audit (rows : List Quote) (w : Quote) (n : Nat) : Bool :=
  decide (rows.map Quote.id = List.range n) && decide (w ∈ rows) &&
  rows.all fun r => decide (r.actual = price r ∧ w.actual ≤ r.actual)

theorem sound {rows : List Quote} {w : Quote} {n : Nat}
    (ok : audit rows w n = true) :
    w ∈ rows ∧ (∀ r ∈ rows, r.actual = price r ∧ w.actual ≤ r.actual) ∧
    ∀ i < n, ∃ r ∈ rows, r.id = i := by
  simp only [audit,Bool.and_eq_true,decide_eq_true_eq,List.all_eq_true] at ok
  refine ⟨ok.1.2,ok.2,?_⟩
  intro i hi
  have h : i ∈ rows.map Quote.id := by rw [ok.1.1]; exact List.mem_range.mpr hi
  exact List.mem_map.mp h

-- The unmodified control remains in the competition at its original price.
-- No external format selector is needed for the winning self-extractor.
theorem nonRegression {rows : List Quote} {w old : Quote} {n : Nat}
    (ok : audit rows w n = true) (kept : old ∈ rows) :
    price w ≤ price old := by
  obtain ⟨hw,least,_⟩ := sound ok
  rw [← (least w hw).1, ← (least old kept).1]
  exact (least old kept).2

theorem certified {rows : List Quote} {w : Quote} {n : Nat}
    (ok : audit rows w n = true) (actual : Nat → Nat) (exactRun : Nat → Prop)
    (measure : ∀ r ∈ rows, actual r.id = r.actual) (tested : exactRun w.id) :
    exactRun w.id ∧ actual w.id = price w ∧ ∀ i < n, actual w.id ≤ actual i := by
  obtain ⟨hw,least,allRows⟩ := sound ok
  refine ⟨tested,(measure w hw).trans (least w hw).1,?_⟩
  intro i hi
  obtain ⟨r,hr,rfl⟩ := allRows i hi
  rw [measure w hw,measure r hr]
  exact (least r hr).2

#print axioms Hankel.nearestSound
#print axioms LowRank.rankAtMostOne
#print axioms LowRank.update
#print axioms Sparse.product
#print axioms Train.regroup
#print axioms Train.perturb
#print axioms Born.constructive
#print axioms Born.energy
#print axioms Born.interior
#print axioms bitReplay
#print axioms lockstep
#print axioms routedHistory
#print axioms causalLoad
#print axioms nonRegression
#print axioms certified
end MinArc.Structures
