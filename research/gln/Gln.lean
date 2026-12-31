import Std

namespace Gln
abbrev B := Fin 256
def byte (n : Nat) : B := ⟨n % 256, Nat.mod_lt _ (by decide)⟩

-- Positive-index specialization of constantterm/gln Challenge.lean:4212
-- dn 2 m = (zeta * zeta) m, one contribution per ordered factor pair.
def divSum (f : Nat → Nat) (m : Nat) : Nat :=
  ((List.range m).map fun i => if m % (i+1) = 0 then f (i+1) else 0).sum
def d2 := divSum (fun _ => 1)
-- Port of constantterm/gln (Apache-2.0), Challenge.lean L4212.
-- Local positive-index Dirichlet powers, specialized to zeta. We use
-- Nat instead of Mathlib notation and omit the m=0 term from convolution.
structure Series where
  atIndex : Nat → Nat
instance : CoeFun Series (fun _ => Nat → Nat) := ⟨Series.atIndex⟩
def ArithmeticFunction.zeta : Series := ⟨fun m => if m = 0 then 0 else 1⟩
def dirPower (a : Series) : Nat → Series
  | 0 => ⟨fun m => if m = 1 then 1 else 0⟩
  | 1 => a
  | n+2 => ⟨fun m => divSum (fun d => a d * dirPower a (n+1) (m/d)) m⟩
instance : Pow Series Nat := ⟨dirPower⟩
def dn (n m : Nat) : Nat := (ArithmeticFunction.zeta ^ n) m
theorem d2_eq_dn (m : Nat) : d2 m = dn 2 m := by
  change d2 m = divSum (fun d => ArithmeticFunction.zeta d *
    ArithmeticFunction.zeta (m/d)) m
  unfold d2 divSum
  apply congrArg List.sum
  apply List.map_congr_left
  intro i hi
  have lt := List.mem_range.mp hi
  have pos : m / (i+1) ≠ 0 := Nat.ne_of_gt (Nat.div_pos (by omega) (by omega))
  simp [ArithmeticFunction.zeta, pos]

-- Nonconstant coefficients of the weight-four Eisenstein series.
def e4 (m : Nat) := 240 * divSum (fun d => d^3) m

structure Iso where
  f : B → B
  g : B → B
  left : ∀ x, g (f x) = x
  right : ∀ x, f (g x) = x

def swap (x : B) := byte (16*(x.val%16)+x.val/16)
def nibble : Iso := ⟨swap, swap, by decide +kernel, by decide +kernel⟩
-- Exponents of 256th roots under Frobenius at 3 and its inverse.
def frob : Iso := ⟨fun x => byte (3*x.val), fun x => byte (171*x.val),
  by decide +kernel, by decide +kernel⟩
def identity : Iso := ⟨id, id, fun _ => rfl, fun _ => rfl⟩

-- Transport a causal residual into any byte representation.
def enc (r : Iso) (p : B → B) (a x : B) := r.g (r.f x - p (r.f a))
def dec (r : Iso) (p : B → B) (a x : B) := r.g (r.f x + p (r.f a))
-- Transport of endomorphisms preserves identity and composition.
def transport (r : Iso) (f : B → B) (x : B) := r.g (f (r.f x))
theorem transport_id (r : Iso) : transport r id = id := funext r.left
theorem transport_comp (r : Iso) (f g : B → B) :
    transport r (f ∘ g) = transport r f ∘ transport r g := by
  funext x
  simp [transport, r.right]
theorem transported_step (r : Iso) (p : B → B) (a : B) :
    enc r p a = transport r (fun x => x - p (r.f a)) := rfl
theorem cancel (x y : B) : x - y + y = x := by
  apply Fin.ext
  change (((256 - y.val + x.val) % 256) + y.val) % 256 = x.val
  omega

structure Route where
  e : B → B → B
  d : B → B → B
  ok : ∀ a x, d a (e a x) = x

def residual (r : Iso) (p : B → B) : Route :=
  ⟨enc r p, dec r p, by intro a x; unfold enc dec; rw [r.right, cancel, r.left]⟩
def rename (r : Iso) : Route := ⟨fun _ => r.f, fun _ => r.g, fun _ => r.left⟩
def coeff (f : Nat → Nat) (a : B) := byte (f (a.val+1))
def routes := [rename identity, rename nibble, residual identity id,
  residual nibble id, residual identity (coeff d2), residual identity (coeff e4),
  rename frob]

def pack (r : Route) : B → List B → List B
  | _, [] => []
  | a, x::xs => r.e a x :: pack r x xs
def unpack (r : Route) : B → List B → List B
  | _, [] => []
  | a, y::ys => r.d a y :: unpack r (r.d a y) ys
theorem recovery (r : Route) (xs : List B) (a : B) :
    unpack r a (pack r a xs) = xs := by
  induction xs generalizing a <;> simp [pack, unpack, r.ok, *]

structure Offer where
  route : Route
  payload : Nat
  overhead : Nat
def cost (o : Offer) := o.payload + o.overhead
def best (a : Offer) : List Offer → Offer
  | [] => a
  | b::bs => best (if cost b < cost a then b else a) bs
theorem minimum (a : Offer) (bs : List Offer) :
    ∀ x ∈ a::bs, cost (best a bs) ≤ cost x := by
  induction bs generalizing a with
  | nil => simp [best]
  | cons b bs ih =>
    intro x hx
    simp only [List.mem_cons] at hx
    rw [best]
    split <;> rename_i h
    · have hb := ih b
      rcases hx with rfl | rfl | hx
      · exact Nat.le_trans (hb b (by simp)) (Nat.le_of_lt h)
      · exact hb _ (by simp)
      · exact hb _ (by simp [hx])
    · have ha := ih a
      rcases hx with rfl | rfl | hx
      · exact ha _ (by simp)
      · exact Nat.le_trans (ha a (by simp)) (Nat.le_of_not_lt h)
      · exact ha _ (by simp [hx])
end Gln

open Gln in
def main : IO Unit := do
  for f in [d2, e4] do
    IO.println (String.intercalate "," ((List.range 256).map fun i => toString (f (i+1)%256)))
  let out ← IO.getStdout
  for r in routes do
    for a in List.finRange 256 do
      let mut row := ByteArray.empty
      for x in List.finRange 256 do
        row := row.push (r.e a x).val.toUInt8
      out.write row
