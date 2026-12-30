import Std

/-! General's post-OCX1 weight recipes. The model takes integer features
and measured terminated stream lengths as inputs. -/
namespace GeneralWeights

inductive Family where
  | online | procedural | rankTwo | recursive | hyper
  deriving DecidableEq, Repr

def index : Family → Nat
  | .online => 0 | .procedural => 1 | .rankTwo => 2 | .recursive => 3 | .hyper => 4

def mode (f : Family) (fast : Bool) := 5 + 2 * index f + fast.toNat

theorem fits (f : Family) (fast : Bool) :
    5 ≤ mode f fast ∧ mode f fast ≤ 14 := by
  cases f <;> cases fast <;> decide

theorem unique (f g : Family) (a b : Bool) (h : mode f a = mode g b) :
    f = g ∧ a = b := by
  cases f <;> cases g <;> cases a <;> cases b <;> simp_all [mode,index]

structure Features where
  bucket : Nat
  ctx : Nat
  pre : Nat
  depth : Nat
  active : Nat
  sign : Int
  delta : Int

abbrev Tap := Nat × Int
abbrev Bank := Nat → Int

-- Common taps and full online table.
def shared (x : Features) : List Tap :=
  [(x.bucket,16*x.sign),(16+x.depth+8*x.active,x.delta)]

def dense (x : Features) : List Tap :=
  [(32+16*x.ctx+x.bucket,16*x.sign),(2112+x.pre,12)]

theorem online_bounds (c b p : Nat) (hc : c < 128) (hb : b < 16) (hp : p < 256) :
    32+16*c+b < 2112 ∧ 2112+p < 8192 := by omega

-- Procedural projection. The hash is a shared deterministic function.
def projection (h : Nat → Nat) (key : Nat) : List Tap :=
  let a := h key
  let b := h (a+1)
  let c := h (b+1)
  [(32+a%2048,if a/2048%2 = 1 then 10 else -10),
   (2080+b%2048,if b/2048%2 = 1 then 10 else -10),
   (4128+c%2048,if c/2048%2 = 1 then 10 else -10)]

theorem projection_bounds (h : Nat → Nat) (k : Nat) (t : Tap)
    (ht : t ∈ projection h k) : t.1 < 8192 := by
  simp only [projection,List.mem_cons,List.not_mem_nil,or_false] at ht
  rcases ht with rfl | rfl | rfl <;> dsimp <;> omega

-- Two learned row coefficients multiply a fixed two-entry column.
def rankTwo (x : Features) : List Tap :=
  [(32+2*x.ctx,16*x.sign),(33+2*x.ctx,2*((x.bucket:Int)-7)*x.sign)]

def dot (w : Bank) : List Tap → Int
  | [] => 0
  | (a,v)::ts => w a*v + dot w ts

theorem factorization (w : Bank) (x : Features) :
    dot w (rankTwo x) =
      w (32+2*x.ctx)*(16*x.sign) +
      w (33+2*x.ctx)*(2*((x.bucket:Int)-7)*x.sign) := by
  simp [dot, rankTwo]

-- Recursive sharing uses a single table across the prefix ancestry.
def ascend (b p : Nat) (v : Int) : Nat → List Tap
  | 0 => []
  | n+1 => if p = 0 then [] else
      (32+16*p+b,v)::ascend b (p/2) (v/2) n

theorem depth_bound (b p : Nat) (v : Int) (n : Nat) :
    (ascend b p v n).length ≤ n := by
  induction n generalizing p v with
  | zero => simp [ascend]
  | succ n ih =>
    simp only [ascend]
    split
    · simp
    · exact Nat.succ_le_succ (ih _ _)

theorem ancestor (p : Nat) (hp : p > 0) : p / 2 < p := by omega

-- A two-unit clipped network generates the three output coefficients.
def clip (v : Int) := min 16 (max 0 v)
def hyper (x : Features) : List Tap :=
  let a := clip (2*(x.bucket:Int)+4*(x.active:Int)-8)
  let h := clip (3*(x.depth:Int)-(x.bucket:Int)+4)
  [(32+3*x.ctx,(16-a)*x.sign),(33+3*x.ctx,a*x.sign),(34+3*x.ctx,(h-a)*x.sign)]

theorem hyper_bounds (a h : Int) :
    0 ≤ 16-clip a ∧ 16-clip a + clip a = 16 ∧
    -16 ≤ clip h-clip a ∧ clip h-clip a ≤ 16 := by
  unfold clip
  omega

def taps (hash : Nat → Nat) (f : Family) (fast : Bool) (x : Features) :=
  shared x ++ match f with
    | .online => dense x
    | .procedural => projection hash ((x.ctx*256+x.pre)*16+x.bucket+
        (if fast then 7919 else 104729))
    | .rankTwo => rankTwo x
    | .recursive => ascend x.bucket x.pre (16*x.sign) 3
    | .hyper => hyper x

