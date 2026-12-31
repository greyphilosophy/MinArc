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

namespace Distortion

-- A changed bit costs one at an edge and two away from the edge.
def penalty (different isolated : Nat) := different + isolated
theorem costs (d i : Nat) (subset : i ≤ d) :
    d ≤ penalty d i ∧ penalty d i ≤ 2*d := by
  unfold penalty
  omega

-- Each pair holds the cost for a straight and an offset reference row.
-- A path at offset either continues there or pays four to switch once.
def straight (bias : Nat) (xs : List (Nat × Nat)) :=
  bias + (xs.map Prod.fst).sum

def aligned (bias : Nat) : List (Nat × Nat) → Nat
  | [] => bias + 4
  | (_,b)::rest => min (aligned bias rest) (straight bias rest + 4) + b

-- Lists run newest first. Enumerate every legal switch boundary, including
-- the initial offset, and certify that the recurrence finds a least cost.
def paths (bias : Nat) : List (Nat × Nat) → List Nat
  | [] => [bias + 4]
  | (_,b)::rest =>
    (straight bias rest + 4 + b) :: (paths bias rest).map (· + b)

theorem optimal (bias : Nat) (xs : List (Nat × Nat)) :
    aligned bias xs ∈ paths bias xs ∧
    ∀ v ∈ paths bias xs, aligned bias xs ≤ v := by
  induction xs with
  | nil => simp [aligned, paths]
  | cons p xs ih =>
    rcases p with ⟨a,b⟩
    simp only [aligned, paths, List.mem_cons, List.mem_map]
    constructor
    · by_cases h : aligned bias xs ≤ straight bias xs + 4
      · exact Or.inr ⟨_, ih.1, by omega⟩
      · left; omega
    · intro v hv
      rcases hv with e | ⟨w,hw,he⟩
      · omega
      · have := ih.2 w hw
        omega

theorem retention (prior : Nat) (new : List Nat) :
    new.foldl Spatial.keep prior ≤ prior := (Spatial.minimum prior new).2.1

-- The straight match remains available alongside both alignment paths.
def best (same skip repeatCost : Nat) := min same (min skip repeatCost)
theorem preserves (same skip repeatCost : Nat) :
    best same skip repeatCost ≤ same := by unfold best; omega

-- 64 candidates, one pseudocount, and no more than 2^18 per candidate.
def voteWeight (distance : Nat) := 2^18 / (2^(min (distance/3) 19))
theorem votes (ds : List Nat) (n : ds.length ≤ 64) :
    1 + (ds.map voteWeight).sum < 2^32 := by
  have bound : (ds.map voteWeight).sum ≤ ds.length * 2^18 := by
    clear n
    induction ds with
    | nil => simp
    | cons d ds ih =>
      have h : voteWeight d ≤ 2^18 := Nat.div_le_self _ _
      simp only [List.length_cons, List.map_cons, List.sum_cons]
      omega
  omega

theorem bank (near a b : Nat) (hn : near < 32) (ha : a ≤ 2) (hb : b ≤ 2) :
    33 ≤ 33 + near + 32*(3*a+b) ∧ 33 + near + 32*(3*a+b) < 321 := by omega

theorem ranges :
    (175 : Nat)*65536*4096 < 2^63 ∧ 3*65536*2304 < 2^31 ∧
    12*3*65536*2304 < 2^63 := by decide

-- Arithmetic bodies from evidence/distortion.json in encoder order.
def offers : List Nat := Symbols.offers ++ [17472,17363].map Spatial.price

theorem measured :
    offers.foldl Spatial.keep (88+1+513216) = 17468 := by decide

theorem certificate :
    17468 ∈ offers ∧ 17468 ≤ 513305 ∧ ∀ x ∈ offers, 17468 ≤ x := by
  have h := Spatial.minimum (88+1+513216) offers
  rw [measured] at h
  exact ⟨h.1.resolve_left (by decide), h.2⟩

