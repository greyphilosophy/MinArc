import Init
namespace Spatial

-- Binary mismatch and lag agreement partition the sampled pairs.
def mismatch (p : Bool × Bool) : Nat := if p.1 = p.2 then 0 else 1
theorem correlation (xs : List (Bool × Bool)) :
    (xs.map mismatch).sum + (xs.map (fun p => 1 - mismatch p)).sum = xs.length := by
  induction xs with
  | nil => rfl
  | cons p xs ih =>
    simp only [List.map_cons, List.sum_cons, List.length_cons]
    have h : mismatch p ≤ 1 := by unfold mismatch; split <;> decide
    omega

theorem factor (n w : Nat) (divides : n % w = 0) :
    8*w*(n/w) = 8*n := by
  rw [Nat.mul_assoc, Nat.mul_div_cancel' (Nat.dvd_of_mod_eq_zero divides)]

-- A score is the externally evaluated conditional bit estimate plus row cost.
def score (w entropy : Nat) := 8*w + entropy
theorem prefer (w v e f : Nat) :
    score w e < score v f ↔ e + 8*w < f + 8*v := by
  unfold score
  omega

-- Extra width must pay for itself in estimated conditional coding savings.
theorem wider (w extra e f : Nat) :
    score (w + extra) e < score w f ↔ 8*extra + e < f := by
  unfold score
  omega

-- The furthest right tap lies 12 pixels beyond the prior row anchor.
theorem causal (i stride row shift : Nat) (s : 16 ≤ stride)
    (r : 1 ≤ row) (h : shift ≤ 12) : i + shift < i + row*stride := by
  have t := Nat.mul_le_mul_right stride r
  omega

theorem reflection (x width : Nat) (h : x < width) :
    width - 1 - (width - 1 - x) = x := by omega

def price (body : Nat) := 48 + 40 + 17 + body
def keep (incumbent trial : Nat) := if trial < incumbent then trial else incumbent
theorem nonincrease (old body : Nat) : keep old (price body) ≤ old := by
  unfold keep
  split <;> omega

theorem minimum (old : Nat) (xs : List Nat) :
    let best := xs.foldl keep old
    (best = old ∨ best ∈ xs) ∧ best ≤ old ∧ ∀ x ∈ xs, best ≤ x := by
  induction xs generalizing old with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨a,b,c⟩ := ih (keep old x)
    simp only [List.foldl_cons, List.mem_cons]
    unfold keep at a b c ⊢
    split at a <;> rename_i h
    · simp only [if_pos h] at b c ⊢
      exact ⟨Or.inr a, by omega, fun y hy => hy.elim (fun e => e.symm ▸ b) (c y)⟩
    · simp only [if_neg h] at b c ⊢
      exact ⟨a.imp_right Or.inr, b, fun y hy => hy.elim (fun e => by omega) (c y)⟩

-- Stream lengths from evidence/spatial.json in selector order.
theorem measured :
    ([19634,19363,19597,19579,19513,19363].map price).foldl keep (88+1+513216) = 19468 := by
  decide

end Spatial

namespace Pixel

-- Centred offsets for the seven paths through eight completed rows.
theorem path_causal (stride r : Int) (h : 16 ≤ stride) (hr : 1 ≤ r)
    (shift : Int) (hs : -12 ≤ shift) :
    0 < stride*r + shift := by
  have := Int.mul_le_mul_of_nonneg_left hr (by omega : 0 ≤ stride)
  omega

-- Local / wide patch signatures fit one machine word apiece.
theorem patchBits : 4 + 6*9 ≤ 64 ∧ 8 + 4*13 ≤ 64 := by decide

def bounded (limit value : Int) := max (-limit) (min limit value)
theorem saturated (limit v : Int) (h : 0 ≤ limit) :
    -limit ≤ bounded limit v ∧ bounded limit v ≤ limit := by
  unfold bounded
  omega

def unit (s : Int) := max 0 (min 8192 s)
theorem gate (s : Int) (h : 0 < s) (u : s < 8192) : unit s = s := by
  unfold unit
  omega

def adjust (old delta : Int) := bounded 4096 (old + delta)
theorem update (old delta : Int) (h : -4096 ≤ old) (u : old ≤ 4096)
    (p : 0 ≤ delta) : old ≤ adjust old delta ∧ adjust old delta ≤ 4096 := by
  unfold adjust bounded
  omega

-- Prediction precedes observation. Equal decoded prefixes determine the
-- same next probability and identical state after learning that symbol.
def replay {S : Type} (learn : S → Bool → S) (start : S) (xs : List Bool) :=
  xs.foldl learn start

theorem sync {S : Type} (learn : S → Bool → S) (predict : S → Nat)
    (s : S) (xs ys : List Bool) (h : xs = ys) (b : Bool) :
    predict (replay learn s xs) = predict (replay learn s ys) ∧
    replay learn s (xs ++ [b]) = learn (replay learn s ys) b := by
  subst ys
  simp [replay, List.foldl_append]

-- The scalar product uses 167 features. Even the distance difference
-- (32 * 128) multiplied by a bounded expert weight fits the wide sum.
theorem dotRange :
    (167 : Nat)*4096*4096 < 2^63 ∧ 12*8192*2304 < 2^63 ∧
    65536*4096 < 2^31 := by decide

def offers : List Nat :=
  [19634,19363,19597,19579,19513,19363,18461,18671].map Spatial.price

theorem measured :
    offers.foldl Spatial.keep (88+1+513216) = 18566 := by decide

theorem certificate :
    18566 ∈ offers ∧ 18566 ≤ 513305 ∧ ∀ x ∈ offers, 18566 ≤ x := by
  have h := Spatial.minimum (88+1+513216) offers
  rw [measured] at h
  exact ⟨h.1.resolve_left (by decide), h.2⟩

end Pixel

namespace Symbols

-- A completed shape ends strictly before the last observed scan line.
theorem finished (bottom observed target : Nat)
    (closed : bottom < observed) (step : target = observed + 1) :
    bottom + 1 < target := by omega

-- The bitmap has six pixels of left padding, with five shifts either way.
theorem align (x shift : Int) (low : 0 ≤ x) (high : x < 48)
    (sl : -5 ≤ shift) (sr : shift ≤ 5) :
    0 ≤ x + 6 + shift ∧ x + 6 + shift < 64 := by omega

theorem causalPrefix (x i n : Nat) (small : n ≤ x)
    (pos : 1 ≤ i) (inside : i ≤ n) : x - i < x := by omega

-- Store rows as sets of column indices. Joining two components preserves
-- exactly their ink under translation to the new bounding box.
def join (a b : Nat → Prop) (x : Nat) := a x ∨ b x
def normalize (row : Nat → Prop) (origin offset : Nat) := row (origin + offset)
theorem merged (a b : Nat → Prop) (origin x : Nat) (h : origin ≤ x) :
    normalize (join a b) origin (x-origin) ↔ a x ∨ b x := by
  simp [normalize, join, Nat.add_sub_of_le h]

-- Only the decoded prefix may influence the next probability.
theorem voteSync {D : Type} (discover : List Bool → D)
    (vote : D → List Bool → Int) (rows seen a b : List Bool) :
    vote (discover rows) ((seen ++ a).take seen.length) =
    vote (discover rows) ((seen ++ b).take seen.length) := by simp

theorem extend (incumbent : Nat) (packets : List Nat) :
    packets.foldl Spatial.keep incumbent ≤ incumbent :=
  (Spatial.minimum incumbent packets).2.1

theorem alignedVote (left right x : Int) (width : right - left < 48)
    (lo : left - 3 ≤ x) (hi : x < right + 4) :
    0 ≤ x - (left - 6) ∧ x - (left - 6) < 64 := by omega

-- Approximate matches contribute evidence to a class vote. Both classes
-- retain their pseudocount and at most 32 neighbours can contribute.
def weight (distance : Nat) := 2^18 / (2^(min (distance/2) 19))
theorem voteBound (ds : List Nat) :
    1 ≤ 1 + (ds.map weight).sum ∧
    1 + (ds.map weight).sum ≤ 1 + ds.length * 2^18 := by
  induction ds with
  | nil => simp
  | cons d ds ih =>
    have h : weight d ≤ 2^18 := Nat.div_le_self _ _
    simp only [List.length_cons, List.map_cons, List.sum_cons]
    omega

theorem countBound (ds : List Nat) (limit : ds.length ≤ 32) :
    1 + (ds.map weight).sum < 2^32 := by
  have := (voteBound ds).2
  omega

theorem accumulator :
    (171 : Nat)*65536*4096 < 2^63 ∧ 12*131072*2304 < 2^63 ∧
    65536*4096 < 2^31 := by decide

-- Same frame and prefix as Pixel.offers. Last two are high precision
-- without and with the dictionary, in that order.
def offers : List Nat := Pixel.offers ++ [18046,17629].map Spatial.price

theorem measured :
    offers.foldl Spatial.keep (88+1+513216) = 17734 := by decide

theorem certificate :
    17734 ∈ offers ∧ 17734 ≤ 513305 ∧ ∀ x ∈ offers, 17734 ≤ x := by
  have h := Spatial.minimum (88+1+513216) offers
  rw [measured] at h
  exact ⟨h.1.resolve_left (by decide), h.2⟩

end Symbols
