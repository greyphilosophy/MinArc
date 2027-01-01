import Replay

namespace Hurwitz.Port

-- Magnitudes of eight word votes, one distance vote, a continuation
-- vote and the optional sign-weight vote, before the binary split.
def magnitude (p : Profile) (r : Rank) := 32 * mass p r / total p
def wordSum (p : Profile) :=
  ((List.finRange 8).map (wordVote p)).sum

theorem bounds : ∀ p : Profile, ∀ r : Rank,
    wordSum p ≤ 16 ∧ distanceVote p r ≤ 65 ∧ runVote p r ≤ 16 ∧
    magnitude p r ≤ 32 := by decide +kernel

theorem voteBudget (w d u c : Profile) (i j k : Rank) :
    wordSum w + distanceVote d i + runVote u j + magnitude c k ≤ 129 := by
  have a := (bounds w i).1
  have b := (bounds d i).2.1
  have e := (bounds u j).2.2.1
  have f := (bounds c k).2.2.2
  omega

-- C++ divides signed integers toward zero. Express this via the
-- nonnegative magnitude so negative deltas are not rounded down.
def margin (p : Nat) := min p (32767-p)
def correction (p : Nat) (delta : Int) :=
  margin p * delta.natAbs / 1024
def adjust (p : Nat) (delta : Int) : Int :=
  let d := (correction p delta : Int)
  if delta < 0 then (p : Int) - d else (p : Int) + d

theorem productFits (p : Nat) (δ : Int) (h : δ.natAbs ≤ 129) :
    margin p * δ.natAbs < 2147483648 := by
  have hm : margin p ≤ 16383 := by unfold margin; omega
  exact Nat.lt_of_le_of_lt (Nat.mul_le_mul hm h) (by decide)

theorem staysOnGrid (p : Nat) (δ : Int) (hp : p ≤ 32767)
    (h : δ.natAbs ≤ 129) : 0 ≤ adjust p δ ∧ adjust p δ ≤ 32767 := by
  have smaller : correction p δ ≤ margin p := by
    have mul := Nat.mul_le_mul_left (margin p) h
    unfold correction
    omega
  dsimp only [adjust]
  unfold margin at smaller
  split <;> omega

theorem endpoints (δ : Int) : adjust 0 δ = 0 ∧ adjust 32767 δ = 32767 := by
  simp [adjust, correction, margin]

-- The teacher depends on observed bits only. Preserve its exact bit
-- sequence while augmenting its probability with causal rank evidence.
variable {S : Type}
def mixer (p : S → Nat) (delta : S → Int) (s : S) : Nat × Nat :=
  let v := (adjust (p s) (delta s)).toNat
  (2*v, 2*(32767-v))

-- Laplace pseudocounts in Replay.cut add one to each side. Thus the
-- total is 65536, exactly the neural reader's odd numerator and shift.
theorem neuralCut (lo hi p : Nat) (δ : Int) (hp : p ≤ 32767)
    (h : δ.natAbs ≤ 129) :
    let v := (adjust p δ).toNat
    cut lo hi (2*v) (2*(32767-v)) = lo + (hi-lo)*(2*v+1)/65536 := by
  have ok := staysOnGrid p δ hp h
  dsimp [cut]
  rw [show 2*(adjust p δ).toNat + 2*(32767-(adjust p δ).toNat) + 2 = 65536 by omega]

-- Unlike the General reader, the neural decoder assigns the LOW
-- interval to bit one. Implied bits bypass the coder but update the state.
inductive Event where
  | coded (frame : Frame)
  | implied (value : Bool)

def actual : Event → Bool
  | .coded f => f.bit
  | .implied b => b

def mid (mix : S → Nat × Nat) (s : S) (f : Frame) :=
  cut f.lo f.hi (mix s).1 (mix s).2

def permitted (mix : S → Nat × Nat) (s : S) : Event → Prop
  | .coded f => inside {f with bit := !f.bit} (mid mix s f)
  | .implied _ => True

def decode (mix : S → Nat × Nat) (s : S) : Event → Bool
  | .coded f => decide (f.code ≤ mid mix s f)
  | .implied b => b

theorem next (mix : S → Nat × Nat) (s : S) (e : Event)
    (h : permitted mix s e) : decode mix s e = actual e := by
  cases e with
  | implied b => rfl
  | coded f =>
    have k := decodeBit {f with bit := !f.bit} (mid mix s f) h
    cases hb : f.bit <;> simp [decode, actual, hb] at k ⊢ <;> omega

def validEvents (mix : S → Nat × Nat) (step : S → Bool → S) (s : S) :
    List Event → Prop
  | [] => True
  | e :: es => permitted mix s e ∧ validEvents mix step (step s (actual e)) es

def replay (mix : S → Nat × Nat) (step : S → Bool → S) (s : S) :
    List Event → List Bool × S
  | [] => ([],s)
  | e :: es =>
    let b := decode mix s e
    let rest := replay mix step (step s b) es
    (b :: rest.1,rest.2)

theorem teacher (p : S → Nat) (delta : S → Int) (step : S → Bool → S)
    (s : S) (es : List Event) (h : validEvents (mixer p delta) step s es) :
    replay (mixer p delta) step s es =
    (es.map actual, (es.map actual).foldl step s) := by
  induction es generalizing s with
  | nil => rfl
  | cons e es ih =>
    simp only [validEvents] at h
    simp only [replay, next _ _ e h.1, ih _ h.2, List.map_cons, List.foldl_cons]

-- A General packet pays one tag byte, one profile mask and the complete
-- terminated stream. Header and frame sizes are identical across revisions.
def offer (old stream : Nat) := if stream + 2 < old then stream + 2 else old

theorem keepTie (old stream : Nat) (h : old ≤ stream + 2) : offer old stream = old := by
  simp [offer, Nat.not_lt.mpr h]

theorem allOffers (old : Nat) (streams : List Nat) :
    48 + 40 + streams.foldl offer old ≤ 48 + 40 + old := by
  induction streams generalizing old with
  | nil => exact Nat.le_refl _
  | cons x xs ih =>
    simp only [List.foldl_cons]
    exact Nat.le_trans (ih (offer old x)) (by unfold offer; split <;> omega)

def prices : List (Nat × Nat × Nat) :=
  [(0,493761,14018), (1,493759,14581), (2,493756,14584), (3,493755,14663),
   (4,493764,14554), (7,493759,14735), (8,493761,14484), (15,493759,14844)]
def full (r : Nat × Nat × Nat) := 61369 + r.2.1 + r.2.2

theorem measured : prices.length = 8 ∧ full prices[0]! = 569148 ∧
    (prices.all fun r => 569148 ≤ full r) = true ∧
    (prices.tail.all fun r => 569614 ≤ full r) = true ∧
    full prices[6]! = 569614 ∧ full prices[3]! = 569148 + 639 := by decide +kernel

end Hurwitz.Port
