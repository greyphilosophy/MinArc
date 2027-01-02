import Std

namespace MinArc.QuadraticRate

-- 1. Twice the interpolant on the normalized interval [-1,1].
def q (a b c x : Int) := a*(x*x) + b*x + c

theorem reconstruct (l m r : Int) :
    let f := q (l+r-2*m) (r-l) (2*m)
    f (-1) = 2*l ∧ f 0 = 2*m ∧ f 1 = 2*r := by
  simp [q]
  omega

theorem unique (a b c l m r : Int)
    (hl : q a b c (-1) = 2*l) (hm : q a b c 0 = 2*m)
    (hr : q a b c 1 = 2*r) :
    a = l+r-2*m ∧ b = r-l ∧ c = 2*m := by
  simp [q] at *
  omega

-- 2. Clear denominators by measuring x in units of 1/d and scaling
-- the linear and constant terms by d and d^2 respectively.
def deriv (a b x : Int) := a*x+a*x+b

theorem tangent (a b c x y : Int) :
    q a b c y - q a b c x =
      a*((y-x)*(y-x)) + deriv a b x*(y-x) := by
  simp only [q,deriv,Int.mul_sub,Int.sub_mul,Int.add_mul,Int.mul_add,
    Int.mul_assoc,Int.mul_comm,Int.mul_left_comm]
  omega

theorem square (x : Int) : 0 ≤ x*x := by
  by_cases h : 0 ≤ x
  · exact Int.mul_nonneg h h
  · exact Int.mul_nonneg_of_nonpos_of_nonpos (by omega) (by omega)

theorem convex (a b c x y : Int) (ha : 0 ≤ a) :
    deriv a b x*(y-x) ≤ q a b c y - q a b c x := by
  rw [tangent]
  have := Int.mul_nonneg ha (square (y-x))
  omega

-- 3. The vertex -b/(2a) is exact on the denominator 2a grid.
def clip (d x : Int) := max (-d) (min d x)

theorem vertex (a b c y : Int) (ha : 0 < a)
    (hy : -(a+a) ≤ y ∧ y ≤ a+a) :
    let x := clip (a+a) (-b);
    -(a+a) ≤ x ∧ x ≤ a+a ∧
      q a (b*(a+a)) c x ≤ q a (b*(a+a)) c y := by
  let x := clip (a+a) (-b)
  have edge : 0 ≤ (x+b)*(y-x) := by
    by_cases l : -b < -(a+a)
    · apply Int.mul_nonneg <;> unfold x clip <;> omega
    by_cases r : a+a < -b
    · apply Int.mul_nonneg_of_nonpos_of_nonpos <;> unfold x clip <;> omega
    have h : x+b=0 := by unfold x clip; omega
    rw [h,Int.zero_mul]
    omega
  have eq : deriv a (b*(a+a)) x*(y-x) = (a+a)*((x+b)*(y-x)) := by
    simp only [deriv,Int.mul_add,Int.add_mul,Int.mul_assoc,Int.mul_comm,Int.mul_left_comm] <;> omega
  have h := convex a (b*(a+a)) c x y (by omega)
  rw [eq] at h
  have hn := Int.mul_nonneg (show 0 ≤ a+a by omega) edge
  change -(a+a) ≤ x ∧ x ≤ a+a ∧ q a (b*(a+a)) c x ≤ q a (b*(a+a)) c y
  exact ⟨by unfold x clip; omega, by unfold x clip; omega, by omega⟩

theorem endpoint (a b c d x : Int) (ha : a ≤ 0) (hx : -d ≤ x ∧ x ≤ d) :
    q a b c (if b < 0 then d else -d) ≤ q a b c x := by
  have h := Int.mul_nonneg (show 0 ≤ d-x by omega) (show 0 ≤ d+x by omega)
  simp only [Int.sub_mul,Int.mul_add,Int.mul_comm x d] at h
  have hq := Int.mul_le_mul_of_nonneg_left (show x*x ≤ d*d by omega) (show 0 ≤ -a by omega)
  simp only [Int.neg_mul] at hq
  unfold q
  split
  · have := Int.mul_nonneg_of_nonpos_of_nonpos (show b ≤ 0 by omega) (show x-d ≤ 0 by omega)
    rw [Int.mul_sub] at this
    omega
  · have := Int.mul_le_mul_of_nonneg_left hx.1 (show 0 ≤ b by omega)
    simp only [Int.neg_mul_neg]
    omega

