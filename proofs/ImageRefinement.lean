import proofs.ImageModels

/-! Reversible scan and screen operations. The hypotheses are the local
    checks made by the parser. In particular, no claim is made that a list
    of untrusted bytes is a valid JPEG, or that a native binary implements
    this specification. -/
namespace ImageRefinement
open ImageModels

-- Relocating marker segments leaves the same ordered byte stream when
-- the scan process supplies the original segment and entropy boundaries.
theorem interleave (sections : List Row) :
    mergeRows (sections.map fun s => (s.1.length,s.2.length))
      (splitRows sections).1 (splitRows sections).2 =
        sections.flatMap (fun s => s.1 ++ s.2) :=
  padding_exact sections

-- Encode and recover a normalized plane, in units of 2^Al.
-- The DC bit extends the signed two's complement prefix. The AC bit
-- increases the magnitude even if the coefficient is negative.
def dcPlane (q bit : Int) := q*2 + bit
def acPlane (q bit : Int) := if q < 0 then q*2-bit else q*2+bit

theorem dcPlane_exact (q bit : Int) (b : bit = 0 ∨ bit = 1) :
    (dcPlane q bit)/2 = q ∧ (dcPlane q bit)%2 = bit := by
  unfold dcPlane
  omega

def recoverAC (x : Int) := if x < 0 then -((-x)/2) else x/2

theorem acPlane_exact (q bit : Int) (b : bit = 0 ∨ bit = 1) :
    recoverAC (acPlane q bit) = q ∧ (acPlane q bit).natAbs % 2 = bit.toNat := by
  unfold recoverAC acPlane
  split <;> split <;> omega

def nextPlane (prev : Option Nat) (hi lo : Nat) : Prop :=
  (hi = 0 ∧ prev = none) ∨ (hi = lo+1 ∧ prev = some hi)

theorem starts_once (old hi lo : Nat)
    (ok : nextPlane (some old) hi lo) : old = lo+1 ∧ hi = old := by
  simp [nextPlane] at ok
  omega

-- When a zero-run is recorded, every already significant coefficient
-- consumes a correction bit without using a zero position.
def slots : List Bool → Nat
  | [] => 0
  | b::bs => (if b then 0 else 1) + slots bs

def corrections : List Bool → Nat
  | [] => 0
  | b::bs => (if b then 1 else 0) + corrections bs

theorem ac_accounting (xs : List Bool) :
    slots xs + corrections xs = xs.length := by
  induction xs with
  | nil => rfl
  | cons b bs ih =>
    cases b <;> simp [slots,corrections] <;> omega

theorem zrl (xs : List Bool) (h : slots xs = 16) :
    xs.length = 16 + corrections xs := by
  have := ac_accounting xs
  omega

-- A run of end-of-band blocks has an implicit leading one. The first
-- block is consumed immediately. Restarts are accepted only at zero.
def appendBits : Nat → List Bool → Nat
  | p,[] => p
  | p,b::bs => appendBits (2*p+b.toNat) bs

theorem suffix_bounds (p : Nat) (bits : List Bool) :
    p*2^bits.length ≤ appendBits p bits ∧
    appendBits p bits < (p+1)*2^bits.length := by
  induction bits generalizing p with
  | nil => simp [appendBits]
  | cons b bs ih =>
    simp only [List.length_cons, Nat.pow_succ, appendBits]
    have t := ih (2*p+b.toNat)
    cases b <;> simp [Nat.add_mul,Nat.mul_assoc,Nat.mul_comm,Nat.mul_left_comm] at * <;> omega

theorem eob_positive (bits : List Bool) :
    appendBits 1 bits - 1 + 1 = appendBits 1 bits := by
  have h := (suffix_bounds 1 bits).1
  have hp : 0 < (2:Nat)^bits.length := Nat.pow_pos (by decide)
  omega

-- One component may have partial MCUs. Its visible grid is a subset
-- of its allocated MCU grid. This bound applies on both axes.
theorem visible_grid (size sampling blockDim full : Nat) (d : 0 < blockDim)
    (fits : size + blockDim - 1 < (full+1)*blockDim)
    (_s : 0 < sampling) :
    (size*sampling + blockDim - 1) / blockDim ≤ full*sampling := by
  rw [Nat.succ_mul] at fits
  have a : size ≤ full*blockDim := by omega
  have b := Nat.mul_le_mul_right sampling a
  rw [Nat.mul_right_comm] at b
  apply Nat.le_of_lt_succ
  rw [Nat.div_lt_iff_lt_mul d, Nat.succ_mul]
  omega

