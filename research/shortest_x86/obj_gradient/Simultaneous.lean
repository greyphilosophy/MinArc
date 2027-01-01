import Std

namespace ObjJoint

structure Plan where
  wide : Bool
  recurrent : Bool
  attention : Bool
  specialized : Bool
  quarter : Bool
  deriving DecidableEq, Repr

def Plan.width (p : Plan) := if p.wide then 512 else 64
def Plan.heads (p : Plan) := if p.specialized then 512 else 32
def Plan.key (p : Plan) :=
  p.wide.toNat + 2*p.recurrent.toNat + 4*p.attention.toNat +
    8*p.specialized.toNat + 16*p.quarter.toNat

def decode (i : Nat) : Plan :=
  ⟨i.testBit 0, i.testBit 1, i.testBit 2, i.testBit 3, i.testBit 4⟩

theorem coverage (p : Plan) : decode p.key = p ∧ p.key < 32 := by
  rcases p with ⟨w,r,a,s,q⟩
  cases w <;> cases r <;> cases a <;> cases s <;> cases q <;> decide

def menu := (List.range 32).map decode

theorem exhaustive (p : Plan) : p ∈ menu := by
  exact List.mem_map.mpr ⟨p.key,List.mem_range.mpr (coverage p).2,(coverage p).1⟩

theorem uniqueMenu : menu.Nodup ∧ menu.length = 32 := by decide

-- Dimensions and routing of the residual head. The full decoder also
-- carries the unchanged teacher, history and adaptive embedding weights.
abbrev Vec (p : Plan) (T : Type) := Fin p.width → T

def route (p : Plan) (op lane sign : Nat) :=
  lane*2 + sign + (if p.specialized then (op/16)*32 else 0)

theorem routeBound (p : Plan) (op lane sign : Nat)
    (ho : op < 256) (hl : lane < 16) (hs : sign < 2) :
    route p op lane sign < p.heads ∧ op*32+lane*2+sign < 8192 := by
  unfold route Plan.heads
  split <;> omega

theorem attentionBound (op slot : Nat) (ho : op < 256) (hs : slot < 4) :
    op/4*4 + slot < 256 := by omega

def hidden {T : Type} (p : Plan) (combine : T → T → T → T) (zero : T)
    (embedding previous attended : Vec p T) : Vec p T :=
  fun i => combine (embedding i) (if p.recurrent then previous i else zero)
    (if p.attention then attended i else zero)

theorem inactive {T : Type} (p : Plan) (f : T → T → T → T) (z : T)
    (e h a : Vec p T) (hr : p.recurrent = false) (ha : p.attention = false) :
    hidden p f z e h a = fun i => f (e i) z z := by
  funext i
  simp [hidden, hr, ha]

-- Every active hidden coordinate can depend on both state and attention.
theorem simultaneous {T : Type} (q : Bool) (f : T → T → T → T) (z : T)
    (e h a : Vec ⟨true,true,true,true,q⟩ T) :
    hidden ⟨true,true,true,true,q⟩ f z e h a = fun i => f (e i) (h i) (a i) := rfl

-- The online predictor commits to a forecast before receiving the label.
def trace {S X Y : Type} (plan : Plan) (predict : Plan → S → X → Nat)
    (learn : Plan → S → X → Nat → Y → S) (s : S) : List (X × Y) → List Nat
  | [] => []
  | (x,y)::xs =>
    let p := predict plan s x
    p :: trace plan predict learn (learn plan s x p y) xs

theorem causal {S X Y : Type} (plan : Plan) (predict : Plan → S → X → Nat)
    (learn : Plan → S → X → Nat → Y → S) (s : S) (pre : List (X × Y))
    (x : X) (a b : Y) (left right : List (X × Y)) :
    (trace plan predict learn s (pre ++ (x,a)::left)).take (pre.length+1) =
    (trace plan predict learn s (pre ++ (x,b)::right)).take (pre.length+1) := by
  induction pre generalizing s with
  | nil => simp [trace]
  | cons xy rest ih =>
    rcases xy with ⟨k,v⟩
    simp only [List.cons_append, trace, List.length_cons, List.take_succ_cons]
    rw [ih]

structure Price where
  main : Nat
  packed : Nat
  deriving DecidableEq

-- Packed includes the first 4,800 geo bytes. Charge only the remainder.
def Price.total (v : Price) := v.main + v.packed + 37467 + 4573 + 18249 + 1080
def base : Price := ⟨493002,14768⟩
def gap (v : Price) : Int := 9106 + (v.total : Int) - base.total

theorem accounting (v : Price) :
    gap v = 9106 + ((v.main : Int) - 493002) + ((v.packed : Int) - 14768) := by
  simp only [gap, Price.total, base]
  omega

theorem accept (v : Price) : gap v < 9106 ↔ v.total < base.total := by
  unfold gap
  omega

-- Four-way finite difference on the Boolean cube at a fixed learning rate.
def cross (f : Nat → Int) :=
  f 15 - f 14 - f 13 - f 11 - f 7 +
  f 12 + f 10 + f 9 + f 6 + f 5 + f 3 -
  f 8 - f 4 - f 2 - f 1 + f 0

theorem separable (w r a s : Nat → Int) :
    cross (fun i => w (i%2) + r (i/2%2) + a (i/4%2) + s (i/8%2)) = 0 := by
  unfold cross
  simp only [Nat.reduceMod, Nat.reduceDiv]
  omega

theorem crossCost (v : Nat → Price) :
    cross (fun i => gap (v i)) =
    cross (fun i => ((v i).main : Int)) + cross (fun i => ((v i).packed : Int)) := by
  simp only [cross, accounting]
  omega

end ObjJoint
