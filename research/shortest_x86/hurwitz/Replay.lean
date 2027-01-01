import Guarantees
namespace Hurwitz

abbrev Symbol := Fin 256
abbrev Row := Rank → Symbol

-- First hit among 0..6. The last slot also represents a miss.
def findRank (v : Row) (x : Symbol) (js : List Rank) :=
  js.foldr (fun j a => if v j = x then j else a) 7

def lookup (v : Row) (x : Symbol) := findRank v x (List.finRange 8)

theorem firstHit (v : Row) (x : Symbol) (before after : List Rank)
    (j : Rank) (miss : ∀ k ∈ before, v k ≠ x) (hit : v j = x) :
    findRank v x (before ++ j :: after) = j := by
  induction before with
  | nil => simp [findRank, hit]
  | cons a rest ih =>
    have ha := miss a (by simp)
    have hr := ih (fun k hk => miss k (by simp [hk]))
    simpa [findRank, ha] using hr

theorem fallback (v : Row) (x : Symbol) (js : List Rank)
    (miss : ∀ k ∈ js, v k ≠ x) : findRank v x js = 7 := by
  induction js with
  | nil => rfl
  | cons a rest ih =>
    have ha := miss a (by simp)
    have hr := ih (fun k hk => miss k (by simp [hk]))
    simpa [findRank, ha] using hr

def move (v : Row) (x : Symbol) (j : Rank) : Symbol :=
  if j.val = 0 then x else if j ≤ lookup v x then v ⟨j.val-1, by omega⟩ else v j

theorem movedFirst (v : Row) (x : Symbol) : move v x 0 = x := by simp [move]

theorem shifted (v : Row) (x : Symbol) (j : Rank) (h : 0 < j.val)
    (k : j ≤ lookup v x) : move v x j = v ⟨j.val-1, by omega⟩ := by
  simp [move, Nat.ne_of_gt h, k]

theorem untouched (v : Row) (x : Symbol) (j : Rank) (h : lookup v x < j) :
    move v x j = v j := by
  have hp : (lookup v x).val < j.val := h
  have hn : j.val ≠ 0 := by omega
  have nk : ¬ j ≤ lookup v x := Nat.not_le_of_gt hp
  simp [move, hn, nk]

def bucket (n : Nat) : Rank := ⟨min 7 n.log2, by omega⟩

theorem sameDistance (i pos : Nat) (valid : 1 ≤ pos ∧ pos ≤ i) :
    pos-1 < i ∧ bucket (i-(pos-1)) = bucket (i+1-pos) := by
  exact ⟨by omega, congrArg bucket (by omega)⟩

def nextRun (n : Nat) (last x : Symbol) := if x = last then n+1 else 1

theorem runProgress (n : Nat) (last x : Symbol) :
    0 < nextRun n last x ∧ (x ≠ last → nextRun n last x = 1) := by
  unfold nextRun
  split <;> simp_all

def train (r : Rank) (hi : Bool) : Int :=
  let a := signedWeight r
  let y : Int := if hi then 1 else -1
  if a*y < 3 then a+y else a

theorem training : ∀ r : Rank, ∀ hi : Bool,
    zigzag (train r hi) < 8 ∧
    signedWeight ⟨zigzag (train r hi) % 8, Nat.mod_lt _ (by decide)⟩ = train r hi := by
  decide +kernel

def put {A B : Type} [DecidableEq A] (f : A → B) (i : A) (v : B) :=
  fun j => if j = i then v else f j

structure Ranks where
  vocab : Nat → Row
  positions : Nat → Nat
  bytes : Nat → Symbol
  count : Nat
  last : Symbol
  run : Nat
  history : Nat
  pre : Nat
  fits : Nat → Nat → Fit

def learnRank (f : Nat → Fit) (c : Nat) (r : Rank) := put f c (observe (f c) r)

def learn (mode : Mask) (s : Ranks) (x : Symbol) : Ranks :=
  let c := s.last.val / 16
  let v := s.vocab s.pre
  let pos := s.positions s.history
  let w := x.val ||| 32
  let f := s.fits
  let f := if mode.val.testBit 0 then put f 0 (learnRank (f 0) c (lookup v x)) else f
  let f := if mode.val.testBit 1 && pos != 0 && s.bytes (pos-1) == x then
    put f 1 (learnRank (f 1) c (bucket (s.count+1-pos))) else f
  let f := if mode.val.testBit 2 && s.run != 0 && x != s.last then
    put f 2 (learnRank (f 2) c (bucket s.run)) else f
  { vocab := if mode.val.testBit 0 then put s.vocab s.pre (move v x) else s.vocab
    positions := if mode.val.testBit 1 then put s.positions s.history (s.count+1) else s.positions
    bytes := put s.bytes s.count x
    count := s.count+1
    last := x
    run := if mode.val.testBit 2 then nextRun s.run s.last x else s.run
    history := if mode.val.testBit 1 then (s.history*256+x.val)%65536 else s.history
    pre := if mode.val.testBit 0 then
      if 97 ≤ w ∧ w ≤ 122 then (s.pre*257+x.val)%65536 else 0 else s.pre
    fits := f }

