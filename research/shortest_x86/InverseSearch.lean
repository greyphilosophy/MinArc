import Std

namespace InverseSearch

-- tiny64 straight-line subset. AL starts at zero, DF is clear, STOSB
-- appends to a fresh buffer, and the mandatory RET terminates the body.
inductive Op where
  | mov (x : UInt8)
  | inc
  | dec
  | store

def emit : Op → List UInt8
  | .mov x => [0xb0,x]
  | .inc => [0xfe,0xc0]
  | .dec => [0xfe,0xc8]
  | .store => [0xaa]

def encode : List Op → List UInt8
  | [] => [0xc3]
  | op::p => emit op ++ encode p

def after (a : UInt8) : Op → UInt8
  | .mov x => x
  | .inc => a + 1
  | .dec => a - 1
  | .store => a

def put (a : UInt8) : Op → List UInt8
  | .store => [a]
  | _ => []

def finalAL : UInt8 → List Op → UInt8
  | a, [] => a
  | a, op::p => finalAL (after a op) p

def output : UInt8 → List Op → List UInt8
  | _, [] => []
  | a, op::p => put a op ++ output (after a op) p

-- The suffix relation is the set of possible states before executing q.
def preimage (q : List Op) (xs : List UInt8) (a : UInt8) := output a q = xs

theorem compose (a : UInt8) (p q : List Op) :
    output a (p ++ q) = output a p ++ output (finalAL a p) q := by
  induction p generalizing a with
  | nil => rfl
  | cons op p ih => simp [output,finalAL,ih]

theorem meet (a : UInt8) (p q : List Op) (xs : List UInt8) :
    output a (p ++ q) = xs ↔
    ∃ tail, output a p ++ tail = xs ∧ preimage q tail (finalAL a p) := by
  rw [compose]
  constructor
  · intro h
    exact ⟨_,h,rfl⟩
  · rintro ⟨tail,h,he⟩
    unfold preimage at he
    rw [he,h]

def changes : UInt8 → List UInt8 → Nat
  | _, [] => 0
  | a, x::xs => (if a = x then 0 else 1) + changes x xs

theorem adjust (a b : UInt8) (xs : List UInt8) :
    changes a xs ≤ changes b xs + 1 := by
  cases xs with
  | nil => simp [changes]
  | cons x xs =>
    simp only [changes]
    split <;> split <;> omega

-- Every AL update costs two bytes and one step. A store costs one of each.
theorem lower (a : UInt8) (p : List Op) :
    (output a p).length + 2 * changes a (output a p) + 1 ≤ (encode p).length ∧
    (output a p).length + changes a (output a p) ≤ p.length := by
  induction p generalizing a with
  | nil => simp [output,encode,changes]
  | cons op p ih =>
    have bound := ih (after a op)
    have h := adjust a (after a op) (output (after a op) p)
    cases op <;> simp [output,put,after,encode,emit,changes] at bound h ⊢ <;> omega

def synth : UInt8 → List UInt8 → List Op
  | _, [] => []
  | a, x::xs => if a = x then .store :: synth x xs
                  else .mov x :: .store :: synth x xs

theorem witness (a : UInt8) (xs : List UInt8) :
    output a (synth a xs) = xs ∧
    (encode (synth a xs)).length = xs.length + 2 * changes a xs + 1 ∧
    (synth a xs).length = xs.length + changes a xs := by
  induction xs generalizing a with
  | nil => simp [output,encode,synth,changes]
  | cons x xs ih =>
    obtain ⟨h,hb,ht⟩ := ih x
    by_cases e : a = x
    · subst a
      simp [synth,output,after,put,encode,emit,changes,h,hb,ht] <;> omega
    · simp [synth,output,after,put,encode,emit,changes,e,h,hb,ht] <;> omega

theorem reachable (xs : List UInt8) (bytes steps : Nat) :
    (∃ p, output 0 p = xs ∧ (encode p).length ≤ bytes ∧ p.length + 1 ≤ steps) ↔
    xs.length + 2 * changes 0 xs + 1 ≤ bytes ∧ xs.length + changes 0 xs + 1 ≤ steps := by
  constructor
  · rintro ⟨p,h,hb,ht⟩
    have l := lower 0 p
    rw [h] at l
    omega
  · intro h
    obtain ⟨ho,hb,ht⟩ := witness 0 xs
    exact ⟨synth 0 xs,ho,by omega,by omega⟩

-- Pin the concrete witness returned by the bidirectional demo, including
-- wraparound in both directions, and independently reject an 18-byte cap.
def sample : List UInt8 := [0,0,255,0,1,1,128,129]
def program : List Op :=
  [.store,.store,.dec,.store,.inc,.store,.inc,.store,.store,.mov 128,.store,.inc,.store]

theorem demo :
    output 0 program = sample ∧
    encode program = [170,170,254,200,170,254,192,170,254,192,170,170,176,128,170,254,192,170,195] ∧
    (encode program).length = 19 ∧ program.length + 1 = 14 ∧
    ∀ bytes steps, (∃ p, output 0 p = sample ∧ (encode p).length ≤ bytes ∧
      p.length + 1 ≤ steps) ↔ 19 ≤ bytes ∧ 14 ≤ steps := by
  refine ⟨by decide, by decide, by decide, by decide, ?_⟩
  intro bytes steps
  exact reachable sample bytes steps

end InverseSearch
