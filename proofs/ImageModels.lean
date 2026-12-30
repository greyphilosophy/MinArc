import Std

/-! Image primitives for General. These specifications describe the reversible
    operations and causal state at the interface to the entropy coder.
    The native parser, range coder, zlib and measured lengths are external. -/
namespace ImageModels

-- 1. Header-driven routing and lossless separation of the row padding.
inductive Kind where | plain | bmp | jpeg
  deriving DecidableEq

def detect : List Nat → Kind
  | 66 :: 77 :: _ => .bmp
  | 255 :: 216 :: _ => .jpeg
  | _ => .plain

theorem independent_of_tail (x y : Nat) (a b : List Nat) :
    detect (x::y::a) = detect (x::y::b) := by
  unfold detect
  split <;> simp_all

def stride (bits : Nat) := 4 * ((bits + 31) / 32)

theorem aligned (bits : Nat) :
    stride bits % 4 = 0 ∧ bits ≤ 8 * stride bits ∧ 8 * stride bits < bits + 32 := by
  unfold stride
  omega

theorem row_bounds (off n step height y : Nat)
    (valid : off + step * height ≤ n) (prior : y < height) :
    off + step * y + step ≤ n := by
  have h := Nat.mul_le_mul_left step prior
  rw [Nat.mul_succ] at h
  omega

abbrev Row := List Nat × List Nat

def splitRows : List Row → List Nat × List Nat
  | [] => ([],[])
  | (data,pad)::xs =>
    let rest := splitRows xs
    (data ++ rest.1, pad ++ rest.2)

def mergeRows : List (Nat × Nat) → List Nat → List Nat → List Nat
  | [],_,_ => []
  | (n,p)::xs,data,pad =>
    data.take n ++ pad.take p ++ mergeRows xs (data.drop n) (pad.drop p)

theorem padding_exact (rows : List Row) :
    mergeRows (rows.map fun x => (x.1.length,x.2.length)) (splitRows rows).1
      (splitRows rows).2 = rows.flatMap (fun r => r.1 ++ r.2) := by
  induction rows with
  | nil => rfl
  | cons row rows ih =>
    rcases row with ⟨data,pad⟩
    simp [mergeRows,splitRows,ih]

-- 2. Centered channel differences and predictor errors are modulo 256.
def color (b g r : Int) := (g, (b-g+128)%256, (r-g+128)%256)

def uncolor (v : Int × Int × Int) :=
  ((v.2.1 + v.1 - 128)%256, v.1, (v.2.2 + v.1 - 128)%256)

theorem green_exact (b g r : Int) (hb : 0 ≤ b ∧ b < 256) (hr : 0 ≤ r ∧ r < 256) :
    uncolor (color b g r) = (b,g,r) := by
  simp only [uncolor,color,Prod.mk.injEq]
  exact ⟨by omega, trivial, by omega⟩

def med (l t tl : Int) := min (max l t) (max (min l t) (l+t-tl))
theorem med_bounded (l t tl : Int) : min l t ≤ med l t tl ∧ med l t tl ≤ max l t := by
  unfold med
  omega

def foldError (v pred : Int) :=
  let e := (v-pred+128)%256-128
  if e < 0 then -2*e-1 else 2*e

def unfoldError (s pred : Int) :=
  (pred + (if s%2=0 then s/2 else -((s+1)/2)))%256

theorem residual_exact (v p : Int) (hv : 0 ≤ v ∧ v < 256) :
    0 ≤ foldError v p ∧ foldError v p < 256 ∧ unfoldError (foldError v p) p = v := by
  unfold unfoldError foldError
  dsimp
  split <;> split <;> omega

-- 3. Huffman amplitude, sign extension, DC difference and byte stuffing.
-- The positive threshold is half the size category's full range.
def extend (word threshold : Int) :=
  if word < threshold then word + 1 - 2*threshold else word

def amplitude (coef threshold : Int) :=
  if coef < 0 then coef + 2*threshold - 1 else coef

