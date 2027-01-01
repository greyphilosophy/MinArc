import proofs.ArithmeticCoder
namespace MinArc.ArithmeticCoder.Machine

def unpackByte (x : BitVec 8) : List Bool :=
  (List.range 8).map fun i => x.getLsbD (7-i)

def pack : List Bool → List (BitVec 8)
  | a::b::c::d::e::f::g::h::xs =>
    BitVec.ofBoolListBE [a,b,c,d,e,f,g,h] :: pack xs
  | _ => []

theorem byte_ok (a b c d e f g h : Bool) :
    unpackByte (BitVec.ofBoolListBE [a,b,c,d,e,f,g,h]) = [a,b,c,d,e,f,g,h] := by
  unfold unpackByte
  rw [show List.range 8 = [0,1,2,3,4,5,6,7] by decide]
  simp [BitVec.getLsbD_ofBoolListBE, List.getD]

theorem unpack_pack (bs : List Bool) (h : bs.length % 8 = 0) :
    (pack bs).flatMap unpackByte = bs := by
  induction bs using pack.induct with
  | case1 a b c d e f g k xs ih =>
    simp only [List.length_cons] at h
    simp [pack, byte_ok, ih (by omega)]
  | case2 xs hn =>
    match xs with
    | [] => rfl
    | _::_::_::_::_::_::_::_::_ => exact False.elim (hn _ _ _ _ _ _ _ _ _ rfl)
    | [_] | [_,_] | [_,_,_] | [_,_,_,_] | [_,_,_,_,_] | [_,_,_,_,_,_] | [_,_,_,_,_,_,_] =>
      simp at h

def bytes (bs : List Bool) := pack (padToByte bs)

theorem bytes_ok (bs : List Bool) :
    (bytes bs).flatMap unpackByte = padToByte bs :=
  unpack_pack _ (padToByte_length_mod8 _)


def getBit (buf : List (BitVec 8)) (pos : Nat) :=
  (buf[pos / 8]?).map fun x => x.getLsbD (7 - pos % 8)

theorem getBit_ok (buf : List (BitVec 8)) (pos : Nat) :
    getBit buf pos = (buf.flatMap unpackByte)[pos]? := by
  induction buf generalizing pos with
  | nil => simp [getBit]
  | cons x xs ih =>
    rw [List.flatMap_cons]
    have len : (unpackByte x).length = 8 := by simp [unpackByte]
    by_cases h : pos < 8
    · rw [List.getElem?_append_left (by omega)]
      simp [getBit, Nat.div_eq_of_lt h, Nat.mod_eq_of_lt h, unpackByte,
        List.getElem?_eq_getElem, h]
    · rw [List.getElem?_append_right (by omega), len, ← ih]
      unfold getBit
      rw [show pos / 8 = (pos - 8)/8 + 1 by omega, List.getElem?_cons_succ,
        show pos % 8 = (pos - 8) % 8 by omega]

theorem fetch_written (bs : List Bool) (i : Nat) (h : i < bs.length) :
    getBit (bytes bs) i = bs[i]? := by
  rw [getBit_ok, bytes_ok]
  obtain ⟨_,_,e⟩ := padToByte_append_zeros bs
  rw [e,List.getElem?_append_left h]

end MinArc.ArithmeticCoder.Machine