-- A palette index or an entire BGR(A) tuple is the atom of a copy.
-- Skipping the north decision when both neighbours agree is lossless.
inductive Choice (α : Type) where
  | west | north | escape (pixel : α)

def classify {α : Type} [DecidableEq α] (l t x : α) : Choice α :=
  if x = l then .west else if x = t then .north else .escape x

def expand {α : Type} (l t : α) : Choice α → α
  | .west => l
  | .north => t
  | .escape v => v

theorem copy_exact {α : Type} [DecidableEq α] (l t x : α) :
    expand l t (classify l t x) = x := by
  unfold classify
  split
  · rename_i h; exact h.symm
  · split
    · rename_i h; exact h.symm
    · rfl

theorem equal_neighbors {α : Type} [DecidableEq α] (l x : α) :
    classify l l x ≠ Choice.north := by
  by_cases h : x=l <;> simp [classify,h]

def swapRB (p : Nat × Nat × Nat × Nat) :=
  (p.2.2.1,p.2.1,p.1,p.2.2.2)

theorem reverse_channels (p : Nat × Nat × Nat × Nat) : swapRB (swapRB p) = p := rfl

theorem prefix_step (p value : Nat) (bit : value ≤ 1) :
    (2*p+value)/2 = p ∧ (2*p+value)%2 = value := by omega

theorem prefix_byte (bits : List Bool) (n : bits.length = 8) :
    256 ≤ appendBits 1 bits ∧ appendBits 1 bits - 256 < 256 := by
  have h := suffix_bounds 1 bits
  rw [n] at h
  change 256 ≤ appendBits 1 bits ∧ appendBits 1 bits < 512 at h
  omega

theorem prior_pixel (row column width : Nat) (c : column < width) :
    row*width+column < (row+1)*width ∧
    row*width+column < row*width+(column+1) := by
  rw [Nat.succ_mul]
  omega

end ImageRefinement

namespace ImageRefinement

-- A stable insertion works on the original byte IDs even if two
-- entries have exactly the same key, or the palette has fewer colours.
def insertId (key : Nat → Nat) (i : Nat) : List Nat → List Nat
  | [] => [i]
  | x :: xs =>
    if key x > key i then i :: x :: xs else x :: insertId key i xs

theorem insert_perm (key : Nat → Nat) (i : Nat) (xs : List Nat) :
    (insertId key i xs).Perm (i::xs) := by
  induction xs with
  | nil => exact List.Perm.refl _
  | cons a xs ih =>
    simp only [insertId]
    split
    · exact List.Perm.refl _
    · exact (List.Perm.cons a ih).trans (List.Perm.swap _ _ _)

def palette (key : Nat → Nat) (n : Nat) :=
  (List.range n).foldl (fun xs i => insertId key i xs) []

theorem palette_perm (key : Nat → Nat) (n : Nat) :
    (palette key n).Perm (List.range n) := by
  induction n with
  | zero => exact List.Perm.refl _
  | succ n ih =>
    unfold palette at *
    rw [List.range_succ, List.foldl_append]
    exact (insert_perm key n _).trans ((List.Perm.cons n ih).trans
      (List.perm_append_comm (l₁ := [n]) (l₂ := List.range n)))

def rank (i : Nat) : List Nat → Nat
  | [] => 0
  | x :: xs => if x = i then 0 else 1 + rank i xs

theorem lookup (i : Nat) (xs : List Nat) (h : i ∈ xs) :
    xs[rank i xs]? = some i := by
  induction xs with
  | nil => simp at h
  | cons x xs ih =>
    by_cases he : x=i
    · simp [rank,he]
    · have hi : i ∈ xs := by simpa [Ne.symm he] using h
      simp [rank,he,Nat.add_comm,ih hi]

theorem palette_exact (key : Nat → Nat) (i : Nat) (valid : i < 256) :
    (palette key 256)[rank i (palette key 256)]? = some i := by
  exact lookup i _ ((palette_perm key 256).mem_iff.mpr (List.mem_range.mpr valid))

theorem different_ranks (key : Nat → Nat) (i j : Nat) (a : i < 256) (b : j < 256)
    (ne : i ≠ j) : rank i (palette key 256) ≠ rank j (palette key 256) := by
  intro eq
  have h := palette_exact key i a
  rw [eq,palette_exact key j b] at h
  exact ne (Option.some.inj h.symm)