def correct (q sum : Int) :=
  let shift := min 2048 (max (-2048) (sum.tdiv 256))
  min 65535 (max 1 (q+(shift*q*(65536-q)).tdiv (2^28)))

theorem range_ok (q sum : Int) :
    1 ≤ correct q sum ∧ correct q sum ≤ 65535 := by
  simp only [correct]
  omega

def step (err : Int) (fast : Bool) (w : Bank) (t : Tap) : Bank :=
  let d : Int := if fast then 4096 else 16384
  let z := err*t.2
  let k := (z+(if z ≥ 0 then d/2 else -(d/2))).tdiv d
  fun j => if j = t.1 then min 16384 (max (-16384) (w j+k)) else w j

theorem stable (err : Int) (fast : Bool) (w : Bank) (t : Tap)
    (hw : ∀ j, -16384 ≤ w j ∧ w j ≤ 16384) (j : Nat) :
    -16384 ≤ step err fast w t j ∧ step err fast w t j ≤ 16384 := by
  specialize hw j
  unfold step
  split <;> omega

-- The decoder uses the exact same post-label state transition.
abbrev Event := Int × List Tap × Int
def update (fast : Bool) (w : Bank) (e : Event) :=
  e.2.1.foldl (step (65536*e.2.2 - correct e.1 (dot w e.2.1)) fast) w

-- The encoder advances every recipe. A decoder advances just the one
-- identified by the stored mode. They agree after every shared prefix.
abbrev Recipe := Family × Bool
abbrev Observation := Int × Features × Int
def advance (hash : Nat → Nat) (r : Recipe) (w : Bank) (e : Observation) :=
  update r.2 w (e.1, taps hash r.1 r.2 e.2.1, e.2.2)

def advanceAll (hash : Nat → Nat) (banks : Recipe → Bank) (e : Observation) :=
  fun r => advance hash r (banks r) e

theorem synchronized (hash : Nat → Nat) (r : Recipe) (banks : Recipe → Bank)
    (events : List Observation) :
    (events.foldl (advanceAll hash) banks) r =
      events.foldl (advance hash r) (banks r) := by
  induction events generalizing banks with
  | nil => rfl
  | cons e es ih =>
    exact ih (advanceAll hash banks e)

theorem same_probability (hash : Nat → Nat) (r : Recipe) (banks : Recipe → Bank)
    (events : List Observation) (q : Int) (x : Features) :
    correct q (dot (events.foldl (advanceAll hash) banks r) (taps hash r.1 r.2 x)) =
    correct q (dot (events.foldl (advance hash r) (banks r)) (taps hash r.1 r.2 x)) := by
  rw [synchronized]

-- Modes occupy one byte inside each ten-byte descriptor, including the
-- earlier OCX1 mode. No seed bytes or learned weight tables are appended.
def total (fixed stream : Nat) := fixed + 1 + stream
def selectPrice (base : Nat) (offers : List Nat) := offers.foldl min base

theorem selection (base fixed : Nat) (offers : List Nat) :
    total fixed (selectPrice base offers) ≤ total fixed base ∧
    ∀ x ∈ offers, total fixed (selectPrice base offers) ≤ total fixed x := by
  induction offers generalizing base with
  | nil => simp [selectPrice]
  | cons y ys ih =>
    obtain ⟨h,rest⟩ := ih (min base y)
    simp only [selectPrice,List.foldl_cons,total,List.mem_cons] at *
    constructor
    · omega
    · intro x hx
      rcases hx with rfl | hx
      · omega
      · exact rest x hx

-- Arithmetic byte counts exported from the two full encoder runs.
-- Modes 5 through 14 are listed in order. The fixed part includes the
-- winning raster and numeric streams plus every header except this mode.
def calgaryOffers := [561181,560924,560919,560730,561240,561131,561109,560984,561207,561150]
def canterburyOffers := [309625,309318,309457,309155,309652,309400,309617,309339,309638,309405]

theorem calgary_price :
    selectPrice 561259 calgaryOffers = 560730 ∧
    calgaryOffers[3]? = some 560730 ∧
    total (171-1+42086+20009) (selectPrice 561259 calgaryOffers) = 622996 := by decide

theorem canterbury_price :
    selectPrice 309532 canterburyOffers = 309155 ∧
    canterburyOffers[3]? = some 309155 ∧
    total (145-1+20213) (selectPrice 309532 canterburyOffers) = 329513 := by decide

theorem pair_cost :
    (622996+329513+89152:Nat) = 623525+329890+85056+3190 := by decide

end GeneralWeights