theorem causalPositions (m : Mask) (s : Ranks) (x : Symbol)
    (h : ∀ j, s.positions j ≤ s.count) (j : Nat) :
    (learn m s x).positions j ≤ (learn m s x).count := by
  simp only [learn, put]
  have := h j
  split
  · unfold put; split <;> omega
  · omega

-- Bit-level interface. Caller supplies normalized intervals, nonnegative
-- evidence and a code point within the emitted child. Laplace adds one.
def cut (lo hi a b : Nat) := lo + (hi-lo)*(a+1)/(a+b+2)

theorem interior (lo hi a b : Nat) (h : lo < hi) :
    lo ≤ cut lo hi a b ∧ cut lo hi a b < hi := by
  have k := (Nat.div_lt_iff_lt_mul (show 0 < a+b+2 by omega)).mpr
    (Nat.mul_lt_mul_of_pos_left (show a+1 < a+b+2 by omega) (show 0 < hi-lo by omega))
  unfold cut
  refine ⟨Nat.le_add_right _ _, ?_⟩
  omega

structure Frame where
  lo : Nat
  hi : Nat
  code : Nat
  bit : Bool

def inside (f : Frame) (mid : Nat) : Prop :=
  f.lo < f.hi ∧ f.lo ≤ f.code ∧ f.code ≤ f.hi ∧
    (if f.bit then mid < f.code else f.code ≤ mid)

theorem decodeBit (f : Frame) (mid : Nat) (h : inside f mid) :
    decide (mid < f.code) = f.bit := by
  obtain ⟨_,_,_,h⟩ := h
  cases e : f.bit <;> simp [e] at h ⊢ <;> omega

variable {S : Type}
def valid (predict : S → Nat × Nat) (step : S → Bool → S) (s : S) : List Frame → Prop
  | [] => True
  | f :: fs => inside f (cut f.lo f.hi (predict s).1 (predict s).2) ∧
      valid predict step (step s f.bit) fs

def readBits (predict : S → Nat × Nat) (step : S → Bool → S) (s : S) :
    List Frame → List Bool × S
  | [] => ([],s)
  | f :: fs =>
    let bit := decide (cut f.lo f.hi (predict s).1 (predict s).2 < f.code)
    let rest := readBits predict step (step s bit) fs
    (bit :: rest.1,rest.2)

theorem synchronized (predict : S → Nat × Nat) (step : S → Bool → S)
    (s : S) (fs : List Frame) (h : valid predict step s fs) :
    readBits predict step s fs =
    (fs.map Frame.bit, (fs.map Frame.bit).foldl step s) := by
  induction fs generalizing s with
  | nil => rfl
  | cons f fs ih =>
    simp only [valid] at h
    simp only [readBits, decodeBit f _ h.1, ih _ h.2, List.map_cons, List.foldl_cons]

-- A coupled predictor may change forecasts. The neural transition remains
-- cacheable when its only inputs are the previous state and observed symbol.
variable {N : Type}
def coupled (m : Mask) (neural : N → Symbol → N) (s : N × Ranks) (x : Symbol) :=
  (neural s.1 x, learn m s.2 x)

theorem independentReplay (m : Mask) (neural : N → Symbol → N)
    (s : N × Ranks) (xs : List Symbol) :
    xs.foldl (coupled m neural) s =
      (xs.foldl neural s.1, xs.foldl (learn m) s.2) := by
  induction xs generalizing s with
  | nil => rfl
  | cons x xs ih => exact ih (coupled m neural s x)

-- Accumulate bits in the binary tree. A completed byte advances both
-- models once; intermediate nodes leave both byte states untouched.
abbrev Joint (N : Type) := (N × Ranks) × Nat

def pushBit (m : Mask) (neural : N → Symbol → N) (s : Joint N) (b : Bool) :
    Joint N :=
  let child := 2*s.2 + b.toNat
  if child < 256 then (s.1,child)
  else (coupled m neural s.1 ⟨child%256,Nat.mod_lt _ (by decide)⟩,1)

def arrive (m : Mask) (neural : N → Symbol → N) (s : N × Ranks)
    (bs : List Bool) := bs.foldl (pushBit m neural) (s,1)

theorem composed (m : Mask) (neural : N → Symbol → N)
    (mix : Joint N → Nat × Nat) (s : N × Ranks) (fs : List Frame)
    (h : valid mix (pushBit m neural) (s,1) fs) :
    readBits mix (pushBit m neural) (s,1) fs =
    (fs.map Frame.bit, arrive m neural s (fs.map Frame.bit)) :=
  synchronized mix (pushBit m neural) (s,1) fs h

end Hurwitz