theorem counter_bounded (n : Nat) (h : n ≤ 255) :
    (if n > 5 then 3 + n/2 else n) ≤ 255 ∧
    (if n = 255 then (n+1)/2 else n)+1 ≤ 255 := by
  split <;> split <;> omega

end ImageRefinement

namespace ImageRefinement
open ImageModels

-- Compare two whole software deployments. A single new reader may
-- decode any mix of the retained parent packets and the new packets.
def deployed (ps : List Price) (oldFee newFee total : Nat) :=
  total = oldFee + (ps.map Price.prior).sum ∨
    ∃ n, Feasible ps n ∧ total = newFee+n

def deploymentCost (ps : List Price) (oldFee newFee : Nat) :=
  min (oldFee+(ps.map Price.prior).sum) (newFee+selectedTotal ps)

theorem deployment_minimum (ps : List Price) (h : ps.all certified = true)
    (oldFee newFee : Nat) :
    deployed ps oldFee newFee (deploymentCost ps oldFee newFee) ∧
    ∀ n, deployed ps oldFee newFee n → deploymentCost ps oldFee newFee ≤ n := by
  obtain ⟨feasible,lower⟩ := portfolio ps h
  unfold deploymentCost deployed
  constructor
  · by_cases he : oldFee+(ps.map Price.prior).sum ≤ newFee+selectedTotal ps
    · exact Or.inl (Nat.min_eq_left he)
    · exact Or.inr ⟨_,feasible,Nat.min_eq_right (by omega)⟩
  · intro n hn
    rcases hn with a | ⟨k,hk,b⟩
    · omega
    · have := lower k hk
      omega

end ImageRefinement

-- Recorded paired rerun
namespace ImageRefinement
open ImageModels
set_option maxRecDepth 20000
set_option maxHeartbeats 6000000

def calgaryRows : List Price := [
  ⟨622288, [622786, 635248, 654357, 811415, 3141711], 622288⟩] -- Calgary
theorem calgary_valid : calgaryRows.all certified = true := by decide
theorem calgary_total : selectedTotal calgaryRows = 622288 := by decide
theorem calgary_minimum : Feasible calgaryRows 622288 ∧
    ∀ n, Feasible calgaryRows n → 622288 ≤ n := by
  rw [← calgary_total]
  exact portfolio _ calgary_valid

def canterburyRows : List Price := [
  ⟨328858, [329357, 336880, 362468, 440016, 2810873], 328858⟩] -- Canterbury
theorem canterbury_valid : canterburyRows.all certified = true := by decide
theorem canterbury_total : selectedTotal canterburyRows = 328858 := by decide
theorem canterbury_minimum : Feasible canterburyRows 328858 ∧
    ∀ n, Feasible canterburyRows n → 328858 ≤ n := by
  rw [← canterbury_total]
  exact portfolio _ canterbury_valid

