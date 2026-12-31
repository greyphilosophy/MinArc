import Futures
import Stateful

namespace Stateful

theorem byteAt (p : Program) (s : Registers) (n i : Nat) (lt : i < n) :
    (stream p s n)[i]? = some (Futures.walk (advance p) (advance p s) i).a := by
  induction i generalizing n s with
  | zero =>
    cases n with
    | zero => omega
    | succ k => rfl
  | succ i ih =>
    have step (f : Registers → Registers) (a : Registers) (k : Nat) :
        Futures.walk f (f a) k = Futures.walk f a (k+1) := by
      induction k with
      | zero => rfl
      | succ k h => exact congrArg f h
    cases n with
    | zero => omega
    | succ n =>
      rw [← step]
      exact ih _ _ (by omega)

def Fresh (xs : List UInt8) (last : Nat) :=
  ∀ i < last, ∃ t, last+t < xs.length ∧ xs[i+t]? ≠ xs[last+t]?

theorem suffixFloor (xs code : List UInt8) (fuel : Nat)
    (run : Produces fuel code xs) (fresh : Fresh xs 65536) :
    xs.length+3 ≤ code.length := by
  cases run with
  | literal => simp
  | kernel p s n setup elapsed pos fits entry ok room =>
    let atState := Futures.walk (advance p) (advance p s)
    let key := fun i => (atState i).a.toNat * 256 + (atState i).d.toNat
    unfold Fresh at fresh
    rw [lengthStream] at fresh
    have sep := Futures.suffixTest (fun i => (stream p s n)[i]?) n 65536 fresh
    have bound := Futures.counted key (65536+1) 65536 (by
      intro i
      have := UInt8.toNat_lt (atState i).a
      have := UInt8.toNat_lt (atState i).d
      unfold key; omega) (by
      intro i j lt hj e
      have ne := Futures.injectivePrefix _ n _ sep (advance p) (advance p s)
        (fun a => some a.a) (fun k h => (byteAt p s n k h).symm) i j lt hj
      apply ne
      change atState i = atState j
      unfold key at e
      generalize atState i = a, atState j = b at *
      have ad := UInt8.toNat_lt a.d
      have bd := UInt8.toNat_lt b.d
      have x : a.a.toNat = b.a.toNat := by omega
      have y : a.d.toNat = b.d.toNat := by omega
      have ha := UInt8.toNat_inj.mp x
      have hd := UInt8.toNat_inj.mp y
      cases a; cases b; simp_all)
    omega

end Stateful