-- 4. Five equally spaced samples. The errors at the three interpolation
-- nodes vanish. A quadratic has zero third differences, so the remaining
-- two errors satisfy these bounds if the sampled loss has |Δ³| ≤ m.
theorem midpointError (u v m : Int)
    (left : -m ≤ 3*u+v ∧ 3*u+v ≤ m)
    (right : -m ≤ u+3*v ∧ u+3*v ≤ m) :
    -m ≤ 2*u ∧ 2*u ≤ m ∧ -m ≤ 2*v ∧ 2*v ≤ m := by omega

-- 5. Conditional trust interval tests for the same objective.
theorem contract (best outer err : Int) (h : best+2*err ≤ outer)
    (inside outside : Int) (hi : inside ≤ best+err) (ho : outer-err ≤ outside) :
    inside ≤ outside := by omega

theorem expand (best probe err : Int) (h : probe+2*err < best)
    (inside outside : Int) (hi : best-err ≤ inside) (ho : outside ≤ probe+err) :
    outside < inside := by omega

-- 6. Residual sums give squared mean loss up to the fixed vote count squared.
theorem collective (own others step : Int) :
    (own+others+step)*(own+others+step)-(own+others)*(own+others) =
      (own+step)*(own+step)-own*own + 2*(others*step) := by
  simp only [Int.add_mul,Int.mul_add,Int.mul_comm step others]
  omega

-- 7. A conservative stream forecast must pay for the full reader.
theorem profitable (oldReader oldStream reader forecast error actual : Nat)
    (bound : actual ≤ forecast+error)
    (budget : reader+forecast+error < oldReader+oldStream) :
    reader+actual < oldReader+oldStream := by omega

def plans : List (List Nat) := [4,5].flatMap fun mode =>
  [1,2].map fun radius => [mode,256,radius,47]

end MinArc.QuadraticRate

namespace MinArc.QuadraticRate.Moving

-- All three observations refer to the same expert, center, radius and
-- score units. Coordinates for the interpolant are -1, 0, 1.
structure Samples where
  l : Int
  m : Int
  r : Int
  deriving DecidableEq

def bend (s : Samples) := s.l+s.r-2*s.m
def tilt (s : Samples) := s.r-s.l

def Near (s t : Samples) (e : Int) : Prop :=
  -e ≤ t.l-s.l ∧ t.l-s.l ≤ e ∧
  -e ≤ t.m-s.m ∧ t.m-s.m ≤ e ∧
  -e ≤ t.r-s.r ∧ t.r-s.r ≤ e

-- Add independent worst-case allowances for probe error and block drift.
theorem compose {s t u : Samples} {p d : Int} (hp : Near s t p) (hd : Near t u d) :
    Near s u (p+d) := by
  unfold Near at *
  omega

-- Exact thresholds. The outer derivative weights are (1,-4,3) and
-- (-3,4,-1). At the half-radius boundaries the middle terms cancel
-- against one endpoint, so only 4e of uncertainty remains.
def right (s : Samples) (e : Int) : Prop :=
  4*e < bend s ∧ tilt s + 2*bend s + 8*e < 0
def left (s : Samples) (e : Int) : Prop :=
  4*e < bend s ∧ 2*bend s + 8*e < tilt s
def inner (s : Samples) (e : Int) : Prop :=
  4*e < bend s ∧ -bend s + 4*e ≤ tilt s ∧ tilt s + 4*e ≤ bend s