end Distortion

namespace SpatialExperts

-- Interpolation between neighbouring logit corrections, scaled by 256.
def interpolate (a b t : Int) := (256-t)*a+t*b
theorem between (a b t : Int) (h : a ≤ b) (l : 0 ≤ t) (u : t ≤ 256) :
    256*a ≤ interpolate a b t ∧ interpolate a b t ≤ 256*b := by
  have x := Int.mul_le_mul_of_nonneg_left h l
  have y := Int.mul_le_mul_of_nonneg_left h (by omega : 0 ≤ 256-t)
  unfold interpolate
  rw [Int.sub_mul,Int.sub_mul] at y
  rw [Int.sub_mul]
  omega

theorem knots (z : Nat) (h : z ≤ 8192) :
    let k := min 31 (z / 256)
    k + 1 < 33 ∧ z - k*256 ≤ 256 := by omega

-- Persistent copying progresses by one on success, otherwise it expires.
def advance (source : Nat) (hit : Bool) := if hit then some (source+1) else none
theorem persistent (source i : Nat) (h : source < i) (hit : Bool) :
    match advance source hit with
    | none => hit = false
    | some next => next < i + 1 := by
  cases hit <;> simp [advance,h]

-- A template may use a selected lag and the three preceding pixels.
theorem period (i lag : Nat) (pos : 0 < lag) (room : lag+3 ≤ i) :
    i-lag < i ∧ 3 ≤ i-lag := by omega

-- The sum of stationary counts grows once per observation. The fast
-- fixed-point estimator remains in the same range as its target.
def update (a : Nat) (y : Bool) := (31*a + (if y then 32768 else 0) + 16)/32
theorem dual (a n₀ n₁ : Nat) (y : Bool) (bound : a ≤ 32768) :
    update a y ≤ 32768 ∧
    (n₀ + (if y then 0 else 1)) + (n₁ + (if y then 1 else 0)) = n₀+n₁+1 := by
  cases y <;> simp [update] <;> omega

def history (old : Nat) (miss : Bool) := (2*old + (if miss then 1 else 0))%8
theorem errorBank (old near : Nat) (miss : Bool) (bound : near < 32) :
    near + 32*history old miss < 256 ∧
    history old miss % 2 = (if miss then 1 else 0) := by
  cases miss <;> simp [history] <;> omega

theorem nonincrease (old : Nat) (new : List Nat) :
    new.foldl Spatial.keep old ≤ old := (Spatial.minimum old new).2.1

-- Error-conditioned tables use disjoint banks and up to twelve key bits.
theorem errors (old basic : Nat) (h : basic < 2048) :
    basic + 2048*(old % 2) < 4096 ∧
    basic%128 + 128*(old%32) < 4096 := by omega

-- At most 512 new hits between decays. A quarter is forgotten each time.
theorem decay (score fresh : Nat) (h : score ≤ 1536) (f : fresh ≤ 512) :
    (score + fresh)*3/4 ≤ 1536 := by omega

-- Reserving the selector in the previous header leaves the old prices intact.
def modes : List Nat := [65,66,68,72,80,95]
theorem masks :
    modes.map (fun m => m - 64) = [1,2,4,8,16,1+2+4+8+16] ∧
    (∀ m ∈ modes, 55 < m ∧ m < 256) := by decide

theorem bounds : (211 : Nat)*65536*4096 < 2^63 ∧
    8*256*2097152 < 2^63 ∧ 65536*256 < 2^31 ∧
    67108864*512 < 2^63 := by decide

-- Measured arithmetic bodies, in the order of modes above.
def bodies : List Nat := [17250,17312,17353,17281,17338,17139]
def offers := Distortion.offers ++ bodies.map Spatial.price

theorem measured :
    offers.foldl Spatial.keep (88+1+513216) = 17244 := by decide

