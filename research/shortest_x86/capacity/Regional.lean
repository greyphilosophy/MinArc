import Std

namespace MinArc.Regional

-- PR 69's two rates. This model rounds down to 1/512 bit after each byte.
structure Monitor where
  fast : Nat := 1024
  slow : Nat := 1024
  waitBytes : Nat := 4096
  deriving DecidableEq, Repr

def smooth (d prev sample : Nat) := ((d-1)*prev + sample)/d

def update (s : Monitor) (loss : Nat) : Monitor × Bool :=
  let f := smooth 32 s.fast loss
  let b := smooth 512 s.slow loss
  if s.waitBytes = 0 ∧ 20*f > 20*b + 37*512 then
    (⟨f,f,4096⟩,true)
  else (⟨f,b,s.waitBytes-1⟩,false)

theorem steady (x : Nat) :
    smooth 32 x x = x ∧ smooth 512 x x = x := by
  unfold smooth
  omega

theorem noChatter (s : Monitor) (x : Nat) (h : (update s x).2 = true) :
    (update s x).1.waitBytes = 4096 ∧
    (update s x).1.fast = (update s x).1.slow := by
  simp only [update] at *
  split <;> simp_all

def run (s : Monitor) (xs : List Nat) :=
  xs.foldl (fun m x => (update m x).1) s

theorem cooldown (s : Monitor) (xs : List Nat) (h : xs.length < s.waitBytes) (x : Nat) :
    (update (run s xs) x).2 = false := by
  induction xs generalizing s with
  | nil =>
    have hn : s.waitBytes ≠ 0 := by simp at h; omega
    simp [run,update,hn]
  | cons y ys ih =>
    simp at h
    change (update (run (update s y).1 ys) x).2 = false
    apply ih
    simp only [update]
    split <;> simp_all <;> omega

-- One statistic per expert. Score a byte only after it is decoded.
def bank {ι : Type} (m : ι → Monitor) (xs : List (ι → Nat)) (i : ι) :=
  run (m i) (xs.map fun x => x i)

theorem independent {ι : Type} (m : ι → Monitor) (xs ys : List (ι → Nat)) (i : ι)
    (same : xs.map (fun x => x i) = ys.map (fun x => x i)) :
    bank m xs i = bank m ys i := by simp [bank,same]

theorem causal {ι : Type} (m : ι → Monitor) (xs ys : List (ι → Nat)) (i : ι) :
    bank m (xs ++ ys) i = run (bank m xs i) (ys.map fun x => x i) := by
  simp [bank,run,List.foldl_append]

-- A restart is worthwhile exactly when gross savings pay all incremental costs.
theorem pays (baseline adapted reader flags padding : Nat) :
    adapted + reader + flags + padding < baseline ↔
    reader + flags + padding < baseline - adapted := by omega

-- A small, decodable prefix code. A correct guess costs one zero bit.
-- A miss costs a one followed by seven zeros. The next guess is changed
-- only after a local alarm. Start in a warmed-up region of low losses.
def code (guess bit : Bool) : List Bool :=
  if guess = bit then [false] else true :: List.replicate 7 false

def learn (s : Monitor) (g b : Bool) :=
  let u := update s ((code g b).length*512)
  (u.1, if u.2 then b else g)

def encode (s : Monitor) (g : Bool) : List Bool → List Bool
  | [] => []
  | b::bs =>
    let u := learn s g b
    code g b ++ encode u.1 u.2 bs

def decode (s : Monitor) (g : Bool) : Nat → List Bool → List Bool
  | 0, _ => []
  | _+1, [] => []
  | n+1, miss::xs =>
    let b := if miss then !g else g
    let u := learn s g b
    b :: decode u.1 u.2 n (if miss then xs.drop 7 else xs)

theorem recovery (xs : List Bool) (s : Monitor) (g : Bool) :
    decode s g xs.length (encode s g xs) = xs := by
  induction xs generalizing s g with
  | nil => rfl
  | cons b bs ih =>
    cases g <;> cases b <;> simp [encode,code,decode,List.replicate_succ,ih]

def warm : Monitor := ⟨512,512,0⟩
def shifted := List.replicate 128 true
def fixed (xs : List Bool) := xs.flatMap (code false)
def bytes (bits : List Bool) := (bits.length+7)/8

set_option maxRecDepth 8192
set_option maxHeartbeats 4000000

theorem gain :
    bytes (fixed shifted) = 128 ∧ bytes (encode warm false shifted) = 26 := by decide

theorem netGain (extra : Nat) :
    bytes (encode warm false shifted) + extra < bytes (fixed shifted) ↔ extra < 102 := by
  rw [gain.1, gain.2]
  omega

-- A brief excursion can trigger exactly when it is about to end.
def excursion := List.replicate 11 true ++ List.replicate 117 false
theorem reversal :
    bytes (fixed excursion) = 26 ∧ bytes (encode warm false excursion) = 128 := by decide

-- Two experts on a common clock. A sustained loss jump fires at sample 11,
-- while an isolated miss on that same sample does not.
theorem separate :
    (update (run warm (List.replicate 10 4096)) 4096).2 = true ∧
    (update (run warm (List.replicate 10 512)) 4096).2 = false := by decide

-- Retain the old standalone executable as an offline option. Each argument
-- is a full executable price, so this needs no runtime selector.
theorem fallback (old candidate : Nat) :
    min old candidate ≤ old ∧ (min old candidate < old ↔ candidate < old) := by
  omega

end MinArc.Regional