-- The next fitted vertex has numerator -tilt and positive denominator
-- 2*bend. The actual next-block endpoint also beats the old center.
theorem rightSound {s t : Samples} {e : Int} (h : Near s t e) (go : right s e) :
    0 < bend t ∧ 2*bend t < -tilt t ∧ t.r < t.m := by
  unfold Near at h
  unfold right bend tilt at go
  unfold bend tilt
  omega

theorem leftSound {s t : Samples} {e : Int} (h : Near s t e) (go : left s e) :
    0 < bend t ∧ -tilt t < -(2*bend t) ∧ t.l < t.m := by
  unfold Near at h
  unfold left bend tilt at go
  unfold bend tilt
  omega

theorem innerSound {s t : Samples} {e : Int} (h : Near s t e) (go : inner s e) :
    0 < bend t ∧ -bend t ≤ -tilt t ∧ -tilt t ≤ bend t := by
  unfold Near at h
  unfold inner bend tilt at go
  unfold bend tilt
  omega

-- Each expert owns one window in fixed-point multiplier units.
structure Window where
  center : Int
  radius : Int
  deriving DecidableEq

def valid (cap : Int) (w : Window) : Prop :=
  1 ≤ w.radius ∧ 1 ≤ w.center-w.radius ∧ w.center+w.radius ≤ cap

def covers (w : Window) (x : Int) : Prop :=
  w.center-w.radius ≤ x ∧ x ≤ w.center+w.radius

-- Only grow if the entire shifted interval fits. Otherwise try a
-- translation at the old radius, then hold. Halve by rounding up.
def shift (cap : Int) (w : Window) (x : Int) : Window :=
  if 1 ≤ x-2*w.radius ∧ x+2*w.radius ≤ cap then ⟨x,2*w.radius⟩
  else if 1 ≤ x-w.radius ∧ x+w.radius ≤ cap then ⟨x,w.radius⟩
  else w

def step (cap e : Int) (w : Window) (s : Samples) : Window :=
  if 4*e < bend s then
    if tilt s + 2*bend s + 8*e < 0 then shift cap w (w.center+w.radius)
    else if 2*bend s + 8*e < tilt s then shift cap w (w.center-w.radius)
    else if -bend s + 4*e ≤ tilt s ∧ tilt s + 4*e ≤ bend s then
      ⟨w.center,(w.radius+1)/2⟩
    else w
  else w

theorem shiftValid {cap : Int} {w : Window} (ok : valid cap w) (x : Int) :
    valid cap (shift cap w x) := by
  unfold shift
  split
  · simp only [valid] at *
    omega
  split
  · simp only [valid] at *
    omega
  exact ok

theorem invariant {cap : Int} {w : Window} (ok : valid cap w) (e : Int) (s : Samples) :
    valid cap (step cap e w s) := by
  unfold step
  split
  · split
    · exact shiftValid ok _
    split
    · exact shiftValid ok _
    split
    · simp only [valid] at *
      omega
    exact ok
  exact ok

theorem runValid {cap : Int} {w : Window} (ok : valid cap w) (e : Int)
    (xs : List Samples) :
    valid cap (xs.foldl (step cap e) w) := by
  induction xs generalizing w with
  | nil => exact ok
  | cons s xs ih => exact ih (invariant ok e s)

-- Expansion retains all old probes. A clipped translation still keeps
-- the old center as a fallback.
theorem retain {cap : Int} {w : Window} (ok : valid cap w) {x : Int}
    (hx : covers w x) :
    covers (shift cap w x) w.center ∧
    ((shift cap w x).radius = 2*w.radius → ∀ y, covers w y →
      covers (shift cap w x) y) := by
  unfold shift
  split <;> try split
  all_goals simp only [covers,valid] at * <;> constructor
  all_goals first | omega | (intro _ y hy; omega)

theorem halve {w : Window} (h : 1 < w.radius) :
    (w.radius+1)/2 < w.radius ∧ ∀ x : Int,
    -w.radius ≤ 2*(x-w.center) → 2*(x-w.center) ≤ w.radius →
    covers ⟨w.center,(w.radius+1)/2⟩ x := by
  simp only [covers]
  constructor
  · omega
  intro x _ _
  omega

