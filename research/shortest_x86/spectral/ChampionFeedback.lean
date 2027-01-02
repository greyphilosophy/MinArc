import Std

namespace MinArc.ChampionFeedback

-- The post-Long20 integer probability p is encoded at (2*p+1)/65536.
-- In Q12 the context mixer blends it with its local prediction.
def project (p : Nat) := (2*p+1)/16
def blend (q p : Nat) := (3*q+project p)/4

theorem projection (p : Nat) : project p = p/8 := by
  unfold project
  omega

theorem blendBounds (p q : Nat) (hp : p < 32768) (hq : q < 4096) :
    min q (project p) ≤ blend q p ∧ blend q p ≤ max q (project p) ∧
    blend q p < 4096 := by
  unfold blend project
  omega

-- The scaled, rounded update lies within 3 units of the sum of the
-- three local and one final projected logit residuals.
def err (y p : Nat) : Int := 4096*(y:Int) - (p:Int)

theorem mixResidual (y p q : Nat) :
    let ideal := 3*err y q + err y (project p)
    ideal ≤ 4*err y (blend q p) ∧ 4*err y (blend q p) ≤ ideal+3 := by
  simp only [err, blend]
  omega

theorem simdSafe (y p q : Nat) (hy : y ≤ 1) (hp : p < 32768) (hq : q < 4096) :
    -32768 ≤ 7*err y (blend q p) ∧ 7*err y (blend q p) < 32768 := by
  have h := (blendBounds p q hp hq).2.2
  unfold err
  omega

-- Implied object decisions still train the network. Their Long20
-- correction cell remains unchanged and they add no coded decision.
structure Event where
  implied : Bool
  y : Bool

def step (learn : σ → Bool → σ) (s : σ × Nat) (e : Event) : σ × Nat :=
  (learn s.1 e.y, s.2 + if e.implied then 0 else 1)

theorem replay (learn : σ → Bool → σ) (events : List Event) (s : σ × Nat) :
    events.foldl (step learn) s =
    ((events.map Event.y).foldl learn s.1, s.2 + (events.filter (fun e => !e.implied)).length) := by
  induction events generalizing s with
  | nil => simp
  | cons e es ih =>
    cases h : e.implied <;> simp [ih, step, h, Nat.add_assoc, Nat.add_comm, Nat.add_left_comm]

theorem chargedCount : 18022496 - 8064 = 18014432 := by decide

theorem breakEven (oldStream newStream oldPacked newPacked fixed : Nat) :
    newStream + newPacked + fixed < oldStream + oldPacked + fixed ↔
    (newPacked:Int) - oldPacked < (oldStream:Int) - newStream := by omega

end MinArc.ChampionFeedback