theorem certificate :
    17244 ∈ offers ∧ 17244 ≤ 513305 ∧ ∀ x ∈ offers, 17244 ≤ x := by
  have h := Spatial.minimum (88+1+513216) offers
  rw [measured] at h
  exact ⟨h.1.resolve_left (by decide), h.2⟩

theorem improvements :
    (bodies.map (fun n => 17468 - Spatial.price n)) = [113,51,10,82,25,224] := by
  decide

end SpatialExperts

namespace SpatialRoutes

-- One Gray step. The byte table is periodic, so checking the exponent
-- modulo eight suffices even for mixed forward and inverse powers.
def gray (x : Nat) := x ^^^ (x / 2)
def power : Nat → Nat → Nat
  | 0, x => x
  | n+1, x => gray (power n x)

set_option maxRecDepth 4096 in
set_option maxHeartbeats 4000000 in
theorem byteCycle : ∀ x : Fin 256, power 8 x.val = x.val ∧
    power 2 x.val = (x.val ^^^ (x.val / 4)) := by decide

theorem add (m n x : Nat) : power (m+n) x = power m (power n x) := by
  induction m with
  | zero => simp [power]
  | succ m ih => rw [Nat.succ_add, power, ih, power]

theorem reduce (x : Fin 256) (n : Nat) : power n x.val = power (n%8) x.val := by
  induction n using Nat.strongRecOn with
  | ind n ih =>
    by_cases h : n < 8
    · rw [Nat.mod_eq_of_lt h]
    have e := add (n-8) 8 x.val
    rw [Nat.sub_add_cancel (by omega), (byteCycle x).1, ih (n-8) (by omega)] at e
    rw [e, show (n-8)%8 = n%8 by omega]

-- Each digit moves one, two or three low address bits to the top.
-- View the block as a function of its address bits.
def rotate (k s : Nat) (addr : Nat → Bool) (i : Nat) := addr ((i+s)%k)
theorem compose (k a b : Nat) (addr : Nat → Bool) :
    rotate k a (rotate k b addr) = rotate k ((a+b)%k) addr := by
  funext i
  simp [rotate, Nat.mod_add_mod, Nat.add_mod_mod, Nat.add_assoc]

theorem canonical (k s : Nat) :
    (3*((s%k)/3) + (s%k)%3) % k = s%k ∧
    (s%k)/3 + (if (s%k)%3 = 0 then 0 else 1) ≤ (s+2)/3 := by
  have := Nat.mod_le s k
  rw [Nat.div_add_mod, Nat.mod_mod]
  split <;> omega

theorem commute {A B : Type} (f : B → B) (p : A → A) (data : A → B) :
    (f ∘ data) ∘ p = f ∘ (data ∘ p) := rfl

theorem paired (run low : Nat) (hr : run < 32) (hl : low < 8) :
    (8*(run+32*low))%256 + (run+32*low)/32 = low+8*run ∧
    (low+8*run)/8 = run ∧ (low+8*run)%8 = low := by omega

def clip (x : Int) := max (-8192) (min 8192 x)
theorem update (a b delta : Int) :
    clip (a+delta) + clip ((a+b)-a+delta) = clip (a+delta) + clip (b+delta) := by
  rw [show a+b-a = b by omega]

def path (slope : Int) (row : Nat → Nat → Nat) :=
  (List.range 8).foldl (fun col i =>
    col*2 + row (i+1) (12 + (slope * (i+1) / 2).toNat)) 0
theorem column (row : Nat → Nat → Nat) :
    path 0 row = (List.range 8).foldl (fun col i => col*2 + row (i+1) 12) 0 := by
  simp [path]

-- Sign-magnitude truncation models C++ division, including negative votes.
def vote (agree : Bool) (v : Int) :=
  if agree then v else if v < 0 then -((-v)/8) else v/8
theorem confidence (v : Int) :
    vote true v = v ∧ -7 ≤ v-8*vote false v ∧ v-8*vote false v ≤ 7 := by
  simp [vote]
  split <;> omega

