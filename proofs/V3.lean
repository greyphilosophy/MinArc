import proofs.Mixer

/-! MinArc V3: composable reversible transforms, pluggable online predictors,
power-of-two (Q15) entropy coding, 32-bit ZPAQ-style range-split lemmas,
and two Calgary champion mechanism witnesses:
- Parsons' dual-timescale regime-change detector (dyadic EMAs 31/32, 511/512, cooldown 4096)
- Epstein-style multi-order bounded integer linear predictor (orders 2, 7, 20, 36, 80)

V3 reserves root byte 21 and delegates every other program to V2 (`decodeV2`),
so `MinArc.V1.extension` guarantees monotone non-regression over both V2 and V1.
Pure-kernel Lean 4.19.0 (no `sorry`, no `native_decide`). -/
namespace MinArc.V3

open MinArc.V1 MinArc.Adaptive

/-! ## 1. Reversible structural transforms (including non-causal) -/

structure Transform where
  enc : Bytes → Bytes
  dec : Bytes → Bytes
  inv : ∀ x, dec (enc x) = x
  len_eq : ∀ x, (enc x).length = x.length

def idT : Transform := ⟨id, id, fun _ => rfl, fun _ => rfl⟩

def comp (t₁ t₂ : Transform) : Transform :=
  ⟨fun x => t₂.enc (t₁.enc x),
   fun y => t₁.dec (t₂.dec y),
   fun x => by simp [t₂.inv, t₁.inv],
   fun x => by simp [t₂.len_eq, t₁.len_eq]⟩

def pipeline : List Transform → Transform
  | [] => idT
  | t :: ts => comp t (pipeline ts)

/-- Split `x` into full chunks of width `w > 0` plus a trailing remainder shorter than `w`. -/
def splitRows (w : Nat) (hw : 0 < w) (x : Bytes) : List Bytes × Bytes :=
  if x.length < w then
    ([], x)
  else
    let (rows, rem) := splitRows w hw (x.drop w)
    (x.take w :: rows, rem)
termination_by x.length
decreasing_by
  simp only [List.length_drop]
  omega

theorem splitRows_flatten (w : Nat) (hw : 0 < w) (x : Bytes) :
    (splitRows w hw x).1.flatten ++ (splitRows w hw x).2 = x := by
  unfold splitRows
  split
  · simp
  · dsimp only
    rw [List.flatten_cons, List.append_assoc, splitRows_flatten w hw (x.drop w),
      List.take_append_drop]
termination_by x.length
decreasing_by
  simp only [List.length_drop]
  omega

theorem splitRows_chunk_len (w : Nat) (hw : 0 < w) (x r : Bytes)
    (hr : r ∈ (splitRows w hw x).1) : r.length = w := by
  unfold splitRows at hr
  split at hr
  · contradiction
  · dsimp only at hr
    rcases List.mem_cons.mp hr with rfl | tail
    · simp [List.length_take]; omega
    · exact splitRows_chunk_len w hw (x.drop w) r tail
termination_by x.length
decreasing_by
  simp only [List.length_drop]
  omega

theorem splitRows_rem_lt (w : Nat) (hw : 0 < w) (x : Bytes) :
    (splitRows w hw x).2.length < w := by
  unfold splitRows
  split
  · assumption
  · dsimp only
    exact splitRows_rem_lt w hw (x.drop w)
termination_by x.length
decreasing_by
  simp only [List.length_drop]
  omega

theorem splitRows_append_chunks (w : Nat) (hw : 0 < w) (rows : List Bytes) (rem : Bytes)
    (hlen : ∀ r ∈ rows, r.length = w) (hrem : rem.length < w) :
    splitRows w hw (rows.flatten ++ rem) = (rows, rem) := by
  induction rows with
  | nil =>
    unfold splitRows
    simp [hrem]
  | cons r rs ih =>
    have hr : r.length = w := hlen r (by simp)
    have hge : ¬ (r ++ (rs.flatten ++ rem)).length < w := by
      rw [List.length_append, hr]; omega
    unfold splitRows
    rw [List.flatten_cons, List.append_assoc, if_neg hge]
    have htake : (r ++ (rs.flatten ++ rem)).take w = r := by
      rw [← hr]; exact List.take_left
    have hdrop : (r ++ (rs.flatten ++ rem)).drop w = rs.flatten ++ rem := by
      rw [← hr]; exact List.drop_left
    rw [htake, hdrop, ih (fun s hs => hlen s (by simp [hs]))]

/-- Non-causal row reversal keeping bytes within each width-`w` row and any short tail intact. -/
def reverseRows (w : Nat) (hw : 0 < w) (x : Bytes) : Bytes :=
  let (rows, rem) := splitRows w hw x
  rows.reverse.flatten ++ rem

theorem reverseRows_inv (w : Nat) (hw : 0 < w) (x : Bytes) :
    reverseRows w hw (reverseRows w hw x) = x := by
  unfold reverseRows
  have hlen : ∀ r ∈ (splitRows w hw x).1.reverse, r.length = w := by
    intro r hr
    exact splitRows_chunk_len w hw x r (List.mem_reverse.mp hr)
  have hrem : (splitRows w hw x).2.length < w := splitRows_rem_lt w hw x
  rw [splitRows_append_chunks w hw (splitRows w hw x).1.reverse (splitRows w hw x).2 hlen hrem]
  dsimp only
  rw [List.reverse_reverse, splitRows_flatten]

