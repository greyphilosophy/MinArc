import Std

namespace Fallthrough

abbrev Bytes := List UInt8

-- Projection of an ordinary successful step in a two-byte image.
-- A direct branch can enter byte one, including the middle of its own
-- encoding. A self branch cannot emit. At offset one the only possible
-- nontrapping step falls through, since the profile's shortest branch
-- has two bytes. The exhaustive decode/write checks are empirical inputs.
inductive Step : Nat → Nat → Nat → Prop where
  | self : Step 0 0 0
  | first {written} (h : written ≤ 8) : Step 0 1 written
  | wide {written} (h : written ≤ 8) : Step 0 2 written
  | last {written} (h : written ≤ 8) : Step 1 2 written

inductive Run : Nat → Nat → Nat → Prop where
  | done {fuel} : Run fuel 2 0
  | more {fuel i j n m} (s : Step i j n) (t : Run fuel j m) : Run (fuel+1) i (n+m)

theorem cap {fuel i written} (ok : Run fuel i written) :
    8*i + written ≤ 16 := by
  induction ok with
  | done => decide
  | more s _ ih => cases s <;> omega

-- At most two code bytes are available for a repeated copy. An entry
-- repeated fill can only emit zeros, since RAX starts at zero. With
-- RCX=target length the dword repeats overflow for nonempty targets.
-- In a one-byte image only AA and A4 can emit a single byte: 0 or A4.
inductive Projection (fuel : Nat) : Nat → Bytes → Prop where
  | empty : Projection fuel 0 []
  | one {t} (n : List.length t ≤ 8)
      (value : List.length t = 1 → t = [0] ∨ t = [164]) : Projection fuel 1 t
  | ordinary {t} (trace : Run fuel 0 (List.length t)) : Projection fuel 2 t
  | copy {t} (n : List.length t ≤ 2) : Projection fuel 2 t
  | fill {n} : Projection fuel 2 (List.replicate n 0)

theorem mixed {fuel n} {t : Bytes} (projected : Projection fuel n t)
    (long : 16 < t.length) (nz : t ≠ List.replicate t.length 0) : False := by
  cases projected with
  | empty => simp at long
  | one h _ => omega
  | ordinary trace =>
    have b := cap trace
    omega
  | copy h => omega
  | fill => simp at nz

theorem calgary {fuel} (works : Bytes → Bytes → Prop)
    (coverage : ∀ p t, p.length ≤ 2 → works p t → Projection fuel p.length t)
    (p data : Bytes) (h : works p data) (size : data.length = 3141622)
    (mixedBytes : data ≠ List.replicate data.length 0) : 3 ≤ p.length := by
  apply Nat.le_of_not_lt
  intro short
  exact mixed (coverage p data (by omega) h) (by omega) mixedBytes

-- Positive witness with no sentinel. Exact exhaustion of the byte list
-- represents the PC falling through the end of the image.
def micro (rax rcx : Nat) (out : Bytes) : Nat → Bytes → Option Bytes
  | _, [] => some out
  | 0, _ => none
  | fuel+1, 145::rest => micro (rcx % 2^32) (rax % 2^32) out fuel rest
  | fuel+1, 170::rest => micro rax rcx (out ++ [UInt8.ofNat rax]) fuel rest
  | _+1, _ => none

theorem positive :
    micro 0 1 [] 2 [145,170] = some [1] ∧
    ∀ fuel n, Projection fuel n [1] → 2 ≤ n := by
  refine ⟨by decide, ?_⟩
  intro fuel n h
  have aux : ∀ t : Bytes, Projection fuel n t → t = [1] → 2 ≤ n := by
    intro t proj
    cases proj with
    | empty => simp
    | one _ value =>
      intro e
      subst e
      have miss : ¬ (([1] : Bytes) = [0] ∨ ([1] : Bytes) = [164]) := by decide
      exact False.elim (miss (value rfl))
    | ordinary => intro _; decide
    | copy => intro _; decide
    | fill => intro _; decide
  exact aux _ h rfl

theorem count : (256^0 + 256^1 + 256^2 : Nat) = 65793 := by decide

end Fallthrough