theorem coefficient_bits (word t : Int) (hw : 0 ≤ word ∧ word < 2*t) :
    amplitude (extend word t) t = word := by
  unfold amplitude extend
  split <;> split <;> omega

def dc (prev diff : Int) (restart : Bool) := (if restart then 0 else prev) + diff

theorem dc_exact (prev diff : Int) (restart : Bool) :
    dc prev diff restart - (if restart then 0 else prev) = diff := by
  unfold dc
  omega

def stuff : List Nat → List Nat
  | [] => []
  | b::bs => if b=255 then 255::0::stuff bs else b::stuff bs

def unstuff : List Nat → List Nat
  | [] => []
  | b::bs => b :: (if b=255 then unstuff bs.tail else unstuff bs)
termination_by xs => xs.length
decreasing_by all_goals simp <;> omega

theorem stuffing_exact (xs : List Nat) : unstuff (stuff xs) = xs := by
  induction xs with
  | nil => simp [unstuff,stuff]
  | cons b xs ih =>
    by_cases h : b=255 <;> simp [stuff,unstuff,h,ih]

-- The north slot of an interleaved block is read before it is overwritten.
theorem causal_block (row col width : Nat) (w : 0 < width) :
    row * width + col < (row + 1) * width + col ∧
    row * width + col < row * width + (col + 1) := by
  rw [Nat.succ_mul]
  omega

-- 4. Integer error feedback. Int.tdiv matches signed C++ truncation.
def step (w y p x : Int) :=
  min 12288 (max (-8192) (w + ((65536*y-p)*x).tdiv 262144))

theorem clipped (w y p x : Int) : -8192 ≤ step w y p x ∧ step w y p x ≤ 12288 := by
  unfold step
  omega

theorem update_sign (w p x : Int) (hw : -8192 ≤ w ∧ w ≤ 12288)
    (hp : 1 ≤ p ∧ p ≤ 65535) (hx : 0 ≤ x) :
    w ≤ step w 1 p x ∧ step w 0 p x ≤ w := by
  have pos := Int.mul_nonneg (show 0 ≤ 65536*1-p by omega) hx
  have neg := Int.mul_nonpos_of_nonpos_of_nonneg (show 65536*0-p ≤ 0 by omega) hx
  have a := Int.tdiv_nonneg pos (show (0:Int) ≤ 262144 by decide)
  have b := Int.tdiv_nonneg (Int.neg_nonneg_of_nonpos neg) (show (0:Int) ≤ 262144 by decide)
  rw [Int.neg_tdiv] at b
  unfold step
  omega

-- Both sides apply the same forecast and update, including after errors.
def trace {S : Type} (predict : S → Int) (update : S → Int → Nat → S) :
    S → List Nat → List Int × S
  | s,[] => ([],s)
  | s,y::ys =>
    let p := predict s
    let rest := trace predict update (update s p y) ys
    (p::rest.1,rest.2)

theorem causal_prefix {S : Type} (predict : S → Int) (update : S → Int → Nat → S)
    (s : S) (xs ys : List Nat) :
    (trace predict update s (xs ++ ys)).1.take xs.length = (trace predict update s xs).1 := by
  induction xs generalizing s with
  | nil => simp [trace]
  | cons a xs ih => simp [trace,ih]

theorem sync {S : Type} (predict : S → Int) (update : S → Int → Nat → S)
    (s : S) (xs ys : List Nat) :
    (trace predict update s (xs ++ ys)).2 =
      (trace predict update (trace predict update s xs).2 ys).2 := by
  induction xs generalizing s with
  | nil => rfl
  | cons a xs ih => simp [trace,ih]

-- 5. Each key stores at most 256 previously observed strips. The order
-- is immaterial to distance-weighted sums and nearest distances.
structure Strip where
  time : Nat
  label : Bool
  pixels : List Bool

def publish (s : Strip) (old : List Strip) := (s::old).take 256