private theorem sum_append (xs ys : List Nat) : (xs ++ ys).sum = xs.sum + ys.sum := by
  induction xs with
  | nil => simp
  | cons a as ih => simp [ih, Nat.add_assoc]

private theorem sum_reverse (xs : List Nat) : xs.reverse.sum = xs.sum := by
  induction xs with
  | nil => rfl
  | cons a as ih =>
    rw [List.reverse_cons, sum_append, ih, List.sum_cons, List.sum_cons, List.sum_nil,
        Nat.add_zero, Nat.add_comm]

theorem reverseRows_len (w : Nat) (hw : 0 < w) (x : Bytes) :
    (reverseRows w hw x).length = x.length := by
  unfold reverseRows
  rw [List.length_append, List.length_flatten, List.map_reverse, sum_reverse,
      ← List.length_flatten, ← List.length_append, splitRows_flatten]

def reverseRowsT (w : Nat) (hw : 0 < w) : Transform :=
  ⟨reverseRows w hw, reverseRows w hw, reverseRows_inv w hw, reverseRows_len w hw⟩

/-- Calgary `pic` uses 216-byte rows (see `proofs/INSUFFICIENCY.md`). -/
def reversePicRowsT : Transform := reverseRowsT 216 (by decide)

theorem reverseRows_non_causal :
    reverseRows 2 (by decide) [1, 2, 3, 4] = [3, 4, 1, 2] := by
  simp only [reverseRows]
  rw [splitRows]; simp only [show ¬([1, 2, 3, 4] : Bytes).length < 2 by decide, ↓reduceIte]
  rw [splitRows]; simp only [show ¬([3, 4] : Bytes).length < 2 by decide, ↓reduceIte]
  rw [splitRows]; simp only [show ([] : Bytes).length < 2 by decide, ↓reduceIte]
  decide

theorem delta_len (xs : Bytes) (p : UInt8) : (delta p xs).length = xs.length := by
  induction xs generalizing p with
  | nil => rfl
  | cons b bs ih => simp [delta, ih b]

def byteDeltaT : Transform :=
  ⟨delta 0, scan 0, fun x => scan_delta x 0, fun x => delta_len x 0⟩

def xorDelta : UInt8 → Bytes → Bytes
  | _, [] => []
  | p, b :: bs => (b ^^^ p) :: xorDelta b bs

theorem xorDelta_len (xs : Bytes) (p : UInt8) : (xorDelta p xs).length = xs.length := by
  induction xs generalizing p with
  | nil => rfl
  | cons b bs ih => simp [xorDelta, ih b]

theorem xorScan_xorDelta (xs : Bytes) (p : UInt8) : xorScan p (xorDelta p xs) = xs := by
  induction xs generalizing p with
  | nil => rfl
  | cons b bs ih =>
    simp only [xorDelta, xorScan]
    have hcancel : (b ^^^ p) ^^^ p = b := by
      rw [UInt8.xor_assoc, UInt8.xor_self, UInt8.xor_zero]
    rw [hcancel, ih b]

def xorDeltaT : Transform :=
  ⟨xorDelta 0, xorScan 0, fun x => xorScan_xorDelta x 0, fun x => xorDelta_len x 0⟩

def pairSwap : Bytes → Bytes
  | a :: b :: rest => b :: a :: pairSwap rest
  | x => x

theorem pairSwap_inv (x : Bytes) : pairSwap (pairSwap x) = x := by
  match x with
  | [] => rfl
  | [_] => rfl
  | a :: b :: rest => simp [pairSwap, pairSwap_inv rest]

theorem pairSwap_len (x : Bytes) : (pairSwap x).length = x.length := by
  match x with
  | [] => rfl
  | [_] => rfl
  | a :: b :: rest => simp [pairSwap, pairSwap_len rest]

def pairSwapT : Transform := ⟨pairSwap, pairSwap, pairSwap_inv, pairSwap_len⟩

/-! ## 2. Composable Q15 online predictors, mixer, and APM/SSE calibration -/

/-- Strictly interior probability in Q15: `val / 32768 ∈ (0, 1)`. -/
structure Prob15 where
  val : Nat
  pos : 0 < val
  lt : val < 32768

def clampProb15 (n : Nat) : Prob15 :=
  ⟨max 1 (min 32767 n), by omega, by omega⟩

structure Predictor (S : Type) where
  init : S
  predict : S → Prob15
  update : S → Bool → S

/-- Generic encoder/decoder synchronization over any exact binary channel
(lifting `DecodedGradient.replay` to arbitrary `Predictor` instances). -/
theorem replay_sync {S : Type} (m : Predictor S)
    (decodeBit : Prob15 → Prob15 → Bool → Bool)
    (exact : ∀ p y, decodeBit p p y = y)
    (bits : List Bool) (a b : S) (same : a = b) :
    (bits.foldl (fun pair y =>
      (m.update pair.1 y,
       m.update pair.2 (decodeBit (m.predict pair.1) (m.predict pair.2) y)))
      (a, b)).1 =
    (bits.foldl (fun pair y =>
      (m.update pair.1 y,
       m.update pair.2 (decodeBit (m.predict pair.1) (m.predict pair.2) y)))
      (a, b)).2 := by
  induction bits generalizing a b with
  | nil => exact same
  | cons y ys ih =>
    subst b
    simp only [List.foldl_cons, exact]
    exact ih _ _ rfl