-- A candidate center is deployed only when it is either the incumbent
-- or a strictly better next-block probe under the stated error budget.
theorem shiftCenter (cap : Int) (w : Window) (x : Int) :
    (shift cap w x).center = x ∨ (shift cap w x).center = w.center := by
  unfold shift
  split
  · exact Or.inl rfl
  split
  · exact Or.inl rfl
  exact Or.inr rfl

theorem descent {s t : Samples} {e : Int} (h : Near s t e)
    (cap : Int) (w : Window) (loss : Int → Int)
    (hl : loss (w.center-w.radius) = t.l) (hm : loss w.center = t.m)
    (hr : loss (w.center+w.radius) = t.r) :
    let u := step cap e w s
    u.center = w.center ∨ loss u.center < loss w.center := by
  dsimp only
  unfold step
  split
  · rename_i pos
    split
    · rename_i r
      rcases shiftCenter cap w (w.center+w.radius) with eq | eq
      · exact Or.inr (by rw [eq,hr,hm]; exact (rightSound h ⟨pos,r⟩).2.2)
      exact Or.inl eq
    split
    · rename_i l
      rcases shiftCenter cap w (w.center-w.radius) with eq | eq
      · exact Or.inr (by rw [eq,hl,hm]; exact (leftSound h ⟨pos,l⟩).2.2)
      exact Or.inl eq
    split <;> exact Or.inl rfl
  exact Or.inl rfl

-- Count accepted center changes over a finite sequence of loss functions.
-- The drift allowance is charged at the incumbent before each decision.
inductive Trace (cap e : Int) : Window → (Int → Int) → Nat → Int → Window → (Int → Int) → Prop
  | start (w f) : Trace cap e w f 0 0 w f
  | more {w f n d u g} (prev : Trace cap e w f n d u g)
      (s : Samples) (next : Int → Int) (drift : Int)
      (cost : next u.center ≤ g u.center + drift)
      (accuracy : Near s ⟨next (u.center-u.radius),next u.center,next (u.center+u.radius)⟩ e) :
      Trace cap e w f (n + if (step cap e u s).center = u.center then 0 else 1)
        (d+drift) (step cap e u s) next

theorem budget {cap e w f n d u g} (tr : Trace cap e w f n d u g) :
    g u.center + (n : Int) ≤ f w.center + d := by
  induction tr with
  | start => simp
  | @more n d u g prev s next drift cost accuracy ih =>
    have h := descent accuracy cap u next rfl rfl rfl
    dsimp only at h
    split
    · rename_i eq
      rw [eq]
      omega
    · omega

-- Executable witnesses in sixteenth-rate units. The same endpoint choice
-- can require a move with exact probes and a hold with uncertain probes.
theorem examples :
    step 48 0 ⟨16,4⟩ ⟨16,9,4⟩ = ⟨20,8⟩ ∧
    step 48 1 ⟨16,4⟩ ⟨16,9,4⟩ = ⟨16,4⟩ ∧
    step 48 0 ⟨16,4⟩ ⟨4,9,16⟩ = ⟨12,8⟩ ∧
    step 48 1 ⟨16,4⟩ ⟨16,9,16⟩ = ⟨16,2⟩ ∧
    step 48 0 ⟨16,4⟩ ⟨1,9,0⟩ = ⟨16,4⟩ ∧
    step 48 0 ⟨40,4⟩ ⟨16,9,4⟩ = ⟨44,4⟩ ∧
    step 48 0 ⟨44,4⟩ ⟨16,9,4⟩ = ⟨44,4⟩ := by decide

end MinArc.QuadraticRate.Moving

namespace MinArc.QuadraticRate.Moving.Prospective

-- Measure only what can change the decision. A common shift of all
-- three losses cancels from both the derivative and the curvature.
def offset (s : Samples) (k : Int) : Samples := ⟨s.l+k,s.m+k,s.r+k⟩

def span (a b c : Int) := max a (max b c) - min a (min b c)
def distance (s t : Samples) :=
  (span (t.l-s.l) (t.m-s.m) (t.r-s.r) + 1) / 2

