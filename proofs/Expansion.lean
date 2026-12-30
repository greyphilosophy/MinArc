import Std

/-! Lossless region layouts. Raw regions, transformed regions and programs
have separate roles. Prices include every stored byte of each offer. -/
namespace MinArc.Expansion
abbrev Bytes := List UInt8

-- 1. A row is an indivisible list. Reversal does not reverse its bytes.
def rows (xs : List Bytes) := xs.reverse

theorem traversal (xs : List Bytes) : rows (rows xs) = xs :=
  List.reverse_reverse xs

theorem noncausal (a b c : Bytes) (h : b ≠ c) :
    (rows [a,b]).head? ≠ (rows [a,c]).head? := by simp [rows,h]

-- 2. Region lengths may differ. A validated inverse index undoes the
-- gather and routes the result to the correct local inverse.
theorem permutation {ι α : Type} (order undo : ι → ι)
    (ok : ∀ i, order (undo i) = i) (x : ι → α)
    (f g : ι → α → α) (inv : ∀ i a, g i (f i a) = a) :
    let y := fun j => f (order j) (x (order j))
    (fun i => g i (y (undo i))) = x := by
  funext i
  simp [ok,inv]

-- 3. Both predictors update from the reconstructed original symbol.
variable {S A : Type}

def predict (code : S → A → A) (advance : S → A → S) (s : S) : List A → List A
  | [] => []
  | a::xs => code s a :: predict code advance (advance s a) xs

def restore (decode : S → A → A) (advance : S → A → S) (s : S) : List A → List A
  | [] => []
  | b::ys =>
    let a := decode s b
    a :: restore decode advance (advance s a) ys

theorem synchronized (code decode : S → A → A) (advance : S → A → S)
    (inv : ∀ s a, decode s (code s a) = a) (s : S) (xs : List A) :
    restore decode advance s (predict code advance s xs) = xs := by
  induction xs generalizing s with
  | nil => rfl
  | cons a xs ih => simp [restore,predict,inv,ih]

def spatial (p : S → UInt8) (s : S) (a : UInt8) := a ^^^ p s

theorem spatialRoundTrip (p : S → UInt8) (update : S → UInt8 → S)
    (s : S) (xs : Bytes) :
    restore (spatial p) update s (predict (spatial p) update s xs) = xs := by
  apply synchronized
  intro state a
  simp [spatial,UInt8.xor_assoc]

-- Disjoint sample/tag swaps, with all unpaired words unchanged.
def exchange (partner : S → A → Option A) (s : S) (a : A) :=
  (partner s a).getD a

theorem numericRoundTrip (partner : S → A → Option A)
    (pairs : ∀ s a b, partner s a = some b → partner s b = some a)
    (update : S → A → S) (s : S) (xs : List A) :
    restore (exchange partner) update s (predict (exchange partner) update s xs) = xs := by
  apply synchronized
  intro state a
  cases h : partner state a with
  | none => simp [exchange,h]
  | some b => simp [exchange,h,pairs state a b h]

theorem residual (sample predicted : Int) :
    predicted + (sample - predicted) = sample := by omega

-- 4. A generated tree has a length-preserving encoder and a left inverse.
structure Codec where
  enc : Bytes → Bytes
  dec : Bytes → Bytes
  len : ∀ x, (enc x).length = x.length
  inv : ∀ x, dec (enc x) = x

def identity : Codec := ⟨id,id,fun _ => rfl,fun _ => rfl⟩
def chain (a b : Codec) : Codec where
  enc x := b.enc (a.enc x)
  dec y := a.dec (b.dec y)
  len x := by simp [a.len,b.len]
  inv x := by simp [a.inv,b.inv]

def split (k : Nat) (a b : Codec) : Codec where
  enc x := a.enc (x.take k) ++ b.enc (x.drop k)
  dec y := a.dec (y.take (min k y.length)) ++ b.dec (y.drop (min k y.length))
  len x := by simp [a.len,b.len]; omega
  inv x := by
    have len : (a.enc (x.take k) ++ b.enc (x.drop k)).length = x.length := by
      simp [a.len,b.len]; omega
    have left : min k x.length = (a.enc (x.take k)).length := by simp [a.len]
    rw [len,left,List.take_left,List.drop_left,a.inv,b.inv,List.take_append_drop]

def iterate (c : Codec) : Nat → Codec
  | 0 => identity
  | n+1 => chain c (iterate c n)

inductive Program where
  | atom (c : Codec)
  | seq (a b : Program)
  | fork (k : Nat) (a b : Program)
  | times (count : Nat) (a : Program)

def compile : Program → Codec
  | .atom c => c
  | .seq a b => chain (compile a) (compile b)
  | .fork k a b => split k (compile a) (compile b)
  | .times n a => iterate (compile a) n

theorem generated (p : Program) (x : Bytes) :
    (compile p).dec ((compile p).enc x) = x := (compile p).inv x

