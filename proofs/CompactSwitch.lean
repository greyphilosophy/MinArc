import proofs.Switch

namespace MinArc.CompactSwitch
open Switch

-- Each guidance action is two bits for one 8 KiB region.
def guide (n : Nat) := (n + 32767) / 32768

theorem guideSize (n : Nat) :
    (2 * ((n + 8191) / 8192) + 7) / 8 = guide n := by
  unfold guide
  omega

-- Parse the retained fields without consuming the first arithmetic byte.
def unpack (n : Nat) (xs : List UInt8) :=
  (xs.take 10, (xs.drop 10).take (guide n), (xs.drop 10).drop (guide n))

theorem unpackExact (n : Nat) (fit actions : List UInt8) (grid : UInt8)
    (tail : List UInt8) (hf : fit.length = 10) (ha : actions.length = guide n) :
    unpack n (fit ++ (actions ++ grid :: tail)) = (fit, actions, grid :: tail) := by
  unfold unpack
  rw [← hf, ← ha]
  simp

-- Removing the fixed fields preserves every decoder input. The CRC belongs
-- to the old envelope and is not reconstructed by the freestanding reader.
theorem projection (n : Nat) (head fit actions : List UInt8) (grid : UInt8)
    (tail : List UInt8) (hh : head.length = 14) (hf : fit.length = 10)
    (ha : actions.length = guide n) :
    let native := head ++ (fit ++ (4 :: (actions ++ (31 :: grid :: tail))))
    let tiny := (native.drop 14).take 10 ++
      ((native.drop 25).take (guide n) ++ native.drop (26 + guide n))
    unpack n tiny = (fit, actions, grid :: tail) := by
  have cut : 25 = head.length + (fit.length + 1) := by omega
  have last : 26 + guide n = head.length + (fit.length + (1 + (actions.length + 1))) := by omega
  dsimp only
  rw [cut, last, ← hh, ← hf, ← ha]
  simp only [← List.drop_drop, List.drop_left, List.take_left, List.drop_succ_cons, List.drop_zero]
  apply unpackExact <;> assumption

-- The ten fitted bytes, guidance and grid ID precede the coded stream.
-- File size includes the entire linked image outside those embedded bytes.
def price (reader n bits : Nat) := reader + packet (11 + guide n) bits

theorem savings (old new n bits : Nat) :
    old + packet (27 + guide n) bits + new =
    price new n bits + old + 16 := by
  unfold price packet
  omega

-- After reading a selector the decoder loads 32 bits, consumes the
-- renormalizations, then returns 30 bits of lookahead. It lands exactly
-- at the next selector, including both interval closing bits.
theorem cursor (start : Nat) (p : State) (r : Row) (j : Idx) :
    start + (selector p j).length + 32 + r j - 30 = start + edge p r j := by
  rw [selectorSize]
  unfold edge
  omega

theorem imageOptimal (reader n : Nat) (rs : List Row) :
    Path rs none (best rs none) ∧
    ∀ bits, Path rs none bits → price reader n (best rs none) ≤ price reader n bits := by
  refine ⟨(optimal rs none).1, ?_⟩
  intro bits path
  exact Nat.add_le_add_left (packetOptimal _ rs bits path) _

-- The shared image contains the grid ID as one byte for every grid.
theorem acrossGrids (reader n : Nat) (chosen : List Row) (grids : List (List Row))
    (member : chosen ∈ grids)
    (smallest : ∀ rs ∈ grids, packet (27 + guide n) (best chosen none) ≤
      packet (27 + guide n) (best rs none)) :
    (∃ rs ∈ grids, Path rs none (best chosen none)) ∧
    ∀ rs ∈ grids, ∀ bits, Path rs none bits →
      price reader n (best chosen none) ≤ price reader n bits := by
  refine ⟨⟨chosen, member, (optimal chosen none).1⟩, ?_⟩
  intro rs h bits path
  have bound := Nat.le_trans (smallest rs h) (packetOptimal _ rs bits path)
  unfold price packet
  unfold packet at bound
  omega

theorem breakEven (previous reader n bits : Nat) :
    price reader n bits < previous ↔ reader < previous - packet (11 + guide n) bits := by
  unfold price
  omega

end MinArc.CompactSwitch