theorem minimal (s t : Samples) (e : Int) :
    distance s t ≤ e ↔ ∃ k, Near (offset s k) t e := by
  simp only [distance,span,Near,offset]
  constructor
  · intro h
    refine ⟨min (t.l-s.l) (min (t.m-s.m) (t.r-s.r)) + e, ?_⟩
    omega
  rintro ⟨k,h⟩
  omega

theorem nonneg (s t : Samples) : 0 ≤ distance s t := by
  have h := (minimal s t _).mp (Int.le_refl (distance s t))
  obtain ⟨k,hk⟩ := h
  unfold Near at hk
  omega

theorem triangle (s t u : Samples) :
    distance s u ≤ distance s t + distance t u := by
  obtain ⟨i,hi⟩ := (minimal s t _).mp (Int.le_refl (distance s t))
  obtain ⟨j,hj⟩ := (minimal t u _).mp (Int.le_refl (distance t u))
  apply (minimal s u _).mpr
  refine ⟨i+j, ?_⟩
  simp only [Near,offset] at *
  omega

theorem unchanged (cap e : Int) (w : Window) (s : Samples) (k : Int) :
    step cap e w (offset s k) = step cap e w s := by
  have a : bend (offset s k) = bend s := by simp only [bend,offset]; omega
  have b : tilt (offset s k) = tilt s := by simp only [tilt,offset]; omega
  unfold step
  rw [a,b]

def probes (w : Window) (f : Int → Int) : Samples :=
  ⟨f (w.center-w.radius),f w.center,f (w.center+w.radius)⟩

theorem coveredMove (cap e : Int) (w : Window) (s : Samples) (f : Int → Int)
    (covered : distance s (probes w f) ≤ e) :
    (step cap e w s).center = w.center ∨ f (step cap e w s).center < f w.center := by
  obtain ⟨k,h⟩ := (minimal _ _ _).mp covered
  rw [← unchanged cap e w s k]
  exact descent h cap w f rfl rfl rfl

-- Without temporal restrictions the range bound is attained, even
-- allowing arbitrary common shifts. Both triples use the same score cap.
def bounded (s : Samples) (b : Int) : Prop :=
  0 ≤ s.l ∧ s.l ≤ b ∧ 0 ≤ s.m ∧ s.m ≤ b ∧ 0 ≤ s.r ∧ s.r ≤ b

theorem fallback {s t : Samples} {b : Int} (hs : bounded s b) (ht : bounded t b) :
    distance s t ≤ b := by
  apply (minimal s t b).mpr
  refine ⟨0, ?_⟩
  simp only [bounded,Near,offset] at *
  omega

theorem sharp (b : Int) (hb : 0 ≤ b) :
    bounded ⟨0,b,0⟩ b ∧ bounded ⟨b,0,b⟩ b ∧
      distance ⟨0,b,0⟩ ⟨b,0,b⟩ = b := by
  simp only [bounded,distance,span]
  omega

-- Recent-change predictor. The bound is computable before the next
-- block. Use aligned probes at exactly the same three rates.
def linear (p s : Samples) : Samples := ⟨2*s.l-p.l,2*s.m-p.m,2*s.r-p.r⟩
def allowance (p s : Samples) (b accel proxy : Int) :=
  min b (distance p s + accel + proxy)

theorem sameChange (p s : Samples) : distance s (linear p s) = distance p s := by
  simp only [distance,linear]
  rw [show 2*s.l-p.l-s.l = s.l-p.l by omega,
      show 2*s.m-p.m-s.m = s.m-p.m by omega,
      show 2*s.r-p.r-s.r = s.r-p.r by omega]

theorem forecast {p s t actual : Samples} {b accel proxy : Int}
    (hs : bounded s b) (ht : bounded actual b)
    (smooth : distance (linear p s) t ≤ accel)
    (accurate : distance t actual ≤ proxy) :
    distance s actual ≤ allowance p s b accel proxy := by
  have h := triangle s (linear p s) t
  rw [sameChange] at h
  have := triangle s t actual
  have hb := fallback hs ht
  unfold allowance
  omega