-- 5. Compare actual serialized candidates. A tie preserves the incumbent.
structure Offer where
  program : Nat
  payload : Nat
  framing : Nat
  recovered : Bytes

def price (a : Offer) := a.program + a.payload + a.framing

def select (prior : Offer) : List Offer → Offer
  | [] => prior
  | a::rest => select (if price a < price prior then a else prior) rest

theorem minimum (prior : Offer) (menu : List Offer) :
    select prior menu ∈ prior::menu ∧
    ∀ a ∈ prior::menu, price (select prior menu) ≤ price a := by
  induction menu generalizing prior with
  | nil => simp [select]
  | cons b bs ih =>
    rw [select]
    split
    · rename_i h
      obtain ⟨m,lb⟩ := ih b
      refine ⟨List.mem_cons_of_mem _ m, ?_⟩
      intro a ma
      rcases List.mem_cons.mp ma with rfl | ma
      · exact Nat.le_trans (lb _ (by simp)) (Nat.le_of_lt h)
      · exact lb _ ma
    · rename_i h
      obtain ⟨m,lb⟩ := ih prior
      constructor
      · simp only [List.mem_cons] at *
        exact m.elim Or.inl (fun h => Or.inr (Or.inr h))
      · intro a ma
        simp only [List.mem_cons] at ma
        rcases ma with rfl | rfl | ma
        · exact lb _ (by simp)
        · exact Nat.le_trans (lb _ (by simp)) (Nat.le_of_not_gt h)
        · exact lb _ (by simp [ma])

theorem joint (x : Bytes) (prior : Offer) (menu : List Offer)
    (valid : ∀ a ∈ prior::menu, a.recovered = x) :
    (select prior menu).recovered = x ∧ price (select prior menu) ≤ price prior :=
  ⟨valid _ (minimum prior menu).1,(minimum prior menu).2 prior (by simp)⟩

-- Model the sign/magnitude scale and its disjoint residual tag range.
-- Untagged exceptions are fixed. Out-of-range decoded residuals are fixed
-- too, so the predictor is invertible even on malformed numeric samples.
inductive Symbol where
  | sample (v : Int)
  | tag (z : Int)
  | other (raw : Nat)
  deriving DecidableEq

def swap (allowed : Int → Bool) (p : Int) : Symbol → Symbol
  | .sample v => if allowed v then .tag (v-p) else .sample v
  | .tag z => if allowed (p+z) then .sample (p+z) else .tag z
  | .other v => .other v

theorem swapTwice (allowed : Int → Bool) (p : Int) (x : Symbol) :
    swap allowed p (swap allowed p x) = x := by
  cases x with
  | other v => rfl
  | sample v =>
    by_cases h : allowed v = true <;> simp [swap,h,residual]
  | tag z =>
    have h : p+z-p=z := by omega
    by_cases hz : allowed (p+z) = true <;> simp [swap,h,hz]

theorem numeric (allowed : Int → Bool) (forecast : S → Int)
    (update : S → Symbol → S) (s : S) (xs : List Symbol) :
    let rule := fun state => swap allowed (forecast state)
    restore rule update s (predict rule update s xs) = xs :=
  synchronized (fun state => swap allowed (forecast state)) (fun state => swap allowed (forecast state))
    update (fun state v => swapTwice allowed (forecast state) v) s xs

end MinArc.Expansion

namespace MinArc.Expansion

-- Expanding independent alternatives at a binary node covers every pair.
def alternatives (combine : Program → Program → Program) (left right : List Program) :=
  left.flatMap fun a => right.map (combine a)

theorem covers (f : Program → Program → Program) (l r : List Program) (p : Program) :
    p ∈ alternatives f l r ↔ ∃ a ∈ l, ∃ b ∈ r, f a b = p := by
  simp [alternatives]

-- Selecting the cheapest predictor within each layout before comparing
-- layouts is sound, including ties and reconstruction metadata.
theorem twoStage (all shortlisted : List Offer) (prior : Offer)
    (subset : ∀ y ∈ shortlisted, y ∈ all)
    (cover : ∀ x ∈ all, ∃ y ∈ shortlisted, price y ≤ price x) :
    select prior shortlisted ∈ prior::all ∧
    ∀ x ∈ prior::all, price (select prior shortlisted) ≤ price x := by
  obtain ⟨mem,low⟩ := minimum prior shortlisted
  constructor
  · rcases List.mem_cons.mp mem with h | h
    · exact List.mem_cons.mpr (Or.inl h)
    · exact List.mem_cons.mpr (Or.inr (subset _ h))
  · intro x hx
    rcases List.mem_cons.mp hx with rfl | hx
    · exact low _ (by simp)
    · obtain ⟨y,hy,h⟩ := cover x hx
      exact Nat.le_trans (low _ (List.mem_cons_of_mem _ hy)) h

end MinArc.Expansion