theorem bounded (s : Strip) (old : List Strip) : (publish s old).length ≤ 256 := by
  simp [publish]
  omega

theorem past_only (now : Nat) (s : Strip) (old : List Strip)
    (fresh : s.time = now) (past : ∀ o ∈ old, o.time < now) :
    ∀ o ∈ publish s old, o.time < now+1 := by
  intro o ho
  have hh := List.mem_of_mem_take ho
  rcases List.mem_cons.mp hh with h|h
  · subst o; omega
  · have := past o h; omega

def distance : List Bool → List Bool → Nat
  | a::as',b::bs => (if a=b then 0 else 1) + distance as' bs
  | xs,ys => xs.length + ys.length

theorem exact_match (xs : List Bool) : distance xs xs = 0 := by
  induction xs <;> simp_all [distance]

-- Three left, six upper and four second-row bits select a directory slot.
def bucket (l t tt : Nat) := l%8 + 8*((t/32)%64) + 512*((tt/64)%16)
theorem bucket_bound (l t tt : Nat) : bucket l t tt < 8192 := by
  unfold bucket
  omega

-- Each 16-bit window ends eight bits past this column in an earlier row.
theorem window_before (width row i : Nat) (hw : 8 ≤ width) (hr : 1 ≤ row)
    (present : row * (8*width) - 8 + 16 ≤ i) :
    i - (row * (8*width) - 8) < i := by
  have h := Nat.mul_le_mul_right (8*width) hr
  simp at h
  omega