-- An arbitrary common jump need not block a well-supported move.
theorem commonJump :
    distance ⟨16,9,4⟩ ⟨1016,1009,1004⟩ = 0 ∧
    step 48 0 ⟨16,4⟩ ⟨16,9,4⟩ = ⟨20,8⟩ := by decide

end MinArc.QuadraticRate.Moving.Prospective

namespace MinArc.QuadraticRate.Moving.Prospective

-- The unrestricted worst-case guarantee leaves this controller frozen.
theorem rangeHold {s : Samples} {b : Int} (hs : bounded s b) (cap : Int) (w : Window) :
    step cap b w s = w := by
  have h : ¬4*b < bend s := by unfold bounded at hs; unfold bend; omega
  simp [step,h]

-- Alternative when drift is unknown. Use e BEFORE observing d, then
-- increase by nine ticks on a miss or decrease by one on a hit.
def adjust (e d : Int) := if e < d then e+9 else max 0 (e-1)

theorem adjustBound {b e d : Int} (he : 0 ≤ e ∧ e ≤ b+8)
    (hd : d ≤ b) : 0 ≤ adjust e d ∧ adjust e d ≤ b+8 := by
  unfold adjust
  split <;> omega

-- Prefixes record the deployed window, the upcoming threshold, the
-- number of blocks, and the count of moves that fail to strictly improve.
-- Feedback must cover all three rates of the window used for that decision.
inductive History (cap b : Int) : Window → Int → Nat → Nat → Prop
  | start (w : Window) : History cap b w 0 0 0
  | next {w e n bad} (prev : History cap b w e n bad)
      (s : Samples) (f : Int → Int)
      (hs : bounded s b) (hf : bounded (probes w f) b) :
      History cap b (step cap e w s) (adjust e (distance s (probes w f))) (n+1)
        (bad + if (step cap e w s).center = w.center ∨
          f (step cap e w s).center < f w.center then 0 else 1)

theorem potential {cap b w e n bad} (hb : 0 ≤ b) (h : History cap b w e n bad) :
    (0 ≤ e ∧ e ≤ b+8) ∧ 10*(bad : Int) ≤ (n : Int)+e := by
  induction h with
  | start => simp; omega
  | @next w e n bad prev s f hs hf ih =>
    refine ⟨adjustBound ih.1 (fallback hs hf), ?_⟩
    by_cases hit : distance s (probes w f) ≤ e
    · rw [if_pos (coveredMove cap e w s f hit)]
      unfold adjust
      split <;> omega
    · unfold adjust
      split <;> split <;> omega

theorem calibrated {cap b w e n bad} (hb : 0 ≤ b) (h : History cap b w e n bad) :
    10*(bad : Int) ≤ (n : Int)+b+8 := by
  have := potential hb h
  omega

end MinArc.QuadraticRate.Moving.Prospective

namespace MinArc.QuadraticRate.Moving.Prospective

def plans : List (List Nat) := ([6,7].flatMap fun mode =>
  [1,2].map fun k => [mode,256,k,47]) ++ [[8,256,2,47],[9,256,2,47]]

-- A pair selects before the feedback triple is known. Both triples
-- refer to the original probe window, even when the new center moves.
def pair (cap : Int) (w : Window) (e : Int) (s t : Samples) :=
  (step cap e w s, adjust e (distance s t))

theorem causal (cap : Int) (w : Window) (e : Int) (s t u : Samples) :
    (pair cap w e s t).1 = (pair cap w e s u).1 := rfl

theorem feedbackExamples :
    pair 48 ⟨16,4⟩ 0 ⟨16,9,4⟩ ⟨4,9,16⟩ = (⟨20,8⟩,9) ∧
    pair 48 ⟨20,8⟩ 9 ⟨16,9,4⟩ ⟨116,109,104⟩ = (⟨20,8⟩,8) := by decide

end MinArc.QuadraticRate.Moving.Prospective
