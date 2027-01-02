import Std

namespace MinArc.Trust

-- Fixed 32×27 family. Rates are in 64ths, steering in 16ths, budget in log2 bits.
abbrev V := List Int
def valid (p : V) : Bool :=
  match p with
  | [a,b,s,t] => decide (0 < b ∧ b < a ∧ a ≤ 64 ∧ 0 ≤ s ∧ s ≤ 16 ∧ 1 ≤ t ∧ t ≤ 29)
  | _ => false

structure Artifact where
  packet : Nat
  reader : Nat
  file : Nat
  output : List UInt8

def admissible (p : V) (x : List UInt8) (a : Artifact) :=
  valid p = true ∧ a.output = x ∧ a.packet + a.reader = a.file

theorem charged (p x a) (h : admissible p x a) :
    a.output = x ∧ a.file - a.packet = a.reader := by
  obtain ⟨_,e,r⟩ := h
  exact ⟨e, by omega⟩

def axis : V := [-1,0,1]
def box := axis.flatMap fun a => axis.flatMap fun b =>
  axis.flatMap fun c => axis.map fun d => [a,b,c,d]
def stencil := box.filter fun v => (v.filter (· != 0)).length ≤ 2
theorem coverage : stencil.length = 33 ∧ stencil.Nodup := by decide

def dims := List.range 4
def pairs := dims.flatMap fun i => (dims.filter (i < ·)).map fun j => (i,j)
def unit (i : Nat) (s : Int) := dims.map fun j => if j = i then s else 0
def add (x y : V) := List.zipWith (· + ·) x y
def mul (x y : V) := List.zipWith (· * ·) x y
def center : V := [11,6,8,17]
def step : V := [2,1,4,1]
def plans (c h : V) := stencil.map fun v => add c (mul h v)

-- Central differences in normalized stencil units. Keep integer numerators.
def grad2 (p m : Int) := p-m
def diag (p m z : Int) := p+m-2*z
def cross4 (pp pm mp mm : Int) := pp-pm-mp+mm
theorem axisExact (p m z : Int) :
    2*z + grad2 p m + diag p m z = 2*p ∧
    2*z - grad2 p m + diag p m z = 2*m := by
  unfold grad2 diag
  omega

theorem separable (a b c d : Int) :
    cross4 (a+c) (a+d) (b+c) (b+d) = 0 := by
  unfold cross4
  omega

def fit (prices : V) : V :=
  let cost := fun v => (stencil.zip prices).lookup v |>.getD 0
  let z := cost [0,0,0,0]
  [z] ++ (dims.map fun i => grad2 (cost (unit i 1)) (cost (unit i (-1)))) ++
    (dims.map fun i => diag (cost (unit i 1)) (cost (unit i (-1))) z) ++
    (pairs.map fun (i,j) =>
      let f := fun a b => cost (add (unit i a) (unit j b))
      cross4 (f 1 1) (f 1 (-1)) (f (-1) 1) (f (-1) (-1)))

-- x in quarter steps, score in 1/64 byte units.
def score (m x : V) : Int :=
  64*m[0]! + (dims.map fun i => 8*m[i+1]!*x[i]! + 2*m[i+5]!*x[i]!*x[i]!).sum +
    (pairs.zipIdx.map fun ((i,j),k) => m[k+9]!*x[i]!*x[j]!).sum

def span (r : Nat) := (List.range (2*r+1)).map fun (n : Nat) => (n:Int)-r
def width (r : Nat) : V :=
  if r = 1 then [1,1,1,1] else if r = 2 then step else [4,2,4,2]
def region (r : Nat) :=
  let h := width r
  (span h[0]!.toNat).flatMap fun a => (span h[1]!.toNat).flatMap fun b =>
    (span h[2]!.toNat).flatMap fun s => (span h[3]!.toNat).map fun t => [a,b,s,t]

def candidates (c : V) (r : Nat) (seen : List V) :=
  (region r).filter fun v => valid (add c v) && !seen.contains (add c v)

def adjust (r : Nat) (base predicted actual : Int) : Nat :=
  let gain := 64*base-predicted
  if gain > 0 ∧ 4*(64*actual-predicted).natAbs ≤ gain then min 3 (r+1)
  else r/2

-- A finite surrogate minimum needs no assumption about convexity.
def best (f : V → Int) (a : V) : List V → V
  | [] => a
  | b::bs => best f (if f b < f a then b else a) bs

theorem minimum (f : V → Int) (a : V) (xs : List V) :
    best f a xs ∈ a::xs ∧ ∀ b ∈ a::xs, f (best f a xs) ≤ f b := by
  induction xs generalizing a with
  | nil => simp [best]
  | cons b bs ih =>
    rw [best]
    split
    · obtain ⟨h,k⟩ := ih b
      refine ⟨List.mem_cons_of_mem _ h, ?_⟩
      intro z hz
      rcases List.mem_cons.mp hz with rfl|hz
      · exact Int.le_trans (k b (by simp)) (by omega)
      · exact k z hz
    · obtain ⟨h,k⟩ := ih a
      constructor
      · simp only [List.mem_cons] at *
        exact h.imp_right Or.inr
      · intro z hz
        simp only [List.mem_cons] at hz
        rcases hz with rfl|rfl|hz
        · exact k _ (by simp)
        · exact Int.le_trans (k a (by simp)) (by omega)
        · exact k _ (by simp [hz])

def recommend (prices c : V) (r : Nat) (seen : List V) : List V :=
  let m := fit prices
  let scale := (width r).map fun h => 4 / h
  let f := fun v => score m (mul v scale)
  let pool := candidates c r seen
  let draw := fun (state : List V × List V) (_ : Nat) =>
    match state.1 with
    | [] => state
    | a::xs =>
      let w := best f a xs
      (state.1.erase w, state.2 ++ [f w :: add c w])
  m :: ((List.range 4).foldl draw (pool, [])).2

-- Only a proved lower envelope permits exclusion.
theorem prune (q err actual incumbent : Int)
    (bound : q - err ≤ 64*actual) (cut : 64*incumbent ≤ q - err) :
    incumbent ≤ actual := by omega

theorem regional (xs : List V) (cost lower : V → Int) (w : V)
    (sound : ∀ x ∈ xs, lower x ≤ cost x)
    (cut : ∀ x ∈ xs, cost w ≤ lower x) :
    ∀ x ∈ xs, cost w ≤ cost x :=
  fun x h => Int.le_trans (cut x h) (sound x h)

theorem bounded (r : Nat) (h : r ≤ 3) (a p c : Int) :
    adjust r a p c ≤ 3 := by
  simp only [adjust]
  split <;> omega

theorem accept (old trial : Nat) : min old trial ≤ old := Nat.min_le_left _ _
end MinArc.Trust
