import proofs.ImageRefinement

/-! Local invariants for the new General image modes. Input bytes, the native
    entropy coder, the parser and measured candidate lengths remain external. -/
namespace ColorChannels
open ImageModels

-- Mode 37 and 38 use ImageModels.green_exact. The other anchors use
-- a chain of two centered differences. Swapping the endpoints gives
-- the other chain, so the same result applies in either channel order.
def chain (a b c : Int) := (a,(b-a+128)%256,(c-b+128)%256)
def undoChain (s : Int × Int × Int) :=
  let middle := (s.1+s.2.1-128)%256
  (s.1,middle,(middle+s.2.2-128)%256)

theorem chain_exact (a b c : Int) (hb : 0 ≤ b ∧ b < 256) (hc : 0 ≤ c ∧ c < 256) :
    undoChain (chain a b c) = (a,b,c) := by
  simp only [undoChain,chain,Prod.mk.injEq]
  have mid : (a+(b-a+128)%256-128)%256 = b := by omega
  rw [mid]
  exact ⟨trivial,rfl,by omega⟩

-- A prior plane's right or lower neighbor may appear later in raster order.
-- It has still been visited when this plane starts.
theorem previous_plane (plane i j size : Nat) (pj : j < size) :
    plane*size+j < (plane+1)*size+i := by
  rw [Nat.add_mul,Nat.one_mul]
  omega

-- One Cb and one Cr block per MCU in matching scan order.
theorem prior_chroma (mcu luma : Nat) :
    mcu*(luma+2)+luma < mcu*(luma+2)+luma+1 := by omega

theorem aligned_index (x y stride rows : Nat) (hx : x < stride) (hy : y < rows) :
    y*stride+x < rows*stride := by
  have h := Nat.mul_le_mul_right stride hy
  rw [Nat.succ_mul] at h
  omega

-- Decode tables use the same deterministic swaps as the encoder. Even
-- swapping two indices with identical RGB values preserves all identities.
theorem swap_ids (before gap tail : List Nat) (a b : Nat) :
    (before ++ a :: (gap ++ b :: tail)).Perm (before ++ b :: (gap ++ a :: tail)) := by
  apply List.Perm.append_left
  exact (List.Perm.cons a List.perm_middle).trans
    ((List.Perm.swap b a _).trans (List.Perm.cons b List.perm_middle.symm))

theorem palette_read (ids : List Nat) (h : ids.Perm (List.range 256))
    (i : Nat) (bound : i < 256) :
    ids[ImageRefinement.rank i ids]? = some i :=
  ImageRefinement.lookup i ids (h.mem_iff.mpr (List.mem_range.mpr bound))

-- Only the 14 horizontal/vertical non-DC coefficients get the extra bank.
def axial (k : Nat) := ((0x81830c66e >>> k) &&& 1) == 1

theorem axes : (List.range 64).filter axial =
    [1,2,3,5,6,9,10,14,15,20,21,27,28,35] := by decide

theorem bank_bounds (channel band j : Nat) (hc : channel < 3) (hb : band < 8) :
    let base := 128 + (channel*8+band)*4+min j 3
    base < 256 ∧ 256 ≤ base+128 ∧ base+128 < 512 := by
  dsimp
  omega

end ColorChannels

-- Recorded color offers
namespace ColorChannels
open ImageModels
set_option maxRecDepth 20000
set_option maxHeartbeats 6000000

def imageRows : List Price := [
  ⟨63012, [63007, 63106], 63007⟩, -- 1593K3B.jpg
  ⟨16362, [15881, 15638, 15654], 15638⟩, -- beamer2thesis.jpg
  ⟨18798, [], 18798⟩, -- chart.bmp
  ⟨3328, [], 3328⟩, -- chart1.bmp
  ⟨168496, [167947, 168140, 168167], 167947⟩, -- china.jpg
  ⟨19279, [19226, 19754, 19716], 19226⟩, -- d12.jpg
  ⟨116090, [115830, 115895, 115906], 115830⟩, -- flower.jpg
  ⟨52914, [52759, 52716, 52730], 52716⟩, -- grace_hopper.jpg
  ⟨53213, [], 53213⟩, -- impexp.bmp
  ⟨5014, [], 5014⟩, -- logo1.bmp
  ⟨210468, [210364, 209915, 209901], 209901⟩, -- logopolito.jpg
  ⟨64150, [], 64150⟩, -- nut.bmp
  ⟨348, [], 348⟩, -- padded.bmp
  ⟨7147, [7056], 7056⟩, -- palette.bmp
  ⟨108658, [107266, 106638, 106523], 106523⟩, -- salome_interface04.jpg
  ⟨3358, [], 3358⟩, -- slide.bmp
  ⟨79976, [79367, 79718, 79169, 79271], 79169⟩, -- texture.bmp
  ⟨18823, [18816, 18819, 18826], 18816⟩, -- texture.jpg
  ⟨22882, [22517, 22525, 22576, 22608], 22517⟩, -- texture1.bmp
  ⟨3824, [3806, 3799, 3802], 3799⟩, -- texture1.jpg
  ⟨4183, [4109, 4091, 4097], 4091⟩, -- texture2.jpg
  ⟨12999, [12747, 12794, 12716, 12770], 12716⟩, -- texture3.bmp
  ⟨2878, [2876, 2876, 2878], 2876⟩, -- texture3.jpg
  ⟨17985, [17834, 17825, 18000, 17727], 17727⟩, -- tiny.bmp
  ⟨153679, [153607, 153412], 153412⟩] -- xfce-blue.jpg

theorem valid : imageRows.all certified = true := by decide
theorem total : selectedTotal imageRows = 1221176 := by decide
theorem minimum : Feasible imageRows 1221176 ∧
    ∀ n, Feasible imageRows n → 1221176 ≤ n := by
  rw [← total]
  exact portfolio _ valid

end ColorChannels
