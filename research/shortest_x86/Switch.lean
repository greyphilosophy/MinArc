import Std

namespace ShortestX86.Switch

-- All prices are bytes of the final executable. Ties keep the incumbent.
def choose {α : Type} (size : α → Nat) (prior fresh : α) :=
  if size fresh < size prior then fresh else prior

theorem smallest {α : Type} (size : α → Nat) (baseline online localModel : α) :
    size (choose size (choose size baseline online) localModel) =
      min (min (size baseline) (size online)) (size localModel) := by
  unfold choose
  split <;> split <;> omega

theorem exact {α β : Type} (size : α → Nat) (run : α → β) (a b : α) (target : β)
    (ha : run a = target) (hb : run b = target) :
    run (choose size a b) = target := by
  unfold choose
  split <;> assumption

theorem tie {α : Type} (size : α → Nat) (a b : α) (h : size a = size b) :
    choose size a b = a := by
  simp [choose, h]

theorem crossover (oReader oPayload sReader sPayload : Nat) (h : oReader ≤ sReader) :
    sReader + sPayload < oReader + oPayload ↔
      sPayload + (sReader - oReader) + 1 ≤ oPayload := by omega

-- A row's four encoder states are priced before termination.
def cheapest (a b c d : Nat) := min (min a b) (min c d)

theorem row (a b c d finalBits : Nat)
    (picked : a ≤ finalBits ∨ b ≤ finalBits ∨ c ≤ finalBits ∨ d ≤ finalBits) :
    cheapest a b c d ≤ finalBits := by
  unfold cheapest
  omega

theorem renormalize (sent pending : Nat) :
    sent + pending ≤ sent + 1 + pending + 0 ∧
    sent + pending ≤ sent + (pending + 1) := by omega

-- Unseen rows use zero. The first tag costs two, subsequent tags one or three.
def price (n bits : Nat) := 11 + (n+32767)/32768 + (bits+7)/8

inductive Rows : List Nat → List Nat → Prop where
  | nil : Rows [] []
  | cons {a b : Nat} {as bs : List Nat} : a ≤ b → Rows as bs → Rows (a::as) (b::bs)

theorem grid (n rows tags : Nat) (observed completed : List Nat)
    (mono : Rows observed completed) (tagCost : rows+1 ≤ tags) :
    price n (33 + 3*rows + observed.sum) ≤
    price n (32 + tags + 2*rows + completed.sum) := by
  have h : observed.sum ≤ completed.sum := by
    induction mono with
    | nil => simp
    | cons h _ ih => simp only [List.sum_cons]; omega
  unfold price
  omega

def initial (n : Nat) := price n (33 + 3*((n+16383)/16384))

theorem anyWidth (n w observed : Nat)
    (hw : w = 64 ∨ w = 256 ∨ w = 1024 ∨ w = 4096 ∨ w = 16384) :
    initial n ≤ price n (33 + 3*((n+w-1)/w) + observed) := by
  unfold initial price
  rcases hw with h|h|h|h|h <;> subst w <;> omega

theorem literalLimit (n : Nat) (pos : n > 0) (small : n ≤ 9044) :
    241 + n ≤ 9268 + initial n := by
  unfold initial price
  omega

-- A failed lower bound must cover every allowed width.
theorem stop {ι : Type} (lower actual : ι → Nat) (reader incumbent : Nat)
    (sound : ∀ i, lower i ≤ actual i)
    (cut : ∀ i, incumbent ≤ reader + lower i) (winner : ι) :
    incumbent ≤ reader + actual winner :=
  Nat.le_trans (cut winner) (Nat.add_le_add_left (sound winner) reader)

example (o s : Nat) : 9268 + s < 2372 + o ↔ s + 6897 ≤ o := by omega
example : price 3141622 (33 + 3*192) = 184 := by decide
example : choose id (choose id 1022532 (2372+654257)) (9268+623068) = 632336 := by decide
example : choose id 656629 (9268+647361) = 656629 := by decide

end ShortestX86.Switch