-- The low and high halves of a strip cover four rows each. The extra
-- masked distance counts central mismatches in the first half twice.
def stripCost (a b center a' b' center' : List Bool) :=
  distance a a' + distance b b' + distance center center'

def voteWeight (d : Nat) := if d < 54 then 131072 / 2^(d/3) else 0
theorem exact_vote (a b center : List Bool) :
    voteWeight (stripCost a b center a b center) = 131072 := by
  simp [stripCost,exact_match,voteWeight]

theorem weight_bound (d : Nat) : voteWeight d ≤ 131072 := by
  unfold voteWeight
  split
  · exact Nat.div_le_self _ _
  · decide

theorem next_slot (x : Nat) : (x+1)%256 < 256 := by omega

-- Independent group choices and complete member choices both keep the old
-- packet on ties. The minimum includes the actual framing charge.
def best (first : Nat) (offers : List Nat) := offers.foldl min first

theorem optimal (first : Nat) (offers : List Nat) :
    best first offers ∈ first::offers ∧ ∀ x ∈ first::offers, best first offers ≤ x := by
  induction offers generalizing first with
  | nil => simp [best]
  | cons x xs ih =>
    obtain ⟨hit,bound⟩ := ih (min first x)
    change best (min first x) xs ∈ first::x::xs ∧
      ∀ y ∈ first::x::xs, best (min first x) xs ≤ y
    constructor
    · rcases List.mem_cons.mp hit with h|h
      · by_cases hx : first ≤ x
        · exact List.mem_cons.mpr (Or.inl (h.trans (Nat.min_eq_left hx)))
        · exact List.mem_cons_of_mem _ (List.mem_cons.mpr (Or.inl (h.trans (Nat.min_eq_right (by omega : x ≤ first)))))
      · simp [h]
    · intro y hy
      have hb := bound _ (List.mem_cons_self ..)
      rcases List.mem_cons.mp hy with h|h
      · omega
      rcases List.mem_cons.mp h with h|h
      · omega
      exact bound _ (List.mem_cons_of_mem _ h)

def replaceCost (original candidate overhead : Nat) := overhead + min original candidate
theorem replace_safe (original candidate overhead : Nat) :
    replaceCost original candidate overhead ≤ overhead + original := by
  unfold replaceCost
  omega

end ImageModels

namespace ImageModels
-- A row is one complete archive, with all member costs including the 48-byte
-- header and the 40-byte frame. Combining rows adds no shared state.
structure Price where
  prior : Nat
  offers : List Nat
  selected : Nat
  deriving Repr

def certified (p : Price) : Bool := p.selected == best p.prior p.offers

theorem attained (p : Price) (h : certified p) :
    p.selected ∈ p.prior :: p.offers ∧
    ∀ cost ∈ p.prior :: p.offers, p.selected ≤ cost := by
  have e : p.selected = best p.prior p.offers := by simpa [certified] using h
  rw [e]
  exact optimal _ _

def selectedTotal (ps : List Price) := (ps.map Price.selected).sum

inductive Feasible : List Price → Nat → Prop where
  | empty : Feasible [] 0
  | choose {p : Price} {ps : List Price} {n k : Nat}
      (h : k ∈ p.prior :: p.offers) (t : Feasible ps n) : Feasible (p::ps) (k+n)

theorem portfolio (ps : List Price) (h : ps.all certified = true) :
    Feasible ps (selectedTotal ps) ∧ ∀ n, Feasible ps n → selectedTotal ps ≤ n := by
  induction ps with
  | nil =>
    constructor
    · exact .empty
    · intro n hn; cases hn; exact Nat.le_refl 0
  | cons p ps ih =>
    simp only [List.all_cons,Bool.and_eq_true] at h
    obtain ⟨mem,bound⟩ := attained p h.1
    obtain ⟨tailmem,tailbound⟩ := ih h.2
    constructor
    · exact .choose mem tailmem
    · intro n hn
      cases hn with
      | choose hk ht => exact Nat.add_le_add (bound _ hk) (tailbound _ ht)

theorem shared_reader (ps : List Price) (h : ps.all certified = true)
    (n reader : Nat) (feas : Feasible ps n) :
    reader + selectedTotal ps ≤ reader + n :=
  Nat.add_le_add_left ((portfolio ps h).2 n feas) reader

end ImageModels

-- Measured image portfolios (generated by research/check_images.py)
namespace ImageModels
set_option maxRecDepth 10000
set_option maxHeartbeats 4000000

def calgaryPrices : List Price := [
  ⟨622922, [622424, 635248, 654357, 811415, 3141711], 622424⟩] -- Calgary
theorem calgaryValid : calgaryPrices.all certified = true := by decide
theorem calgaryTotal : selectedTotal calgaryPrices = 622424 := by decide
theorem calgaryMinimum : Feasible calgaryPrices 622424 ∧
    ∀ n, Feasible calgaryPrices n → 622424 ≤ n := by
  rw [← calgaryTotal]
  exact portfolio _ calgaryValid

def canterburyPrices : List Price := [
  ⟨329470, [328971, 336880, 362468, 440016, 2810873], 328971⟩] -- Canterbury
theorem canterburyValid : canterburyPrices.all certified = true := by decide
theorem canterburyTotal : selectedTotal canterburyPrices = 328971 := by decide
theorem canterburyMinimum : Feasible canterburyPrices 328971 ∧
    ∀ n, Feasible canterburyPrices n → 328971 ≤ n := by
  rw [← canterburyTotal]
  exact portfolio _ canterburyValid

def imagesPrices : List Price := [
  ⟨71418, [71452, 71596, 71879, 72529], 71418⟩, -- 1593K3B.jpg
  ⟨17514, [16362, 16477, 16642, 17524, 17645, 18118], 16362⟩, -- beamer2thesis.jpg
  ⟨19116, [19219, 19930, 20489, 20756, 21129, 24543, 25442, 27036, 29140, 90383], 19116⟩, -- chart.bmp
  ⟨4869, [3328, 4894, 6460, 7257, 44239], 3328⟩, -- chart1.bmp
  ⟨193405, [168496, 171801, 175991, 193486, 194075, 194151, 196742], 168496⟩, -- china.jpg
  ⟨26368, [19279, 26998, 27025, 27093, 28306, 31312, 42262], 19279⟩, -- d12.jpg
  ⟨133722, [116090, 119020, 122975, 133783, 134146, 135518, 143076], 116090⟩, -- flower.jpg
  ⟨60197, [52914, 54319, 56016, 60665, 60672, 60883, 61395], 52914⟩, -- grace_hopper.jpg
  ⟨54340, [54534, 56434, 75782, 82431, 88789, 102283, 121959, 122146, 147856, 1370303], 54340⟩, -- impexp.bmp
  ⟨5202, [5014, 5139, 7010, 11412, 11460, 48911], 5014⟩, -- logo1.bmp
  ⟨257688, [210468, 218315, 227926, 260218, 260276, 261796, 292438], 210468⟩, -- logopolito.jpg
  ⟨68420, [68499, 69470, 74724, 75648, 78942, 82900, 83222, 83933, 91029, 134063], 68420⟩, -- nut.bmp
  ⟨348, [356, 360, 556, 600, 777, 797, 862, 918, 1021, 56231], 348⟩, -- padded.bmp
  ⟨7227, [7243, 8034, 10386, 10575, 11130, 11658, 48783], 7227⟩, -- palette.bmp
  ⟨118259, [108658, 116062, 118366, 118923, 120791, 122867, 153238], 108658⟩, -- salome_interface04.jpg
  ⟨3557, [3570, 3637, 4216, 4921, 5192, 5747, 6433, 7202, 7775, 50711], 3557⟩, -- slide.bmp
  ⟨101905, [79976, 82237, 83524, 103703, 120806, 127446, 145942, 155995, 188480, 248975], 79976⟩, -- texture.bmp
  ⟨22228, [18823, 19045, 19303, 22246, 22272, 22711], 18823⟩, -- texture.jpg
  ⟨26676, [22882, 23082, 23453, 26271, 26853, 28415, 29045, 30436, 36686, 49295], 22882⟩, -- texture1.bmp
  ⟨4102, [3824, 3849, 3862, 4108, 4326, 4345], 3824⟩, -- texture1.jpg
  ⟨4735, [4183, 4251, 4261, 4740, 4955, 5072], 4183⟩, -- texture2.jpg
  ⟨19515, [12999, 13297, 13576, 18453, 19854, 22324, 23844, 25911, 30703, 49295], 12999⟩, -- texture3.bmp
  ⟨3315, [2878, 2893, 2902, 3334], 2878⟩, -- texture3.jpg
  ⟨21263, [17985, 18053, 18229, 19919, 21243, 21301, 22649, 23264, 27791], 17985⟩, -- tiny.bmp
  ⟨172118, [173285, 173548, 174613, 197100], 172118⟩] -- xfce-blue.jpg
theorem imagesValid : imagesPrices.all certified = true := by decide
theorem imagesTotal : selectedTotal imagesPrices = 1260703 := by decide
theorem imagesMinimum : Feasible imagesPrices 1260703 ∧
    ∀ n, Feasible imagesPrices n → 1260703 ≤ n := by
  rw [← imagesTotal]
  exact portfolio _ imagesValid

def allPrices := calgaryPrices ++ canterburyPrices ++ imagesPrices
theorem allValid : allPrices.all certified = true := by decide
theorem allTotal : selectedTotal allPrices = 2212098 := by decide
theorem allMinimum : Feasible allPrices 2212098 ∧
    ∀ n, Feasible allPrices n → 2212098 ≤ n := by
  rw [← allTotal]
  exact portfolio _ allValid

theorem mixed_default_reader : min (169760 + 2369899) (187365 + 2212098) = 2399463 := by decide
theorem textSets_default_reader : min (169760 + 952392) (187365 + 951395) = 1122152 := by decide
theorem images_default_reader : min (169760 + 1417507) (187365 + 1260703) = 1448068 := by decide
theorem mixed_default_install : min (719007 + 2369899) (793996 + 2212098) = 3006094 := by decide
theorem textSets_default_install : min (719007 + 952392) (793996 + 951395) = 1671399 := by decide
theorem images_default_install : min (719007 + 1417507) (793996 + 1260703) = 2054699 := by decide

end ImageModels