end SpatialRoutes

namespace SpatialRoutes
-- Cost in the Gray subgroup. Every generator changes the distance
-- from the identity by at most one. The eight words realize the bound.
def cost (n : Nat) := if n%8 = 0 then 0 else
  if n%8 = 1 ∨ n%8 = 2 ∨ n%8 = 6 ∨ n%8 = 7 then 1 else 2
def codes : List (List Nat) := [[],[1],[2],[1,2],[2,2],[7,6],[6],[7]]
theorem realize : codes.map (fun p => (p.sum%8,p.length)) =
    (List.range 8).map (fun n => (n,cost n)) := by decide

theorem shortest (p : List Nat) (good : ∀ x ∈ p, x ∈ [1,2,6,7]) :
    cost p.sum ≤ p.length := by
  cases p with
  | nil => decide
  | cons a t =>
    have h := good a (by simp)
    simp only [List.mem_cons, List.not_mem_nil, or_false] at h
    cases t with
    | nil => rcases h with rfl|rfl|rfl|rfl <;> decide
    | cons b t => simp only [List.length_cons]; unfold cost; split <;> first | omega | split <;> omega

theorem inverse (x : Fin 256) (n : Nat) (h : n ≤ 8) :
    power (8-n) (power n x.val) = x.val := by
  rw [← add, Nat.sub_add_cancel h, (byteCycle x).1]

theorem addressInverse (k s : Nat) (h : s ≤ k) (addr : Nat → Bool)
    (i : Nat) (hi : i < k) : rotate k (k-s) (rotate k s addr) i = addr i := by
  rw [compose, Nat.sub_add_cancel h, Nat.mod_self]
  simp [rotate, Nat.mod_eq_of_lt hi]

-- Normalize disagreement for the two primary votes or all eight
-- coordinates. The third variant feeds consensus and contrast.
def signal (mode i : Nat) (a b v : Int) : Int :=
  let same := decide ((a > 0) ↔ (b > 0))
  if a = 0 ∨ b = 0 then v
  else if mode = 99 then
    if i = 3 then (vote same (a+b)).tdiv 2
    else if i = 7 then (a-b).tdiv 2 else v
  else if mode = 98 ∨ i%4 = 0 then vote same v else v
theorem abstain (m i : Nat) (v a : Int) :
    signal m i a 0 v = v ∧ signal m i 0 a v = v := by simp [signal]
theorem disagree (i : Nat) (v a b : Int) (ha : a < 0) (hb : 0 < b) :
    signal 98 i a b v = vote false v := by
  simp [signal, show a ≠ 0 by omega, show b ≠ 0 by omega, show ¬ a > 0 by omega, hb]

end SpatialRoutes

namespace SpatialRoutes
def routed : List Nat := [
  56556,56521,56358,56104,56146,55859,56232,55850,61367,63061,64208,62877,72915,80990,
  56556,56521,56358,56104,56146,55859,56232,55850,61090,62600,63455,62398,72236,72291,73791,
  56556,56521,56358,56104,56146,55859,56232,55850,60864,62258,63073,62063,72006,87912]
def candidates := SpatialExperts.offers ++ routed ++ [17127,17120,17145].map Spatial.price
set_option maxRecDepth 8192 in
theorem measured :
    candidates.foldl Spatial.keep (88+1+513216) = 17225 := by decide
theorem certificate :
    17225 ∈ candidates ∧ 17225 ≤ 513305 ∧ ∀ x ∈ candidates, 17225 ≤ x := by
  have h := Spatial.minimum (88+1+513216) candidates
  rw [measured] at h
  exact ⟨h.1.resolve_left (by decide), h.2⟩
end SpatialRoutes

namespace PartialShapes

