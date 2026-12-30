import Std

namespace Relations

-- Every copy comes from a previously decoded position, including a gap.
inductive Edit where | replace | skip | repeatPrev

def pointer (op : Edit) (ref : Nat) : Nat :=
  match op with
  | .replace => ref
  | .skip => ref + 1
  | .repeatPrev => ref - 1

theorem causalEdit (op : Edit) (ref pos : Nat) (h : ref + 1 < pos) :
    pointer op ref < pos := by
  cases op <;> simp [pointer] <;> omega

-- Numeric fields share a bucket. Their actual bytes remain coded.
def field (x : Nat) := if 48 ≤ x ∧ x < 58 then 256 else x

theorem digitTemplate (a b : Nat) (ha : 48 ≤ a ∧ a < 58) (hb : 48 ≤ b ∧ b < 58) :
    field a = field b := by simp [field,ha,hb]

theorem literalTemplate (x : Nat) (h : ¬(48 ≤ x ∧ x < 58)) :
    field x = x := by simp [field,h]

-- Translation by the local reference difference permutes the byte alphabet.
def translate (a b x : UInt8) := x + a - b

theorem undoTranslation (a b x : UInt8) : translate b a (translate a b x) = x := by
  unfold translate
  bv_decide

theorem differences (a b x y : UInt8) : translate a b x - translate a b y = x - y := by
  unfold translate
  bv_decide

def error (guess label : Bool) := guess ^^ label

theorem errorOfError (previous guess label : Bool) :
    error guess (error previous (error previous (error guess label))) = label := by
  cases previous <;> cases guess <;> cases label <;> decide

-- Joint context uses byte class, literal suffix and a difference channel.
def joint (j kind a b : Nat) :=
  kind*256 + (if j ≤ 2 then a else 0) +
    (if j ≤ 4 then 512*((a+256-b)%256) else 0)

theorem jointClass (j kind a b : Nat) (h : 4 < j) : joint j kind a b = kind*256 := by
  simp [joint,show ¬j ≤ 2 by omega,show ¬j ≤ 4 by omega]

theorem jointLiteral (j kind a b : Nat) (hj : j ≤ 2) (ha : a < 256) :
    joint j kind a b % 256 = a := by
  simp only [joint,if_pos hj,if_pos (show j ≤ 4 by omega)]
  omega

-- The variance-scaled correction fits a signed 32-bit product.
theorem productBound (p : Nat) (hp : p ≤ 4095) :
    p * (4095-p) * 128 < 2147483648 := by
  have h := Nat.mul_le_mul hp (show 4095-p ≤ 4095 by omega)
  omega

theorem correction (p magnitude : Nat) (hp : p ≤ 4095) (hz : magnitude ≤ 128) :
    let d := p * (4095-p) * magnitude / 1048576
    d ≤ p ∧ p + d ≤ 4095 := by
  have h := Nat.mul_le_mul_left (p*(4095-p)) hz
  have a := Nat.mul_le_mul_left p (show 4095-p ≤ 4095 by omega)
  have b := Nat.mul_le_mul_right (4095-p) hp
  dsimp
  omega

-- Teacher and relation state stay synchronized under exact interval decoding.
theorem lockstep {S : Type} (step : S → Bool → S) (forecast : S → Nat)
    (s : S) (bits : List Bool) (read : Nat → Bool → Bool)
    (exactBit : ∀ x y, read (forecast x) y = y) :
    bits.foldl (fun x y => step x (read (forecast x) y)) s = bits.foldl step s := by
  simp [exactBit]

end Relations
