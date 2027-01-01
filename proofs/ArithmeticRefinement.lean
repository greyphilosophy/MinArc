import proofs.ArithmeticMachine
import proofs.ArithmeticBits
namespace MinArc.ArithmeticCoder.Machine

def shift (x b : Nat) := (x*2+b) % W32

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

def loopEnc (lo hi pending : Nat) (emitted : List Bool) : Nat → Nat × Nat × Nat × List Bool
  | 0 => (lo, hi, pending, emitted)
  | fuel + 1 =>
    match branch lo hi with
    | .e1 => loopEnc (shift lo 0) (shift hi 1) 0 (emitted ++ emit false pending) fuel
    | .e2 => loopEnc (shift lo 0) (shift hi 1) 0 (emitted ++ emit true pending) fuel
    | .e3 => loopEnc (shift (lo ^^^ QUARTER) 0) (shift (hi ^^^ QUARTER) 1) (pending + 1) emitted fuel
    | .stop => (lo, hi, pending, emitted)

theorem loopEnc_ok (fuel l h z : Nat) (bs : List Bool) (le : l ≤ h) (w : h < W32) :
    loopEnc l h z bs fuel = renormEnc l h z bs fuel := by
  induction fuel generalizing l h z bs with
  | zero => rfl
  | succ fuel ih =>
    rw [loopEnc, renormEnc, branch_ok le w]
    cases c : classify l h with
    | stop => rfl
    | e1 =>
      have v := renormPair_valid_and_doubles le w (by rw [c]; intro u; contradiction)
      simp only [renormPair, c] at v
      obtain ⟨L,H⟩ := shifts1 le w c
      simp only [shift, Nat.add_zero, L, H]
      exact ih _ _ _ _ v.1 v.2.1
    | e2 =>
      have v := renormPair_valid_and_doubles le w (by rw [c]; intro u; contradiction)
      simp only [renormPair, c] at v
      obtain ⟨L,H⟩ := shifts2 le w c
      simp only [shift, Nat.add_zero, L, H]
      exact ih _ _ _ _ v.1 v.2.1
    | e3 =>
      have v := renormPair_valid_and_doubles le w (by rw [c]; intro u; contradiction)
      simp only [renormPair, c] at v
      obtain ⟨L,H⟩ := shifts3 le w c
      simp only [shift, Nat.add_zero, L, H]
      exact ih _ _ _ _ v.1 v.2.1