-- A target-centred mask takes six pixels to the right at most. The
-- current scanline contributes only a suffix strictly left of the bit.
theorem causal (i stride r right left : Nat) (hs : 16 ≤ stride)
    (hr : 1 ≤ r) (h : right ≤ 6) (l : 0 < left) (room : left ≤ i) :
    i + right < i + r*stride ∧ i-left < i :=
  ⟨Spatial.causal i stride r right hs hr (by omega), by omega⟩

def localKey (suffix first second : Nat) := suffix + 16*first + 2048*second
def gapKey (gap anchor suffix : Nat) := 8192 + 512*(gap-1) + 8*anchor + suffix

theorem indices (suffix first second gap anchor tail : Nat)
    (s : suffix < 16) (f : first < 128) (t : second < 4)
    (g : 1 ≤ gap) (u : gap < 8) (a : anchor < 64) (b : tail < 8) :
    localKey suffix first second < 8192 ∧
    8192 ≤ gapKey gap anchor tail ∧ gapKey gap anchor tail < 11776 ∧
    (gapKey gap anchor tail - 8192)/512 + 1 = gap := by
  unfold localKey gapKey
  omega

-- A single preceding row or even a current-row run suffices for admission.
def eligible (above suffix : Nat) : Prop := above ≠ 0 ∨ suffix ≠ 0
theorem early (ink : Nat) (nonempty : ink ≠ 0) :
    eligible ink 0 ∧ eligible 0 ink ∧ ¬eligible 0 0 := by
  simp [eligible, nonempty]

-- Samples are labelled after coding. Model the ring in creation order,
-- newest first. Overwrites cannot introduce a future label.
def insert (i : Nat) (xs : List Nat) := (i :: xs).take 64
theorem ring (i : Nat) (xs : List Nat) (past : ∀ j ∈ xs, j < i) :
    (insert i xs).length ≤ 64 ∧ ∀ j ∈ insert i xs, j < i+1 := by
  constructor
  · simp [insert] <;> omega
  · intro j hj
    have h : j ∈ i :: xs := List.mem_of_mem_take hj
    rcases List.mem_cons.mp h with rfl | old
    · omega
    · have := past j old
      omega

-- Downweight unreliable votes, allowing reversal when misses dominate.
def update (c w : Nat) (hit : Bool) :=
  let a := c + if hit then 1 else 0
  let b := w + if hit then 0 else 1
  if a+b ≥ 256 then (a/2,b/2) else (a,b)

theorem bounded (c w : Nat) (hit : Bool) (h : c+w < 256) :
    (update c w hit).1 + (update c w hit).2 < 256 := by
  cases hit <;> simp [update] <;> split <;> simp <;> omega

theorem confidence (c w magnitude : Nat) :
    magnitude * (c-w + (w-c)) / (c+w+4) ≤ magnitude := by
  have h := Nat.mul_le_mul_left magnitude (show c-w + (w-c) ≤ c+w+4 by omega)
  apply Nat.div_le_of_le_mul
  rw [Nat.mul_comm (c+w+4)]
  exact h

theorem dimensions : 4*13 ≤ 64 ∧ 8*7 ≤ 64 ∧
    1 + 64 * (2:Nat)^18 < 2^32 ∧ 223*65536*4096 < 2^63 := by decide

theorem retention (prior body : Nat) : Spatial.keep prior (Spatial.price body) ≤ prior :=
  Spatial.nonincrease prior body

-- Hamming counts in the left run, the two four-row halves and the
-- narrow stem. These are the four distance expressions used by the reader.
def distances (l h t v : Nat) := [2*l+h, l+v, l+h+t, 2*l+v+h]
theorem distancesBounded (l h t v : Nat) (a : l ≤ 12) (b : h ≤ 52)
    (c : t ≤ 52) (d : v ≤ 56) :
    ∀ k ∈ distances l h t v, k ≤ 132 := by
  simp [distances]
  omega

