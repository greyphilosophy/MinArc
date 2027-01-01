import proofs.ArithmeticHelpers
namespace MinArc.ArithmeticCoder.X86.Linked
open Machine

def unpack (buf : List (BitVec 8)) :=
  (List.range (buf.length*8)).map fun i => (fetch buf i).getD false

theorem block_length (buf : List (BitVec 8)) :
    (buf.flatMap unpackByte).length = buf.length*8 := by
  induction buf with
  | nil => rfl
  | cons b bs ih =>
    rw [List.flatMap_cons,List.length_append,ih,List.length_cons]
    have t : (unpackByte b).length = 8 := by simp [unpackByte]
    omega

theorem unpack_ok (buf : List (BitVec 8)) : unpack buf = buf.flatMap unpackByte := by
  apply List.ext_getElem
  · simp only [unpack,List.length_map,List.length_range,block_length]
  · intro i h k
    simp only [unpack,List.getElem_map,List.getElem_range,fetch_eq,List.getElem?_eq_getElem k,
      Option.getD_some]

private theorem zeros (s : List Bool) (all : s.all (!·) = true) :
    readBitsAux s.length s = 0 := by
  induction s with
  | nil => rfl
  | cons b bs ih =>
    simp at all
    simp [readBitsAux,all.1,ih (by simpa using all.2)]

def terminal (size : Nat) (tail : List Bool) : Bool :=
  let start := check_entry.run {size := size,pos := size*8-tail.length,input := readBitsAux tail.length tail}
  decide (start.pc = check_read.start) && decide ((check_read.run start).pc = check_ret.start)

theorem terminal_ok (size : Nat) (tail : List Bool) (large : 32 < size*8)
    (small : size*8 < W64) (ok : checkEnd tail = true) : terminal size tail = true := by
  have h : 2 ≤ tail.length ∧ tail.length ≤ 9 ∧ tail.all (!·) = true := by
    simpa [checkEnd,and_assoc] using ok
  have a := zeros tail h.2.2
  have q := (check_range size (size*8-tail.length) small (Nat.sub_le _ _)).mpr (by omega)
  have u := congrArg (fun t => t.2.2.1) (check_code size (size*8-tail.length) 0)
  dsimp only at u
  unfold terminal
  rw [a]
  dsimp only
  rw [q,u]
  decide

end MinArc.ArithmeticCoder.X86.Linked