/-- Convex integer blend of two interior Q15 probabilities with weight `w ∈ [0, 256]`. -/
def blendProb15 (w : Nat) (hw : w ≤ 256) (p₁ p₂ : Prob15) : Prob15 :=
  ⟨((256 - w) * p₁.val + w * p₂.val) / 256,
   by
     have h1 : 256 - w ≤ (256 - w) * p₁.val :=
       Nat.le_trans (by omega) (Nat.mul_le_mul_left (256 - w) p₁.pos)
     have h2 : w ≤ w * p₂.val :=
       Nat.le_trans (by omega) (Nat.mul_le_mul_left w p₂.pos)
     omega,
   by
     have hp1 : p₁.val ≤ 32767 := Nat.le_of_lt_succ p₁.lt
     have hp2 : p₂.val ≤ 32767 := Nat.le_of_lt_succ p₂.lt
     have h1 : (256 - w) * p₁.val ≤ (256 - w) * 32767 := Nat.mul_le_mul_left (256 - w) hp1
     have h2 : w * p₂.val ≤ w * 32767 := Nat.mul_le_mul_left w hp2
     have hsum : (256 - w) * 32767 + w * 32767 = 256 * 32767 := by
       rw [← Nat.add_mul, Nat.sub_add_cancel hw]
     omega⟩