theorem exactNearest (l h t v : Nat) :
    distances l h t v = [0,0,0,0] ↔ l=0 ∧ h=0 ∧ t=0 ∧ v=0 := by
  simp [distances]
  omega

-- Confidence vanishes for unobserved or equally reliable groups.
def trust (c w vote : Int) := Int.tdiv (vote * (c-w)) (c+w+4)
theorem abstain (n vote : Int) : trust n n vote = 0 := by simp [trust]

-- Index entries can never receive evidence from another gap length.
theorem distinct (g h a b x y : Nat) (g1 : 0 < g) (h1 : 0 < h)
    (pa : a < 64) (pb : b < 64) (px : x < 8) (py : y < 8)
    (eq : gapKey g a x = gapKey h b y) : g=h ∧ a=b ∧ x=y := by
  unfold gapKey at eq
  omega

-- Measured lengths are premises, including the old selector set.
def body : Nat := 16938
def offers := SpatialRoutes.candidates ++ [Spatial.price body]
set_option maxRecDepth 8192 in
theorem measured :
    offers.foldl Spatial.keep (88+1+513216) = 17043 := by decide
theorem certificate :
    17043 ∈ offers ∧ 17043 ≤ 513305 ∧ ∀ x ∈ offers, 17043 ≤ x := by
  have h := Spatial.minimum (88+1+513216) offers
  rw [measured] at h
  exact ⟨h.1.resolve_left (by decide), h.2⟩

end PartialShapes
namespace SpatialCredit

-- Inputs are counterfactual forecasts, before decoding the current bit.
abbrev Experts := Fin 12 → Int
def influence (base : Int) (removed : Experts) (j : Fin 12) :=
  (removed j - base).tdiv 64
def derivative (now prev : Experts) (j : Fin 12) := now j - prev j
theorem telescope (a b c : Experts) (i : Fin 12) :
    derivative a b i + derivative b c i = derivative a c i := by
  unfold derivative; omega

-- Per-neighborhood centered cross-error update.
def cross (old a b : Int) := old + (a*b-old).tdiv 16
theorem symmetric (old a b : Int) : cross old a b = cross old b a := by
  unfold cross; rw [Int.mul_comm a b]
theorem stable (a b : Int) : cross (a*b) a b = a*b := by simp [cross]

-- Only immediately adjacent events have valid tags.
def spatial (col row pos lastPos rowTag : Nat) (left up : Int) :=
  ((if col > 0 ∧ lastPos+1 = pos then left else 0) +
   (if rowTag = row then up else 0)).tdiv 2
theorem boundary (row pos lastPos tag : Nat) (l u : Int) (h : tag ≠ row) :
    spatial 0 row pos lastPos tag l u = 0 := by simp [spatial,h]

def bound (v limit : Int) := max (-limit) (min limit v)
def gradient (w q feature rate bit : Int) :=
  bound (w + ((bit*65536-q)*feature*rate).tdiv 1048576) 4096
theorem clipped (w q f rate bit : Int) :
    -4096 ≤ gradient w q f rate bit ∧ gradient w q f rate bit ≤ 4096 := by
  unfold gradient bound; omega

-- Signed pair grammar and an exhaustive maximum-correlation selector.
def pair (x : Experts) (i j : Fin 12) (sub : Bool) :=
  x i + (if sub then -x j else x j)
def prefer (a b : Int) := if b.natAbs > a.natAbs then b else a
theorem strongest (xs : List Int) (start : Int) :
    start.natAbs ≤ (xs.foldl prefer start).natAbs ∧
    ∀ a ∈ xs, a.natAbs ≤ (xs.foldl prefer start).natAbs := by
  induction xs generalizing start with
  | nil => simp
  | cons b xs ih =>
    have h := ih (prefer start b)
    simp only [List.foldl_cons, List.mem_cons]
    have hs : start.natAbs ≤ (prefer start b).natAbs := by unfold prefer; split <;> omega
    have hb : b.natAbs ≤ (prefer start b).natAbs := by unfold prefer; split <;> omega
    refine ⟨Nat.le_trans hs h.1, ?_⟩
    intro a ha
    rcases ha with rfl | hmem
    · exact Nat.le_trans hb h.1
    · exact h.2 a hmem

