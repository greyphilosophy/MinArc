import Std
namespace DecodedGradient

-- Six disjoint banks. Inputs are the decoded key fields and Q16 bin.
theorem addresses (t b d p c : Nat) (ht : t < 8) (hb : b < 32)
    (hd : d < 16) (hp : p < 8) (hc : c < 256) :
    t < 8+b ∧ 8+b < 40+d*32+b ∧ 40+d*32+b < 552+p*8+t ∧
    552+p*8+t < 616+c*8+t ∧ 616+c*8+t < 2664+p*256+t*32+b ∧
    2664+p*256+t*32+b < 4712 := by omega

-- Integer decoder uses C++ truncation toward zero.
def offset (w r y p : Int) : Int :=
  max (-393216) (min 393216 (w + (r*(65536*y-p)).tdiv 1024))

theorem bounded (w r y p : Int) :
    -393216 ≤ offset w r y p ∧ offset w r y p ≤ 393216 := by
  unfold offset
  omega

theorem disabled (w y p : Int) (h : -393216 ≤ w ∧ w ≤ 393216) :
    offset w 0 y p = w := by
  simp [offset,Int.tdiv]
  <;> omega

-- Each active row carries six tangents. The rate itself is a variable
-- only in its own column. dp is the local probability derivative and
-- s is the sum of the six active tangents in the current column.
structure Jet where
  val : Int
  der : Int

def product (a b : Jet) : Jet :=
  ⟨a.val*b.val,a.der*b.val + a.val*b.der⟩

def step (w : Jet) (i k : Fin 6) (rate err dp s : Int) (sat : Bool) :=
  if sat then 0 else w.der +
    (product ⟨rate,if i = k then 1 else 0⟩ ⟨err,-(dp*s)⟩).der

theorem jacobian (w : Jet) (i k : Fin 6) (rate err dp s : Int) :
    step w i k rate err dp s false =
      w.der + (if i = k then err else 0) - rate*(dp*s) ∧
    step w i k rate err dp s true = 0 := by
  by_cases h : i = k <;> simp [step,product,h,Int.mul_neg] <;> omega

-- A positive diagonal denominator gives a descent direction before
-- projection, whenever the gradient is nonzero. Units are cleared.
theorem downhill (g delta denom : Int) (pos : denom > 0)
    (eq : denom * delta = -65*g) (nz : g ≠ 0) : g*delta < 0 := by
  by_cases h : g > 0
  · apply Int.mul_neg_of_pos_of_neg h
    by_cases bad : 0 ≤ delta
    case neg => omega
    have := Int.mul_nonneg (by omega : 0 ≤ denom) bad
    omega
  · apply Int.mul_neg_of_neg_of_pos (by omega)
    by_cases bad : delta ≤ 0
    case neg => omega
    have := Int.mul_nonpos_of_nonneg_of_nonpos (by omega : 0 ≤ denom) bad
    omega

-- Induct over an exact bit channel. The state includes causal contexts.
-- The encoder and decoder each forecast from their own state.
theorem replay {S P : Type} (predict : S → P) (update : S → Bool → S)
    (decode : P → P → Bool → Bool) (exact : ∀ p y, decode p p y = y)
    (bits : List Bool) (a b : S) (same : a = b) :
    (bits.foldl (fun pair y =>
      (update pair.1 y,update pair.2 (decode (predict pair.1) (predict pair.2) y)))
      (a,b)).1 =
    (bits.foldl (fun pair y =>
      (update pair.1 y,update pair.2 (decode (predict pair.1) (predict pair.2) y)))
      (a,b)).2 := by
  induction bits generalizing a b with
  | nil => exact same
  | cons x xs ih =>
    subst b
    simp only [List.foldl_cons,exact]
    exact ih _ _ rfl

def best (n : Nat) (xs : List Nat) := xs.foldl min n
def price (fixed : Nat) (body : Nat) := fixed + 6 + body
theorem paid (fixed old body : Nat) :
    price fixed body < fixed + old ↔ body + 6 < old := by
  unfold price
  omega

theorem selection (n : Nat) (xs : List Nat) :
    best n xs ≤ n ∧ (∀ x ∈ xs, best n xs ≤ x) ∧
    (best n xs = n ∨ best n xs ∈ xs) := by
  induction xs generalizing n with
  | nil => simp [best]
  | cons a xs ih =>
    obtain ⟨h,h',att⟩ := ih (min n a)
    simp only [best,List.foldl_cons,List.mem_cons] at *
    refine ⟨by omega,?_,?_⟩
    · intro x hx
      rcases hx with rfl | hx
      · omega
      · exact h' x hx
    · rcases att with eq | mem
      · by_cases cmp : n ≤ a
        · left; omega
        · right; left; omega
      · exact Or.inr (Or.inr mem)

-- Measured offers in bytes. Each new stream pays six rate bytes.

def CalgaryFixed := 171 + best 102400 [44985, 42086] + best 513864 [20009, 27043, 54286, 30271]
def CalgaryPrior := best (best 811415 [654357, 635248, 3141711])
    ([2525358, 561259, 561181, 560924, 560919, 560730, 561240, 561131, 561109, 560984, 561207, 561150, 561274, 561269, 560854, 560710, 560656, 560880, 560688].map (fun n => CalgaryFixed + n))
theorem Calgary_incumbent : CalgaryPrior = 622922 := by decide
theorem Calgary_minimum :
    best CalgaryPrior ([560669, 560518, 560514, 560521, 560519].map (price CalgaryFixed)) =
    622786 := by decide

def CanterburyFixed := 145 + best 514944 [20213, 27176, 54612, 30438]
def CanterburyPrior := best (best 440016 [362468, 336880, 2810873])
    ([2295840, 309532, 309625, 309318, 309457, 309155, 309652, 309400, 309617, 309339, 309638, 309405, 309547, 309522, 309287, 309134, 309112, 309326, 309141].map (fun n => CanterburyFixed + n))
theorem Canterbury_incumbent : CanterburyPrior = 329470 := by decide
theorem Canterbury_minimum :
    best CanterburyPrior ([309051, 309019, 309007, 308993, 308995].map (price CanterburyFixed)) =
    329357 := by decide

end DecodedGradient