def loopDec (lo hi x : Nat) (rest : List Bool) : Nat → DecState
  | 0 => ⟨lo, hi, x, rest⟩
  | fuel + 1 =>
    match branch lo hi with
    | .stop => ⟨lo, hi, x, rest⟩
    | .e1 =>
      let (b, rest') := nextBit rest
      loopDec (shift lo 0) (shift hi 1) ((x * 2 + b.toNat) % W32) rest' fuel
    | .e2 =>
      let (b, rest') := nextBit rest
      loopDec (shift lo 0) (shift hi 1)
        ((x * 2 + b.toNat) % W32) rest' fuel
    | .e3 =>
      let (b, rest') := nextBit rest
      loopDec (((lo ^^^ QUARTER) * 2) % W32) (((hi ^^^ QUARTER) * 2 + 1) % W32)
        (((x ^^^ QUARTER) * 2 + b.toNat) % W32) rest' fuel

theorem loopDec_ok (fuel l h z : Nat) (bs : List Bool) (le : l ≤ h) (w : h < W32) :
    loopDec l h z bs fuel = renormDec l h z bs fuel := by
  induction fuel generalizing l h z bs with
  | zero => rfl
  | succ fuel ih =>
    rw [loopDec, renormDec, branch_ok le w]
    cases c : classify l h with
    | stop => rfl
    | e1 =>
      have v := renormPair_valid_and_doubles le w (by rw [c]; intro u; contradiction)
      simp only [renormPair, c] at v
      obtain ⟨L,H⟩ := shifts1 le w c
      have Lm := Nat.mod_eq_of_lt (Nat.lt_of_le_of_lt v.1 v.2.1)
      have Hm := Nat.mod_eq_of_lt v.2.1
      simp only [shift, Nat.add_zero, L, H, Lm, Hm]
      exact ih _ _ _ _ v.1 v.2.1
    | e2 =>
      have v := renormPair_valid_and_doubles le w (by rw [c]; intro u; contradiction)
      simp only [renormPair, c] at v
      obtain ⟨L,H⟩ := shifts2 le w c
      have Lm := Nat.mod_eq_of_lt (Nat.lt_of_le_of_lt v.1 v.2.1)
      have Hm := Nat.mod_eq_of_lt v.2.1
      simp only [shift, Nat.add_zero, L, H, Lm, Hm]
      exact ih _ _ _ _ v.1 v.2.1
    | e3 =>
      have v := renormPair_valid_and_doubles le w (by rw [c]; intro u; contradiction)
      simp only [renormPair, c] at v
      obtain ⟨L,H⟩ := shifts3 le w c
      simp only [shift, Nat.add_zero, L, H]
      exact ih _ _ _ _ v.1 v.2.1

theorem endpoints (n l h x : Nat) (bs : List Bool) (z : Nat) (out : List Bool) :
    let d := loopDec l h x bs n
    let e := loopEnc l h z out n
    d.lo = e.1 ∧ d.hi = e.2.1 := by
  induction n generalizing l h x bs z out with
  | zero => exact ⟨rfl,rfl⟩
  | succ n ih =>
    simp only [loopDec, loopEnc]
    cases branch l h <;> first | exact ⟨rfl,rfl⟩ | exact ih _ _ _ _ _ _

def cut (l h p : Nat) (b : Bool) :=
  let m := (splitWord l h p).toNat
  if b then (m,h) else (l,m-1)

def write (e : EncState) (p : Nat) (b : Bool) : EncState :=
  if p = 0 ∨ p = QUARTER then e else
  let x := cut e.lo e.hi p b
  let r := loopEnc x.1 x.2 e.pending e.emitted 32
  ⟨r.1,r.2.1,r.2.2.1,r.2.2.2⟩

def read (d : DecState) (p : Nat) : Bool × DecState :=
  if p = 0 then (false,d) else if p = QUARTER then (true,d) else
  let b := decide ((splitWord d.lo d.hi p).toNat ≤ d.x)
  let x := cut d.lo d.hi p b
  (b,loopDec x.1 x.2 d.x d.rest 32)

theorem write_ok (e : EncState) (p : Nat) (b : Bool) (i : Inv e.lo e.hi) (hp : p ≤ QUARTER) :
    write e p b = encStep e p b := by
  unfold write encStep
  split
  · rfl
  have a : 1 ≤ p := by omega
  have u : p < QUARTER := by omega
  have v := narrow_valid i a u b
  have eq : cut e.lo e.hi p b = narrow e.lo e.hi p b := by simp [cut,narrow,split_ok i a u]
  simp only [eq, loopEnc_ok 32 (narrow e.lo e.hi p b).1 (narrow e.lo e.hi p b).2 e.pending e.emitted v.1 v.2]

theorem read_ok (d : DecState) (p : Nat) (i : Inv d.lo d.hi) (hp : p ≤ QUARTER) :
    read d p = decStep d p ∧ Inv (read d p).2.lo (read d p).2.hi := by
  unfold read decStep
  split
  · exact ⟨rfl,i⟩
  split
  · exact ⟨rfl,i⟩
  have a : 1 ≤ p := by omega
  have u : p < QUARTER := by omega
  let b := decide (mid d.lo d.hi p ≤ d.x)
  let x := narrow d.lo d.hi p b
  have v := narrow_valid i a u b
  have eq : cut d.lo d.hi p b = x := by simp [cut,x,narrow,split_ok i a u]
  simp only [split_ok i a u]
  change (b,loopDec (cut d.lo d.hi p b).1 (cut d.lo d.hi p b).2 d.x d.rest 32) = _ ∧ _
  rw [eq]
  constructor
  · rw [loopDec_ok 32 x.1 x.2 d.x d.rest v.1 v.2]
  · have t := endpoints 32 x.1 x.2 d.x d.rest 0 []
    change Inv (loopDec x.1 x.2 d.x d.rest 32).lo (loopDec x.1 x.2 d.x d.rest 32).hi
    rw [t.1,t.2,loopEnc_ok 32 x.1 x.2 0 [] v.1 v.2]
    exact renormEnc_32_inv _ _ _ _ v.1 v.2

end MinArc.ArithmeticCoder.Machine