def correct (p z : Int) :=
  let a := p*(4096+z)
  let b := (65536-p)*(4096-z)
  max 1 (min 65535 ((65536*a+(a+b)/2)/(a+b)))
theorem valid (p z : Int) : 1 ≤ correct p z ∧ correct p z ≤ 65535 := by
  simp only [correct]; omega
theorem neutral (p : Int) (lo : 1 ≤ p) (hi : p ≤ 65535) : correct p 0 = p := by
  simp only [correct, Int.add_zero, Int.sub_zero, Int.sub_mul]
  rw [show p * 4096 + (65536 * 4096 - p * 4096) = 268435456 by omega]
  omega

-- Coupled training: both sides see the same prefix and recovered label.
theorem replay {S : Type} (predict : S → Int) (update : S → Bool → S)
    (s t : S) (h : s = t) (ys : List Bool) :
    predict (ys.foldl update s) = predict (ys.foldl update t) := by rw [h]


-- The integer grid is compared by total framed bytes and then rate.
def grid : List (List Nat) :=
  [[17043,17043,17042,17041],[17046,17044,17043,17044],
   [17042,17041,17041,17042],[17042,17042,17042,17041],
   [17043,17042,17042,17040],[17049,17043,17040,17041]]
def bodies : List Nat := [16936,16938,16936,16936,16935,16935]
theorem screened : grid.map (List.foldl Spatial.keep 513305) =
    bodies.map Spatial.price := by decide
def offers := PartialShapes.offers ++ bodies.map Spatial.price
set_option maxRecDepth 8192 in
theorem measured : offers.foldl Spatial.keep (88+1+513216) = 17040 := by decide
theorem certificate :
    17040 ∈ offers ∧ 17040 ≤ 513305 ∧ ∀ x ∈ offers, 17040 ≤ x := by
  have h := Spatial.minimum (88+1+513216) offers
  rw [measured] at h
  exact ⟨h.1.resolve_left (by decide), h.2⟩
end SpatialCredit

namespace SpatialContour

-- A transition at distance 1..12 ahead and distance 0..14 behind.
-- The two remaining codes denote no observed edge in the window.
def edge (front back : Nat) := front + 16*back
theorem unpack (front back : Nat) (f : front ≤ 13) (b : back ≤ 15) :
    edge front back < 256 ∧ edge front back % 16 = front ∧
    edge front back / 16 = back := by unfold edge; omega

def triple (a b c : Nat) := a + 16*b + 256*c
theorem tripleBound (a b c : Nat) (ha : a < 16) (hb : b < 16) (hc : c < 16) :
    triple a b c < 4096 ∧ triple a b c % 16 = a ∧
    triple a b c / 16 % 16 = b ∧ triple a b c / 256 = c := by
  unfold triple; omega

-- Each diagonal reads an existing bit in one of the eight causal windows.
def offset (j r : Nat) := ((j%3+1)*r)/3
theorem ray : ∀ j : Fin 6, ∀ r : Fin 9,
    4 ≤ 12 - offset j.val r.val ∧ 12 + offset j.val r.val ≤ 20 := by decide
theorem causal (pos stride row : Nat) (width : 16 ≤ stride) (above : 1 ≤ row) :
    pos + 12 < pos + row*stride := by
  have := Nat.mul_le_mul_right stride above
  omega

-- The silhouette uses only the number of marked pixels in a 2×3 tile.
def tile (a b : List Bool) := (a ++ b).count true
theorem tileSwap (a b : List Bool) : tile a b = tile b a := by
  simp [tile, List.count_append, Nat.add_comm]
