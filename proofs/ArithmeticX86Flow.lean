import proofs.ArithmeticX86
namespace MinArc.ArithmeticCoder.X86
open Machine

private theorem shifts1 {l h : Nat} (le : l ≤ h) (w : h < W32) (c : classify l h = .e1) :
    (l*2)%W32 = l*2 ∧ (h*2+1)%W32 = h*2+1 := by
      have bounds := c
      unfold classify HALF QUARTER THREE_Q at bounds
      have hw := w
      unfold W32 at hw
      have hh : h < 2147483648 := by (repeat' split at bounds) <;> first | omega | cases bounds
      have L : (l*2+0) % W32 = (l - 0)*2+0 := by
        unfold W32 ; omega
      have H : (h*2+1) % W32 = (h - 0)*2+1 := by
        unfold W32 ; omega
      simp only [Nat.add_zero, Nat.sub_zero] at L H
      exact ⟨L,H⟩

private theorem lower (l h a b c : Nat)
    (t : (if h < a then RenormKind.e1 else if a ≤ l then .e2 else
      if b ≤ l ∧ h < c then .e3 else .stop) = .e2) : a ≤ l := by
  (repeat' split at t) <;> first | assumption | contradiction

private theorem middle (l h a b c : Nat)
    (t : (if h < a then RenormKind.e1 else if a ≤ l then .e2 else
      if b ≤ l ∧ h < c then .e3 else .stop) = .e3) : b ≤ l ∧ h < c := by
  (repeat' split at t) <;> first | assumption | contradiction

private theorem shifts2 {l h : Nat} (le : l ≤ h) (w : h < W32) (c : classify l h = .e2) :
    (l*2)%W32 = (l-HALF)*2 ∧ (h*2+1)%W32 = (h-HALF)*2+1 := by
      have ll := lower l h HALF QUARTER THREE_Q c
      clear c
      unfold HALF at ll
      unfold W32 at w
      have L : (l*2) % W32 = (l - HALF)*2 := by
        unfold W32 HALF; omega
      have H : (h*2+1) % W32 = (h - HALF)*2+1 := by
        unfold W32 HALF; omega
      exact ⟨L,H⟩

private theorem stripZero (a b m : Nat) (t : (a+0)%m = b+0) : a%m=b := by simpa using t

private theorem shifts3 {l h : Nat} (le : l ≤ h) (_w : h < W32) (c : classify l h = .e3) :
    ((l ^^^ QUARTER)*2)%W32 = (l-QUARTER)*2 ∧ ((h ^^^ QUARTER)*2+1)%W32 = (h-QUARTER)*2+1 := by
      obtain ⟨ll,hh⟩ := middle l h HALF QUARTER THREE_Q c
      have L := e3_xor_eq l 0 ll (Nat.lt_of_le_of_lt le hh) (by decide)
      have H := e3_xor_eq h 1 (Nat.le_trans ll le) hh (by decide)
      exact ⟨stripZero ((l ^^^ QUARTER)*2) ((l-QUARTER)*2) W32 L,H⟩

/-- The observation at a loop head is the live EAX/EDX pair, the pending
    count or code register and the abstract bit I/O trace. -/
def traceEnc (lo hi pending : Nat) (emitted : List Bool) : Nat → Nat × Nat × Nat × List Bool
  | 0 => (lo, hi, pending, emitted)
  | fuel + 1 =>
    match jsBranch lo hi with
    | .e1 => traceEnc (shift lo 0) (shift hi 1) 0 (emitted ++ emit false pending) fuel
    | .e2 => traceEnc (shift lo 0) (shift hi 1) 0 (emitted ++ emit true pending) fuel
    | .e3 => traceEnc (shift (lo ^^^ QUARTER) 0) (shift (hi ^^^ QUARTER) 1) (pending + 1) emitted fuel
    | .stop => (lo, hi, pending, emitted)


theorem traceEnc_eq (fuel l h z : Nat) (bs : List Bool) (le : l ≤ h) (w : h < W32) :
    traceEnc l h z bs fuel = loopEnc l h z bs fuel := by
  induction fuel generalizing l h z bs with
  | zero => rfl
  | succ fuel ih =>
    rw [traceEnc,loopEnc,js_ok le w,branch_ok le w]
    cases c : classify l h with
    | stop => rfl
    | e1 =>
      have v := renormPair_valid_and_doubles le w (by rw [c]; intro u; contradiction)
      simp only [renormPair,c] at v
      obtain ⟨L,H⟩ := shifts1 le w c
      simp only [shift,Nat.add_zero,L,H]
      exact ih _ _ _ _ v.1 v.2.1
    | e2 =>
      have v := renormPair_valid_and_doubles le w (by rw [c]; intro u; contradiction)
      simp only [renormPair,c] at v
      obtain ⟨L,H⟩ := shifts2 le w c
      simp only [shift,Nat.add_zero,L,H]
      exact ih _ _ _ _ v.1 v.2.1
    | e3 =>
      have v := renormPair_valid_and_doubles le w (by rw [c]; intro u; contradiction)
      simp only [renormPair,c] at v
      obtain ⟨L,H⟩ := shifts3 le w c
      simp only [shift,Nat.add_zero,L,H]
      exact ih _ _ _ _ v.1 v.2.1
def traceDec (lo hi x : Nat) (rest : List Bool) : Nat → DecState
  | 0 => ⟨lo, hi, x, rest⟩
  | fuel + 1 =>
    match jsBranch lo hi with
    | .stop => ⟨lo, hi, x, rest⟩
    | .e1 =>
      let (b, rest') := nextBit rest
      traceDec (shift lo 0) (shift hi 1) ((x * 2 + b.toNat) % W32) rest' fuel
    | .e2 =>
      let (b, rest') := nextBit rest
      traceDec (shift lo 0) (shift hi 1)
        ((x * 2 + b.toNat) % W32) rest' fuel
    | .e3 =>
      let (b, rest') := nextBit rest
      traceDec (((lo ^^^ QUARTER) * 2) % W32) (((hi ^^^ QUARTER) * 2 + 1) % W32)
        (((x ^^^ QUARTER) * 2 + b.toNat) % W32) rest' fuel


theorem traceDec_eq (fuel l h z : Nat) (bs : List Bool) (le : l ≤ h) (w : h < W32) :
    traceDec l h z bs fuel = loopDec l h z bs fuel := by
  induction fuel generalizing l h z bs with
  | zero => rfl
  | succ fuel ih =>
    rw [traceDec,loopDec,js_ok le w,branch_ok le w]
    cases c : classify l h with
    | stop => rfl
    | e1 =>
      have v := renormPair_valid_and_doubles le w (by rw [c]; intro u; contradiction)
      simp only [renormPair,c] at v
      obtain ⟨L,H⟩ := shifts1 le w c
      simp only [shift,Nat.add_zero,L,H]
      exact ih _ _ _ _ v.1 v.2.1
    | e2 =>
      have v := renormPair_valid_and_doubles le w (by rw [c]; intro u; contradiction)
      simp only [renormPair,c] at v
      obtain ⟨L,H⟩ := shifts2 le w c
      simp only [shift,Nat.add_zero,L,H]
      exact ih _ _ _ _ v.1 v.2.1
    | e3 =>
      have v := renormPair_valid_and_doubles le w (by rw [c]; intro u; contradiction)
      simp only [renormPair,c] at v
      obtain ⟨L,H⟩ := shifts3 le w c
      simp only [shift,Nat.add_zero,L,H]
      exact ih _ _ _ _ v.1 v.2.1

def enc (e : EncState) (p : Nat) (b : Bool) : EncState :=
  if p &&& 0xbfffffff = 0 then e else
  let t := storeCut e.lo e.hi (rcx e.lo e.hi p) b
  let r := traceEnc t.1 t.2 e.pending e.emitted 32
  ⟨r.1,r.2.1,r.2.2.1,r.2.2.2⟩

def dec (d : DecState) (p : Nat) : Bool × DecState :=
  if p &&& 0xbfffffff = 0 then (decide (p = QUARTER),d) else
  let m := rcx d.lo d.hi p
  let b := decide (m ≤ d.x)
  let t := storeCut d.lo d.hi m b
  (b,traceDec t.1 t.2 d.x d.rest 32)

theorem enc_eq (e : EncState) (p : Nat) (b : Bool) (i : Inv e.lo e.hi) (hp : p ≤ QUARTER) :
    enc e p b = encStep e p b := by
  unfold enc encStep
  simp only [bypass hp]
  split
  · rfl
  have a : 1 ≤ p := by omega
  have u : p < QUARTER := by omega
  have v := narrow_valid i a u b
  let t := narrow e.lo e.hi p b
  have eq := (traceEnc_eq 32 t.1 t.2 e.pending e.emitted v.1 v.2).trans
    (loopEnc_ok 32 t.1 t.2 e.pending e.emitted v.1 v.2)
  unfold t at eq
  simp only [store_ok i a u,eq]

theorem dec_eq (d : DecState) (p : Nat) (i : Inv d.lo d.hi) (hp : p ≤ QUARTER) :
    dec d p = decStep d p := by
  unfold dec decStep
  simp only [bypass hp]
  by_cases z : p = 0
  · subst p; simp [QUARTER]
  by_cases q : p = QUARTER
  · simp [q,QUARTER]
  have a : 1 ≤ p := by omega
  have u : p < QUARTER := by omega
  let b := decide (mid d.lo d.hi p ≤ d.x)
  let t := narrow d.lo d.hi p b
  have v := narrow_valid i a u b
  have eq := (traceDec_eq 32 t.1 t.2 d.x d.rest v.1 v.2).trans
    (loopDec_ok 32 t.1 t.2 d.x d.rest v.1 v.2)
  simp only [z,q,or_self,if_false]
  have bit : decide (rcx d.lo d.hi p ≤ d.x) = b := by rw [rcx_ok i a u]
  unfold t at eq
  simp only [bit,store_ok i a u,eq]
  <;> rfl


private theorem stop_inv {l h : Nat} (i : Inv l h) : jsBranch l h = .stop := by
  have v := Nat.le_trans (Nat.le_of_lt i.1) i.2.1
  have u := i.2.2.1
  exact (js_ok v u).trans ((branch_ok v u).trans ((classify_stop_iff_inv u).mpr i))

/-- Fuel exhaustion at the 32nd back edge always reaches the return branch.
    The decoder has the same endpoints irrespective of the code register. -/
theorem exit_at_bound (l h z x : Nat) (out bs : List Bool) (le : l ≤ h) (w : h < W32) :
    let e := traceEnc l h z out 32
    let d := traceDec l h x bs 32
    jsBranch e.1 e.2.1 = .stop ∧ jsBranch d.lo d.hi = .stop := by
  simp only [traceEnc_eq 32 l h z out le w,traceDec_eq 32 l h x bs le w]
  have j := endpoints 32 l h x bs z out
  rw [j.1,j.2,loopEnc_ok 32 l h z out le w]
  have i := renormEnc_32_inv l h z out le w
  generalize renormEnc l h z out 32 = r at i ⊢
  obtain ⟨a,b,c,d⟩ := r
  exact ⟨stop_inv i,stop_inv i⟩

def encode (e : EncState) : List (Nat × Bool) → EncState
  | [] => e
  | (p,b)::xs => encode (enc e p b) xs

def decode (d : DecState) : List Nat → List Bool × DecState
  | [] => ([],d)
  | p::ps =>
    let r := dec d p
    let t := decode r.2 ps
    (r.1::t.1,t.2)

theorem encode_eq (xs : List (Nat × Bool)) (e : EncState) (i : Inv e.lo e.hi)
    (v : ∀ a ∈ xs, ValidPair a) : encode e xs = send e xs := by
  induction xs generalizing e with
  | nil => rfl
  | cons a xs ih =>
    obtain ⟨p,b⟩ := a
    have hp := (v (p,b) (by simp)).1
    rw [encode,send,enc_eq e p b i hp,write_ok e p b i hp]
    exact ih _ (encStep_preserves_inv e p b i hp) (fun a h => v a (by simp [h]))

theorem decode_eq (ps : List Nat) (d : DecState) (i : Inv d.lo d.hi)
    (v : ∀ p ∈ ps, p ≤ QUARTER) : decode d ps = receive d ps := by
  induction ps generalizing d with
  | nil => rfl
  | cons p ps ih =>
    have hp := v p (by simp)
    obtain ⟨eq,j⟩ := read_ok d p i hp
    have same := (dec_eq d p i hp).trans eq.symm
    have r := ih _ j (fun a h => v a (by simp [h]))
    simp only [decode,receive,same,r]

theorem projected_roundtrip (xs : List (Nat × Bool)) (v : ∀ a ∈ xs, ValidPair a) :
    let data := closeBytes (encode EncState.init xs)
    let d := DecState.init (data.flatMap unpackByte)
    let r := decode d (xs.map Prod.fst)
    data = wire xs ∧ r.1 = xs.map Prod.snd ∧ checkEnd r.2.rest = true := by
  have hp : ∀ p ∈ xs.map Prod.fst, p ≤ QUARTER := by
    intro p h
    obtain ⟨a,ha,rfl⟩ := List.mem_map.mp h
    exact (v a ha).1
  simp only [encode_eq xs EncState.init inv_init v,close_ok xs v]
  rw [decode_eq _ _ inv_init hp]
  obtain ⟨bs,a,b,c⟩ := packed_roundtrip xs v
  exact ⟨trivial,bs,by simp only [checkEnd,decide_eq_true a,decide_eq_true b,c,Bool.and_self]⟩

end MinArc.ArithmeticCoder.X86
