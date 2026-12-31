import Std

namespace Neural
-- Three trits select the recurrent, lexical and hidden update multipliers.
abbrev Model := Fin 27
abbrev Layout := Fin 8
def trits (m : Model) := [m.val%3, m.val/3%3, m.val/9]
def gains (m : Model) :=
  [#[10,8,12][m.val%3]!, #[12,10,14][m.val/3%3]!, #[4,3,5][m.val/9]!]

def delta (a b : Nat) := if a == b then 0 else 1
def distance (m w : Model) :=
  ((trits m).zipWith delta (trits w)).sum

def fixed := 61369
def models := List.finRange 27
def layouts := List.finRange 8
def pending (floor : Model → Nat) (n : Nat) :=
  models.filter fun m => decide (floor m < n)
def schedule (floor : Model → Nat) (n : Nat) (w : Model) :=
  (pending floor n).mergeSort fun a b => distance a w ≤ distance b w

theorem covers : ∀ m : Model, m ∈ models := by decide
theorem coversLayout : ∀ l : Layout, l ∈ layouts := by decide

theorem required (f : Model → Nat) (n : Nat) (w m : Model) :
    m ∈ schedule f n w ↔ f m < n := by
  simp [schedule, pending, covers m]

-- Changing mixer gains cannot feed back into a recurrent state machine
-- whose transition uses only its previous state and the decoded outcome.
def replay {S X F Y : Type} (step : S → X → S) (emit : S → X → F)
    (mix : F → Y) (s : S) : List X → List Y
  | [] => []
  | x :: xs => mix (emit s x) :: replay step emit mix (step s x) xs

theorem cache {S X F Y : Type} (step : S → X → S) (emit : S → X → F)
    (mix : F → Y) (s : S) (xs : List X) :
    replay step emit mix s xs = (replay step emit id s xs).map mix := by
  induction xs generalizing s with
  | nil => rfl
  | cons x xs ih => simp [replay, ih]

def price (main : Model → Nat) (packed : Model → Layout → Nat)
    (m : Model) (l : Layout) (expanded : Bool) :=
  fixed + main m + packed m l + if expanded then 18 else 0

def closed (main : Model → Nat) (bound : Model → Layout → Nat) (n : Nat) :=
  models.all fun m => layouts.all fun l => decide (n ≤ fixed + main m + bound m l)

theorem cap (n payload sent rest : Nat) (h : n ≤ fixed + payload + sent) :
    n ≤ fixed + payload + (sent + rest) := by omega

theorem minimum (main : Model → Nat) (bound packed : Model → Layout → Nat)
    (w : Model) (v : Layout) (n : Nat) (sound : ∀ m l, bound m l ≤ packed m l)
    (exactWin : price main packed w v false = n) (done : closed main bound n = true) :
    ∀ m l e, price main packed w v false ≤ price main packed m l e := by
  intro m l e
  have row := List.all_eq_true.mp done m (covers m)
  have h := of_decide_eq_true (List.all_eq_true.mp row l (coversLayout l))
  have low := sound m l
  rw [exactWin]
  unfold price
  omega

def jobs := models.map fun w =>
  [gains w, (schedule (fun _ => fixed) 569445 w).map Fin.val]

example : closed (fun _ => 493661) (fun _ _ => 0) 569445 = false := by decide
end Neural

namespace Neural

-- Compose changes in the three independent ternary coordinates. Wrapping
-- twice and then once again returns the original coordinate.
inductive Edit where
  | base
  | recurrent (prev : Edit)
  | word (prev : Edit)
  | hidden (prev : Edit)
  | compose (left right : Edit)

def join (x y : Model) : Model :=
  let i := (x.val%3 + y.val%3)%3
  let j := (x.val/3%3 + y.val/3%3)%3
  let k := (x.val/9 + y.val/9)%3
  ⟨i + 3*j + 9*k, by omega⟩

def normalize : Edit → Model
  | .base => 0
  | .recurrent p => join (normalize p) 1
  | .word p => join (normalize p) 3
  | .hidden p => join (normalize p) 9
  | .compose a b => join (normalize a) (normalize b)

def twice (n : Nat) (f : Edit → Edit) (p : Edit) :=
  if n == 0 then p else if n == 1 then f p else f (f p)

def synth (m : Model) :=
  twice (m.val/9) .hidden (twice (m.val/3%3) .word (twice (m.val%3) .recurrent .base))

theorem reaches : ∀ m : Model, normalize (synth m) = m := by decide

-- The mixer can have state and must still be retrained. The cached
-- residual sequence is the only object shared between mixer runs.
theorem replayMixer {S X F Y M : Type} (step : S → X → S) (emit : S → X → F)
    (scale : F → Y) (mix : M → Y → M) (s : S) (init : M) (xs : List X) :
    (replay step emit scale s xs).foldl mix init =
      ((replay step emit id s xs).map scale).foldl mix init := by
  rw [cache step emit scale]

theorem ageSpelling (age uses : Nat) :
    (let bucket := age; 32 * bucket + uses) = 32 * age + uses := rfl

end Neural