theorem tileLimit (a b : List Bool) (ha : a.length = 3) (hb : b.length = 3) :
    tile a b ≤ 6 := by
  have h := List.count_le_length (a := true) (l := a ++ b)
  simpa [tile,ha,hb] using h

def slot (j hash : Nat) := j*65536 + hash%65536
theorem disjoint (j k h g : Nat) (lt : j < k) : slot j h < slot k g := by
  unfold slot; omega

def observe (hit miss : Nat) :=
  (min 255 (hit+1), if miss > 5 then 3+miss/2 else miss)
theorem counters (hit miss : Nat) (h : miss ≤ 255) :
    (observe hit miss).1 ≤ 255 ∧ (observe hit miss).2 ≤ 255 := by
  simp only [observe]; split <;> omega

end SpatialContour

namespace SpatialContour
-- The same target-aligned raster is read by both sides. Bits 8..15 of
-- each historical row form the central 8x8 square. The side windows
-- deliberately overlap it, including earlier and later columns.
def column (pixel : Nat → Nat → Nat) (j : Nat) :=
  (List.range 8).foldl (fun v i => 2*v + pixel (i+1) (8+j)) 0

theorem packed (xs : List Nat) (bit : Nat → Nat) (v : Nat)
    (h : ∀ i, bit i < 2) :
    xs.foldl (fun a i => 2*a + bit i) v < (v+1)*2^xs.length := by
  induction xs generalizing v with
  | nil => simp
  | cons a xs ih =>
    simp only [List.foldl_cons, List.length_cons, Nat.pow_succ]
    apply Nat.lt_of_lt_of_le (ih _)
    have bound : 2*v + bit a + 1 ≤ (v+1)*2 := by have := h a; omega
    exact Nat.le_trans (Nat.mul_le_mul_right (2^xs.length) bound)
      (by rw [Nat.mul_assoc, Nat.mul_comm 2]; exact Nat.le_refl _)

theorem embedding (pixel : Nat → Nat → Nat) (j : Nat)
    (h : ∀ r k, pixel r k < 2) : column pixel j < 256 := by
  have H := packed (List.range 8) (fun i => pixel (i+1) (8+j)) 0
    (fun i => h _ _)
  simpa [column] using H

theorem separate (i j : Nat) (hi : i < 8) (hj : j < 8) :
    26+i < 34+j ∧ 34+i < 42+j ∧ 42+j < 50 := by omega

-- Even if every extended embedding saturates, summation fits signed int.
theorem sumBound : 50*8192 < (2:Nat)^31 ∧ 128*8192 < (2:Nat)^31 := by decide

end SpatialContour

namespace SpatialContour

-- The selector occupies the existing one-byte SPB1 field.
def modes : List Nat := [120,121,122,123,124]
theorem selectors : ∀ m ∈ modes, 115 < m ∧ m < 256 := by decide

-- Twelve adjacent, twelve run, twelve tile and twelve ray contexts.
-- Optionally extend with 24 three-row contexts.
theorem counts : 3*4+3*4+6*2+6*2 = 48 ∧ 48+4*6 = 72 ∧
    26+8*3 = 50 ∧ 295*65536*4096 < (2:Nat)^63 := by decide

def bodies : List Nat := [16769,16802,16628,16627,16499]
def offers := SpatialCredit.offers ++ bodies.map Spatial.price
set_option maxRecDepth 8192 in
theorem measured : offers.foldl Spatial.keep (88+1+513216) = 16604 := by decide
theorem certificate :
    16604 ∈ offers ∧ 16604 ≤ 513305 ∧ ∀ x ∈ offers, 16604 ≤ x := by
  have h := Spatial.minimum (88+1+513216) offers
  rw [measured] at h
  exact ⟨h.1.resolve_left (by decide), h.2⟩
theorem comparison : 16604 + 302 = 16906 ∧ 16604 + 436 = 17040 := by decide

end SpatialContour