def imagesRows : List Price := [
  ⟨71408, [63012, 71452, 71596, 71879, 72529], 63012⟩, -- 1593K3B.jpg
  ⟨16362, [16477, 16642, 17514, 17524, 17645, 18118], 16362⟩, -- beamer2thesis.jpg
  ⟨19116, [18798, 19151, 19219, 19930, 20489, 20756, 21129, 24543, 25442, 27036, 29140, 90383], 18798⟩, -- chart.bmp
  ⟨3328, [4868, 4894, 6460, 7257, 44239], 3328⟩, -- chart1.bmp
  ⟨168496, [171801, 175991, 193393, 193486, 194075, 194151, 196742], 168496⟩, -- china.jpg
  ⟨19279, [26368, 26998, 27025, 27093, 28306, 31312, 42262], 19279⟩, -- d12.jpg
  ⟨116090, [119020, 122975, 133705, 133783, 134146, 135518, 143076], 116090⟩, -- flower.jpg
  ⟨52914, [54319, 56016, 60197, 60665, 60672, 60883, 61395], 52914⟩, -- grace_hopper.jpg
  ⟨54282, [53213, 54534, 54752, 56434, 75782, 82431, 88789, 102283, 121959, 122146, 147856, 1370303], 53213⟩, -- impexp.bmp
  ⟨5014, [5139, 5202, 7010, 11412, 11460, 48911], 5014⟩, -- logo1.bmp
  ⟨210468, [218315, 227926, 257688, 260192, 260276, 261796, 292438], 210468⟩, -- logopolito.jpg
  ⟨68328, [64150, 66870, 68499, 69470, 74724, 75648, 78942, 82900, 83222, 83933, 91029, 134063], 64150⟩, -- nut.bmp
  ⟨348, [356, 357, 360, 371, 556, 600, 777, 797, 862, 918, 1021, 56231], 348⟩, -- padded.bmp
  ⟨7224, [7147, 7243, 8034, 10386, 10575, 11130, 11658, 48783], 7147⟩, -- palette.bmp
  ⟨108658, [116062, 118256, 118366, 118923, 120791, 122867, 153238], 108658⟩, -- salome_interface04.jpg
  ⟨3557, [3358, 3465, 3570, 3637, 4216, 4921, 5192, 5747, 6433, 7202, 7775, 50711], 3358⟩, -- slide.bmp
  ⟨79976, [82237, 83524, 101743, 103703, 120806, 127446, 145942, 155995, 188480, 248975], 79976⟩, -- texture.bmp
  ⟨18823, [19045, 19303, 22228, 22246, 22272, 22711], 18823⟩, -- texture.jpg
  ⟨22882, [23082, 23453, 26271, 26667, 26853, 28415, 29045, 30436, 36686, 49295], 22882⟩, -- texture1.bmp
  ⟨3824, [3849, 3862, 4102, 4108, 4326, 4345], 3824⟩, -- texture1.jpg
  ⟨4183, [4251, 4261, 4735, 4740, 4955, 5072], 4183⟩, -- texture2.jpg
  ⟨12999, [13297, 13576, 18453, 19515, 19854, 22324, 23844, 25911, 30703, 49295], 12999⟩, -- texture3.bmp
  ⟨2878, [2893, 2902, 3315, 3334], 2878⟩, -- texture3.jpg
  ⟨17985, [18053, 18229, 19919, 21243, 21263, 21301, 22649, 23264, 27791], 17985⟩, -- tiny.bmp
  ⟨172118, [153679, 173285, 173548, 174613, 197100], 153679⟩] -- xfce-blue.jpg
theorem images_valid : imagesRows.all certified = true := by decide
theorem images_total : selectedTotal imagesRows = 1227864 := by decide
theorem images_minimum : Feasible imagesRows 1227864 ∧
    ∀ n, Feasible imagesRows n → 1227864 ≤ n := by
  rw [← images_total]
  exact portfolio _ images_valid

def combinedRows := calgaryRows ++ canterburyRows ++ imagesRows
theorem combined_valid : combinedRows.all certified = true := by decide
theorem combined_total : selectedTotal combinedRows = 2179010 := by decide
theorem combined_minimum : Feasible combinedRows 2179010 ∧
    ∀ n, Feasible combinedRows n → 2179010 ≤ n := by
  rw [← combined_total]
  exact portfolio _ combined_valid

theorem images_reader : deploymentCost imagesRows 188285 200573 = 1428437 := by decide
theorem images_reader_minimum : deployed imagesRows 188285 200573 1428437 ∧
    ∀ n, deployed imagesRows 188285 200573 n → 1428437 ≤ n := by
  rw [← images_reader]
  exact deployment_minimum _ images_valid _ _

theorem images_install : deploymentCost imagesRows 799020 852268 = 2059560 := by decide
theorem images_install_minimum : deployed imagesRows 799020 852268 2059560 ∧
    ∀ n, deployed imagesRows 799020 852268 n → 2059560 ≤ n := by
  rw [← images_install]
  exact deployment_minimum _ images_valid _ _

theorem combined_reader : deploymentCost combinedRows 188285 200573 = 2379583 := by decide
theorem combined_reader_minimum : deployed combinedRows 188285 200573 2379583 ∧
    ∀ n, deployed combinedRows 188285 200573 n → 2379583 ≤ n := by
  rw [← combined_reader]
  exact deployment_minimum _ combined_valid _ _

theorem combined_install : deploymentCost combinedRows 799020 852268 = 3010706 := by decide
theorem combined_install_minimum : deployed combinedRows 799020 852268 3010706 ∧
    ∀ n, deployed combinedRows 799020 852268 n → 3010706 ≤ n := by
  rw [← combined_install]
  exact deployment_minimum _ combined_valid _ _


end ImageRefinement