/-- Composable two-expert adaptive mixer preserving interior Q15 probabilities. -/
def mix2 {S₁ S₂ W : Type}
    (m₁ : Predictor S₁) (m₂ : Predictor S₂)
    (w0 : W) (weightOf : W → { w : Nat // w ≤ 256 })
    (updateW : W → Prob15 → Prob15 → Bool → W) : Predictor (S₁ × S₂ × W) where
  init := (m₁.init, m₂.init, w0)
  predict s :=
    let w := weightOf s.2.2
    blendProb15 w.val w.property (m₁.predict s.1) (m₂.predict s.2.1)
  update s b :=
    let p₁ := m₁.predict s.1
    let p₂ := m₂.predict s.2.1
    (m₁.update s.1 b, m₂.update s.2.1 b, updateW s.2.2 p₁ p₂ b)

/-- Composable APM / SSE post-refinement stage over any underlying predictor. -/
def withAPM {S C : Type}
    (m : Predictor S) (c0 : C)
    (refine : C → Prob15 → Prob15)
    (updateC : C → Prob15 → Bool → C) : Predictor (S × C) where
  init := (m.init, c0)
  predict s := refine s.2 (m.predict s.1)
  update s b :=
    let p := m.predict s.1
    (m.update s.1 b, updateC s.2 p b)

/-- Online Laplace/Beta bit predictor clamped strictly inside `[1, 32767]`. -/
def betaPredictor : Predictor (Nat × Nat) where
  init := (0, 0)
  predict s := clampProb15 (((s.1 + 1) * 32768) / (s.1 + s.2 + 2))
  update s b := if b then (s.1 + 1, s.2) else (s.1, s.2 + 1)

/-! ## 3. Champion Witness #1: Parsons' dual-timescale regime-change detector -/

/-- Exact dyadic EMA parameters from `research/shortest_x86/champions/change.py`:
`fast = 31/32 * fast + 1/32 * loss`, `slow = 511/512 * slow + 1/512 * loss`,
`cooldown = 4096`. Loss and threshold share any fixed-point unit (e.g. Q16 bits). -/
structure ParsonsState where
  fast : Nat
  slow : Nat
  cooldown : Nat
  deriving DecidableEq

def parsonsInit (initLoss : Nat) : ParsonsState :=
  ⟨initLoss, initLoss, 4096⟩

def parsonsStep (threshold : Nat) (s : ParsonsState) (loss : Nat) : ParsonsState × Bool :=
  let f := (31 * s.fast + loss) / 32
  let sl := (511 * s.slow + loss) / 512
  if s.cooldown > 0 then
    (⟨f, sl, s.cooldown - 1⟩, false)
  else if f > sl + threshold then
    (⟨f, f, 4096⟩, true)
  else
    (⟨f, sl, 0⟩, false)

theorem parsons_cooldown_bound (threshold : Nat) (s : ParsonsState) (loss : Nat)
    (hc : s.cooldown ≤ 4096) : (parsonsStep threshold s loss).1.cooldown ≤ 4096 := by
  unfold parsonsStep
  dsimp only
  split
  · dsimp only; omega
  · split <;> (dsimp only; omega)

theorem parsons_no_trigger_in_cooldown (threshold : Nat) (s : ParsonsState) (loss : Nat)
    (hc : s.cooldown > 0) : (parsonsStep threshold s loss).2 = false := by
  unfold parsonsStep
  dsimp only
  rw [if_pos hc]

theorem parsons_reset_invariant (threshold : Nat) (s : ParsonsState) (loss : Nat)
    (htrig : (parsonsStep threshold s loss).2 = true) :
    let s' := (parsonsStep threshold s loss).1
    s'.slow = s'.fast ∧ s'.cooldown = 4096 := by
  unfold parsonsStep at htrig ⊢
  dsimp only at htrig ⊢
  split at htrig
  · contradiction
  · split at htrig
    · simp_all
    · contradiction

def parsonsRun (threshold : Nat) : ParsonsState → List Nat → List Bool
  | _, [] => []
  | s, l :: ls =>
    let (s', fired) := parsonsStep threshold s l
    fired :: parsonsRun threshold s' ls

/-- No trigger can fire during the first `s.cooldown` observations. -/
theorem parsons_silent_for_cooldown (threshold : Nat) (s : ParsonsState) (ls : List Nat)
    (hshort : ls.length ≤ s.cooldown) :
    ∀ b ∈ parsonsRun threshold s ls, b = false := by
  induction ls generalizing s with
  | nil => simp [parsonsRun]
  | cons l ls ih =>
    intro b hb
    simp only [List.length_cons] at hshort
    have hc : s.cooldown > 0 := by omega
    have hstep : (parsonsStep threshold s l).2 = false :=
      parsons_no_trigger_in_cooldown threshold s l hc
    have hnext : (parsonsStep threshold s l).1.cooldown = s.cooldown - 1 := by
      unfold parsonsStep; dsimp only; rw [if_pos hc]
    unfold parsonsRun at hb
    rw [show (let (s', fired) := parsonsStep threshold s l; fired :: parsonsRun threshold s' ls) =
        (parsonsStep threshold s l).2 :: parsonsRun threshold (parsonsStep threshold s l).1 ls by rfl] at hb
    rw [hstep] at hb
    rcases List.mem_cons.mp hb with rfl | tail
    · rfl
    · exact ih (parsonsStep threshold s l).1 (by omega) b tail

/-- After any trigger, the next 4,096 observations cannot trigger again. -/
theorem parsons_spacing (threshold : Nat) (s : ParsonsState) (loss : Nat) (rest : List Nat)
    (htrig : (parsonsStep threshold s loss).2 = true) :
    ∀ b ∈ parsonsRun threshold (parsonsStep threshold s loss).1 (rest.take 4096), b = false := by
  have hres := parsons_reset_invariant threshold s loss htrig
  dsimp only at hres
  have hlen : (rest.take 4096).length ≤ (parsonsStep threshold s loss).1.cooldown := by
    rw [hres.2, List.length_take]
    omega
  exact parsons_silent_for_cooldown threshold (parsonsStep threshold s loss).1 _ hlen

/-- Exact replay synchronization when encoder and decoder compute identical byte losses. -/
theorem parsons_sync (threshold : Nat) (a b : ParsonsState) (xs ys : List Nat)
    (hinit : a = b) (hloss : xs = ys) :
    parsonsRun threshold a xs = parsonsRun threshold b ys := by
  rw [hinit, hloss]

/-! ## 4. Champion Witness #2: Epstein-style bounded multi-order linear filter -/

/-- Filter orders ablated in `research/shortest_x86/champions/README.md`. -/
def epsteinOrders : List Nat := [2, 7, 20, 36, 80]

def clampInt (limit x : Int) : Int := max (-limit) (min limit x)

theorem clampInt_bound (limit x : Int) (hl : 0 ≤ limit) :
    -limit ≤ clampInt limit x ∧ clampInt limit x ≤ limit := by
  unfold clampInt
  omega

def dotInt : List Int → List Int → Int
  | w :: ws, h :: hs => w * h + dotInt ws hs
  | _, _ => 0

def filterPredict (hist : Bytes) (weights : List Int) (shift : Nat) : UInt8 :=
  let s := dotInt weights (hist.map fun b => Int.ofNat b.toNat)
  UInt8.ofNat (s.tdiv (Int.ofNat (2 ^ shift))).toNat

def filterUpdate (wmax : Int) (weights : List Int) (hist : Bytes) (err : Int) : List Int :=
  match weights, hist with
  | w :: ws, h :: hs =>
    let step : Int := if h.toNat ≥ 128 then err else -err
    clampInt wmax (w + step) :: filterUpdate wmax ws hs err
  | ws, _ => ws

theorem filterUpdate_bounded (wmax : Int) (hw : 0 ≤ wmax)
    (weights : List Int) (hist : Bytes) (err : Int)
    (hprev : ∀ w ∈ weights, -wmax ≤ w ∧ w ≤ wmax) :
    ∀ w ∈ filterUpdate wmax weights hist err, -wmax ≤ w ∧ w ≤ wmax := by
  induction weights generalizing hist with
  | nil => simp [filterUpdate]
  | cons w ws ih =>
    cases hist with
    | nil =>
      simpa [filterUpdate] using hprev
    | cons h hs =>
      intro v hv
      simp only [filterUpdate, List.mem_cons] at hv
      rcases hv with rfl | tail
      · exact clampInt_bound wmax _ hw
      · exact ih hs (fun u hu => hprev u (by simp [hu])) v tail

def filterStepState (order : Nat) (wmax : Int) (shift : Nat)
    (state : Bytes × List Int) (x : UInt8) : Bytes × List Int :=
  let (hist, ws) := state
  let pred := filterPredict hist ws shift
  let err : Int := Int.ofNat x.toNat - Int.ofNat pred.toNat
  let ws' := filterUpdate wmax ws hist err
  let hist' := (x :: hist).take order
  (hist', ws')

def filterEnc (order : Nat) (wmax : Int) (shift : Nat) :
    Bytes × List Int → Bytes → Bytes
  | _, [] => []
  | st, x :: xs =>
    let r := x - filterPredict st.1 st.2 shift
    r :: filterEnc order wmax shift (filterStepState order wmax shift st x) xs

def filterDec (order : Nat) (wmax : Int) (shift : Nat) :
    Bytes × List Int → Bytes → Bytes
  | _, [] => []
  | st, r :: rs =>
    let x := r + filterPredict st.1 st.2 shift
    x :: filterDec order wmax shift (filterStepState order wmax shift st x) rs

/-- Exact byte-for-byte round-trip for every order, weight bound, shift, and input. -/
theorem filter_roundtrip (order : Nat) (wmax : Int) (shift : Nat)
    (st : Bytes × List Int) (xs : Bytes) :
    filterDec order wmax shift st (filterEnc order wmax shift st xs) = xs := by
  induction xs generalizing st with
  | nil => rfl
  | cons x xs ih =>
    simp only [filterEnc, filterDec]
    have hx : x - filterPredict st.1 st.2 shift + filterPredict st.1 st.2 shift = x := by
      simp [UInt8.sub_add_cancel]
    rw [hx, ih]

theorem filterEnc_len (order : Nat) (wmax : Int) (shift : Nat)
    (st : Bytes × List Int) (xs : Bytes) :
    (filterEnc order wmax shift st xs).length = xs.length := by
  induction xs generalizing st with
  | nil => rfl
  | cons x xs ih => simp [filterEnc, ih]

def filterTransform (order : Nat) (wmax : Int) (shift : Nat) : Transform :=
  let init : Bytes × List Int := (List.replicate order 0, List.replicate order 0)
  ⟨filterEnc order wmax shift init,
   filterDec order wmax shift init,
   filter_roundtrip order wmax shift init,
   filterEnc_len order wmax shift init⟩

/-- Order-2 bounded integer linear predictor (matching the seismic tail-mass order). -/
def seismicOrder2T : Transform := filterTransform 2 256 8

/-! ## 5. Exact 16-bit ZPAQ range split and power-of-two (Q15) dyadic codec -/

/-- Matches `MinArc.V1.Champion.first`: `floor((2^32 - 1) * c / 65536) < z`. -/
def rangeFirst (c z : Nat) : Bool :=
  decide (4294967295 * c / 65536 < z)

/-- Directly resolves `ChampionBudget.no_direct_pop`: a 16-bit range decoder separates
both extreme 32-bit code words at every interior split `0 < c < 65536`. -/
theorem range_distinguishes_extremes (c : Nat) (lo : 0 < c) (hi : c < 65536) :
    rangeFirst c 0 = false ∧ rangeFirst c 4294967295 = true := by
  unfold rangeFirst
  constructor
  · simp
  · have hlt : 4294967295 * c / 65536 < 4294967295 := by omega
    simp [hlt]

def rangeSplit (lo hi c : Nat) : Nat :=
  lo + ((hi - lo) * c) / 65536

theorem rangeSplit_interior (lo hi c : Nat) (hspan : 65536 ≤ hi - lo)
    (hc0 : 0 < c) (hc1 : c < 65536) :
    lo < rangeSplit lo hi c ∧ rangeSplit lo hi c < hi := by
  unfold rangeSplit
  have h1 : 65536 ≤ (hi - lo) * c := Nat.le_trans hspan (Nat.le_mul_of_pos_right _ hc0)
  have h2 : (hi - lo) * c < (hi - lo) * 65536 := Nat.mul_lt_mul_of_pos_left hc1 (by omega)
  omega

/-- Exact 1-step partition theorem for a 16-bit range split on `[lo, hi]`. -/
theorem range_step_partition (lo hi c z : Nat) (hspan : 65536 ≤ hi - lo)
    (hc0 : 0 < c) (hc1 : c < 65536) (hlo : lo ≤ z) (hhi : z ≤ hi) :
    let mid := rangeSplit lo hi c
    if decide (mid < z) then mid + 1 ≤ z ∧ z ≤ hi else lo ≤ z ∧ z ≤ mid := by
  dsimp only
  have ⟨_, _⟩ := rangeSplit_interior lo hi c hspan hc0 hc1
  by_cases h : rangeSplit lo hi c < z <;> simp [h] <;> omega

/-- Power-of-two (`32768`) dyadic ANS/range rank step using strictly interior `Prob15`. -/
def push15 (p : Prob15) (b : Bool) (r : Nat) : Nat :=
  if b then
    32768 * (r / p.val) + (32768 - p.val) + r % p.val
  else
    32768 * (r / (32768 - p.val)) + r % (32768 - p.val)

def pop15 (p : Prob15) (r : Nat) : Bool × Nat :=
  let q := r / 32768
  let rem := r % 32768
  if rem < 32768 - p.val then
    (false, q * (32768 - p.val) + rem)
  else
    (true, q * p.val + (rem - (32768 - p.val)))

theorem pop_push15 (p : Prob15) (b : Bool) (r : Nat) :
    pop15 p (push15 p b r) = (b, r) := by
  have hp0 : 0 < p.val := p.pos
  have hp1 : p.val < 32768 := p.lt
  cases b with
  | false =>
    unfold push15 pop15
    simp only [Bool.false_eq_true, ↓reduceIte]
    have hrem : r % (32768 - p.val) < 32768 - p.val := Nat.mod_lt _ (by omega)
    have hq : (32768 * (r / (32768 - p.val)) + r % (32768 - p.val)) / 32768 =
        r / (32768 - p.val) := by omega
    have hm : (32768 * (r / (32768 - p.val)) + r % (32768 - p.val)) % 32768 =
        r % (32768 - p.val) := by omega
    rw [hq, hm, if_pos hrem]
    congr 1
    rw [Nat.mul_comm]
    exact Nat.div_add_mod r (32768 - p.val)
  | true =>
    unfold push15 pop15
    simp only [↓reduceIte]
    have hrem : r % p.val < p.val := Nat.mod_lt _ hp0
    have hq : (32768 * (r / p.val) + (32768 - p.val) + r % p.val) / 32768 =
        r / p.val := by omega
    have hm : (32768 * (r / p.val) + (32768 - p.val) + r % p.val) % 32768 =
        (32768 - p.val) + r % p.val := by omega
    rw [hq, hm, if_neg (by omega)]
    congr 1
    rw [Nat.add_sub_cancel_left, Nat.mul_comm]
    exact Nat.div_add_mod r p.val

def encodeBits15 {S : Type} (m : Predictor S) (s : S) : List Bool → Nat
  | [] => 0
  | b :: bs => push15 (m.predict s) b (encodeBits15 m (m.update s b) bs)

def decodeBits15 {S : Type} (m : Predictor S) (s : S) : Nat → Nat → Option (List Bool)
  | 0, r => if r = 0 then some [] else none
  | n + 1, r =>
    let (b, r') := pop15 (m.predict s) r
    (decodeBits15 m (m.update s b) n r').map (b :: ·)

/-- Universal exact round-trip for every `Predictor S`, state, and bit sequence. -/
theorem synchronized15 {S : Type} (m : Predictor S) (s : S) (bs : List Bool) :
    decodeBits15 m s bs.length (encodeBits15 m s bs) = some bs := by
  induction bs generalizing s with
  | nil => rfl
  | cons b bs ih =>
    rw [List.length_cons, encodeBits15, decodeBits15, pop_push15]
    simp [ih]

/-! ## 5b. Champion Witness #3: multi-order context mixer + APM/SSE stage -/

/-- Clamp an integer mixer weight into `[1, 256]` so total weight is always positive. -/
def clampWeight (n : Nat) : Nat := max 1 (min 256 n)

theorem clampWeight_bounds (n : Nat) : 1 ≤ clampWeight n ∧ clampWeight n ≤ 256 := by
  unfold clampWeight; omega

/-- Convex blend of three interior Q15 probabilities with positive weights. -/
def blendProb3 (w0 w1 w2 : Nat) (hpos : 0 < w0 + w1 + w2)
    (p0 p1 p2 : Prob15) : Prob15 :=
  let total := w0 + w1 + w2
  let num := w0 * p0.val + w1 * p1.val + w2 * p2.val
  ⟨num / total,
   by
     have h0 : w0 ≤ w0 * p0.val := Nat.le_trans (by omega) (Nat.mul_le_mul_left w0 p0.pos)
     have h1 : w1 ≤ w1 * p1.val := Nat.le_trans (by omega) (Nat.mul_le_mul_left w1 p1.pos)
     have h2 : w2 ≤ w2 * p2.val := Nat.le_trans (by omega) (Nat.mul_le_mul_left w2 p2.pos)
     exact Nat.div_pos (by omega) hpos,
   by
     have h0 : w0 * p0.val ≤ w0 * 32767 := Nat.mul_le_mul_left w0 (Nat.le_of_lt_succ p0.lt)
     have h1 : w1 * p1.val ≤ w1 * 32767 := Nat.mul_le_mul_left w1 (Nat.le_of_lt_succ p1.lt)
     have h2 : w2 * p2.val ≤ w2 * 32767 := Nat.mul_le_mul_left w2 (Nat.le_of_lt_succ p2.lt)
     have hsum : w0 * 32767 + w1 * 32767 + w2 * 32767 = total * 32767 := by
       rw [← Nat.add_mul, ← Nat.add_mul]
     have hlt : num < total * 32768 := by
       have h1 : num ≤ total * 32767 := by omega
       have h2 : total * 32767 < total * 32768 := Nat.mul_lt_mul_of_pos_left (by decide) hpos
       omega
     exact Nat.div_lt_of_lt_mul hlt⟩

def betaProb (ones zeros : Nat) : Prob15 :=
  clampProb15 (((ones + 1) * 32768) / (ones + zeros + 2))

def bitErr (p : Prob15) (b : Bool) : Nat :=
  if b then 32768 - p.val else p.val

def adjustWeight (w eModel eMix : Nat) : Nat :=
  if eModel < eMix then clampWeight (w + 1)
  else if eModel > eMix then clampWeight (w - 1)
  else clampWeight w

theorem adjustWeight_bounds (w eModel eMix : Nat) :
    1 ≤ adjustWeight w eModel eMix ∧ adjustWeight w eModel eMix ≤ 256 := by
  unfold adjustWeight
  split
  · exact clampWeight_bounds _
  · split <;> exact clampWeight_bounds _

def bumpCount (c : Nat × Nat) (b : Bool) : Nat × Nat :=
  if b then (c.1 + 1, c.2) else (c.1, c.2 + 1)

def tableSet {α : Type} (t : Nat → α) (k : Nat) (v : α) : Nat → α :=
  fun i => if i = k then v else t i

/-- Multi-order (0, 1, 2) context-mixing predictor with adaptive per-prefix weights
and a 32-bin APM/SSE calibration table keyed by `(bitPrefix, pMix / 1024)`. -/
structure CMState where
  pre : Nat
  k : Nat
  b1 : Nat
  b2 : Nat
  o0 : Nat → Nat × Nat
  o1 : Nat → Nat × Nat
  o2 : Nat → Nat × Nat
  mw : Nat → Nat × Nat × Nat
  apm : Nat → Nat × Nat

def cmInit : CMState :=
  { pre := 1
    k := 0
    b1 := 0
    b2 := 0
    o0 := fun _ => (0, 0)
    o1 := fun _ => (0, 0)
    o2 := fun _ => (0, 0)
    mw := fun _ => (1, 2, 4)
    apm := fun _ => (0, 0) }

def cmMixPredict (s : CMState) : Prob15 :=
  let c0 := s.o0 s.pre
  let c1 := s.o1 (s.b1 * 256 + s.pre)
  let c2 := s.o2 ((s.b2 * 256 + s.b1) * 256 + s.pre)
  let (rw0, rw1, rw2) := s.mw s.pre
  let w0 := clampWeight rw0
  let w1 := clampWeight rw1
  let w2 := clampWeight rw2
  blendProb3 w0 w1 w2 (by have := (clampWeight_bounds rw0).1; omega)
    (betaProb c0.1 c0.2) (betaProb c1.1 c1.2) (betaProb c2.1 c2.2)

def cmAPMPredict (s : CMState) : Prob15 :=
  let pMix := cmMixPredict s
  let bucket := s.apm (s.pre * 32 + pMix.val / 1024)
  let w := min 256 (bucket.1 + bucket.2)
  blendProb15 w (Nat.min_le_left _ _) pMix (betaProb bucket.1 bucket.2)

def cmAPMUpdate (s : CMState) (b : Bool) : CMState :=
  let k0 := s.pre
  let k1 := s.b1 * 256 + s.pre
  let k2 := (s.b2 * 256 + s.b1) * 256 + s.pre
  let p0 := betaProb (s.o0 k0).1 (s.o0 k0).2
  let p1 := betaProb (s.o1 k1).1 (s.o1 k1).2
  let p2 := betaProb (s.o2 k2).1 (s.o2 k2).2
  let pMix := cmMixPredict s
  let eMix := bitErr pMix b
  let (rw0, rw1, rw2) := s.mw s.pre
  let w' := (adjustWeight rw0 (bitErr p0 b) eMix,
             adjustWeight rw1 (bitErr p1 b) eMix,
             adjustWeight rw2 (bitErr p2 b) eMix)
  let ka := s.pre * 32 + pMix.val / 1024
  let nextPre := 2 * s.pre + b.toNat
  let done := s.k == 7
  { pre := if done then 1 else nextPre
    k := (s.k + 1) % 8
    b1 := if done then nextPre % 256 else s.b1
    b2 := if done then s.b1 else s.b2
    o0 := tableSet s.o0 k0 (bumpCount (s.o0 k0) b)
    o1 := tableSet s.o1 k1 (bumpCount (s.o1 k1) b)
    o2 := tableSet s.o2 k2 (bumpCount (s.o2 k2) b)
    mw := tableSet s.mw s.pre w'
    apm := tableSet s.apm ka (bumpCount (s.apm ka) b) }

/-- Champion Witness #3: order-0/1/2 context mixer with adaptive weights and APM/SSE. -/
def cmAPMPredictor : Predictor CMState where
  init := cmInit
  predict := cmAPMPredict
  update := cmAPMUpdate

theorem cmAPM_weights_bounded (s : CMState) (b : Bool) (key : Nat)
    (hprev : ∀ i,
      let (w0, w1, w2) := s.mw i
      (1 ≤ w0 ∧ w0 ≤ 256) ∧ (1 ≤ w1 ∧ w1 ≤ 256) ∧ (1 ≤ w2 ∧ w2 ≤ 256)) :
    let (w0, w1, w2) := (cmAPMUpdate s b).mw key
    (1 ≤ w0 ∧ w0 ≤ 256) ∧ (1 ≤ w1 ∧ w1 ≤ 256) ∧ (1 ≤ w2 ∧ w2 ≤ 256) := by
  unfold cmAPMUpdate tableSet
  dsimp only
  split
  · exact ⟨adjustWeight_bounds _ _ _, adjustWeight_bounds _ _ _, adjustWeight_bounds _ _ _⟩
  · exact hprev key

theorem cmAPM_roundtrip (bs : List Bool) :
    decodeBits15 cmAPMPredictor cmAPMPredictor.init bs.length
      (encodeBits15 cmAPMPredictor cmAPMPredictor.init bs) = some bs :=
  synchronized15 cmAPMPredictor cmAPMPredictor.init bs

theorem cmAPM_replay_sync
    (decodeBit : Prob15 → Prob15 → Bool → Bool)
    (exact : ∀ p y, decodeBit p p y = y)
    (bs : List Bool) (a b : CMState) (same : a = b) :
    (bs.foldl (fun pair y =>
      (cmAPMPredictor.update pair.1 y,
       cmAPMPredictor.update pair.2
         (decodeBit (cmAPMPredictor.predict pair.1) (cmAPMPredictor.predict pair.2) y)))
      (a, b)).1 =
    (bs.foldl (fun pair y =>
      (cmAPMPredictor.update pair.1 y,
       cmAPMPredictor.update pair.2
         (decodeBit (cmAPMPredictor.predict pair.1) (cmAPMPredictor.predict pair.2) y)))
      (a, b)).2 :=
  replay_sync cmAPMPredictor decodeBit exact bs a b same

/-! ## 6. V3 decoder (arbitrary `toLE` length framing) and monotone extension over V2 & V1 -/

inductive PredId | beta | cmAPM
  deriving DecidableEq

def predById : UInt8 → Option PredId
  | 0 => some .beta
  | 1 => some .cmAPM
  | _ => none

def encPred : PredId → List Bool → Nat
  | .beta, bs => encodeBits15 betaPredictor betaPredictor.init bs
  | .cmAPM, bs => encodeBits15 cmAPMPredictor cmAPMPredictor.init bs

def decPred : PredId → Nat → Nat → Option (List Bool)
  | .beta, n, r => decodeBits15 betaPredictor betaPredictor.init n r
  | .cmAPM, n, r => decodeBits15 cmAPMPredictor cmAPMPredictor.init n r

theorem decPred_encPred (pid : PredId) (bs : List Bool) :
    decPred pid bs.length (encPred pid bs) = some bs := by
  cases pid
  · exact synchronized15 betaPredictor betaPredictor.init bs
  · exact synchronized15 cmAPMPredictor cmAPMPredictor.init bs

def transformById : UInt8 → Option Transform
  | 0 => some idT
  | 1 => some reversePicRowsT
  | 2 => some byteDeltaT
  | 3 => some xorDeltaT
  | 4 => some pairSwapT
  | 5 => some seismicOrder2T
  | 6 => some (comp byteDeltaT reversePicRowsT)
  | _ => none

/-- Wire format: `[21, pid, tid, nlen, ...lenBytes, ...payload]` supporting
arbitrary lengths via `toLE` (whenever `(toLE x.length).length < 256`, i.e. `< 2^2040` bytes). -/
def encodeV3 (pidByte : UInt8) (pid : PredId) (tid : UInt8) (t : Transform) (x : Bytes) : Bytes :=
  let lenBytes := toLE x.length
  21 :: pidByte :: tid :: UInt8.ofNat lenBytes.length ::
    (lenBytes ++ toLE (encPred pid ((t.enc x).flatMap bits)))

def decodeV3 : Decoder
  | 21 :: pidByte :: tid :: nlen :: rest =>
    match predById pidByte, transformById tid with
    | some pid, some t =>
      let k := nlen.toNat
      if rest.length < k then none
      else
        let len := fromLE (rest.take k)
        let payload := rest.drop k
        (decPred pid (8 * len) (fromLE payload)).map (fun bs => t.dec (bytesOf bs))
    | _, _ => none
  | p => decodeV2 p

theorem v3_roundtrip (pidByte : UInt8) (pid : PredId) (hp : predById pidByte = some pid)
    (tid : UInt8) (t : Transform) (ht : transformById tid = some t)
    (x : Bytes) (hlen : (toLE x.length).length < 256) :
    decodeV3 (encodeV3 pidByte pid tid t x) = some x := by
  simp only [encodeV3, decodeV3, hp, ht]
  have hk : (UInt8.ofNat (toLE x.length).length).toNat = (toLE x.length).length :=
    Nat.mod_eq_of_lt hlen
  rw [hk]
  have hge : ¬ (toLE x.length ++ toLE (encPred pid ((t.enc x).flatMap bits))).length <
      (toLE x.length).length := by
    rw [List.length_append]; omega
  rw [if_neg hge, List.take_left, List.drop_left, fromLE_toLE, fromLE_toLE]
  have hbits : 8 * x.length = ((t.enc x).flatMap bits).length := by
    rw [bits_size, t.len_eq]
  rw [hbits, decPred_encPred]
  simp [bytes_inverse, t.inv]

theorem preservesV2 (p x : Bytes) (h : decodeV2 p = some x) : decodeV3 p = some x := by
  unfold decodeV3
  split
  · next pidByte tid nlen rest =>
    unfold decodeV2 at h
    split at h
    · next _ _ _ heq => simp at heq
    · unfold MinArc.V1.decode at h
      rw [exec_op 21 _ (by decide) (by decide) (by decide)] at h
      cases e : exec (pidByte :: tid :: nlen :: rest) with
      | none => rw [e] at h; contradiction
      | some s => rw [e] at h; contradiction
  · exact h

theorem preservesV1 (p x : Bytes) (h : MinArc.V1.decode p = some x) : decodeV3 p = some x :=
  preservesV2 p x (MinArc.Adaptive.preserves p x h)

def solveV3 (x : Bytes) : Bytes :=
  pick decodeV3 x (through x.length) (literal x)

theorem optimalV3 (x : Bytes) : Shortest decodeV3 x (solveV3 x) := by
  obtain ⟨ok, cost, bound⟩ := pick_spec decodeV3 x (through x.length) (literal x)
    (preservesV1 _ _ (universal x))
  refine ⟨ok, ?_⟩
  intro q h
  by_cases le : q.length ≤ x.length
  · exact bound q ((through_iff q _).mpr le) h
  · exact Nat.le_trans cost (show x.length + 1 ≤ q.length by omega)

theorem v3_non_regression (x : Bytes) : (solveV3 x).length ≤ (solveV2 x).length :=
  extension preservesV2 (optimalV2 x) (optimalV3 x)

theorem v3_non_regression_v1 (x : Bytes) : (solveV3 x).length ≤ (solve x).length :=
  extension preservesV1 (solve_optimal x) (optimalV3 x)

end MinArc.V3
