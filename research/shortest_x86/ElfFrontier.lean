import Std

namespace ElfFrontier

-- A zero-extended little-endian word. Wide headers and a PT_LOAD table
-- can occupy the same bytes. No assumption on section fields or e_ehsize.
abbrev File := Nat → Nat

def le (b : File) (i : Nat) : Nat → Nat
  | 0 => 0
  | n+1 => b i + 256 * le b (i+1) n

structure Live (b : File) (n p : Nat) : Prop where
  range : ∀ i, b i < 256
  pad : ∀ i, n ≤ i → b i = 0
  magic : b 0 = 127 ∧ b 1 = 69 ∧ b 2 = 76 ∧ b 3 = 70 ∧ b 4 = 2 ∧ b 5 = 1
  kind : le b 16 2 = 2 ∨ le b 16 2 = 3
  machine : le b 18 2 = 62
  stride : le b 54 2 = 56
  count : 1 ≤ le b 56 2 ∧ le b 56 2 ≤ 1170
  table : le b 32 8 + 56 * le b 56 2 ≤ n
  record : ∃ j, j < le b 56 2 ∧ p = le b 32 8 + 56 * j
  load : le b p 4 = 1
  executable : le b (p+4) 4 % 2 = 1
  nonempty : 0 < le b (p+32) 8
  stored : le b (p+8) 8 + le b (p+32) 8 ≤ n
  congruent : le b (p+8) 8 % 4096 = le b (p+16) 8 % 4096
  first : le b (p+16) 8 / 4096 ≤ le b 24 8 / 4096
  last : le b 24 8 / 4096 ≤ (le b (p+16) 8 + le b (p+32) 8 - 1) / 4096

-- Slots 10 and 11 overlap e_entry and e_phoff. The common header
-- bytes imply the affine identities below under the 67-byte ceiling.
theorem slot10 (e v : Nat) (a : e % 65536 = 0)
    (b : v = e/65536 + 10*281474976710656)
    (j : v % 4096 = 62) (low : v ≤ e + 4095) (high : e ≤ v + 4161) : False := by
  have k : e / 65536 = 42950328330 := by omega
  omega

theorem slot11 (e v : Nat) (a : e % 16777216 = 0)
    (b : v = e/16777216 + 11*1099511627776)
    (low : v ≤ e + 4095) (high : e ≤ v + 4161) : False := by omega

theorem floorBound {b : File} {n p : Nat} (h : Live b n p) : 68 ≤ n := by
  by_cases short : n ≤ 67
  · exfalso
    obtain ⟨j,hj,hp⟩ := h.record
    have ht := h.table
    have count := h.count
    have one : j = 0 := by omega
    have bound : p ≤ 11 := by omega
    have ph : le b 32 8 = p := by omega
    have load := h.load
    have pos := h.stored
    have sz := h.nonempty
    have mach := h.machine
    have congr := h.congruent
    have f := h.first
    have l := h.last
    have low : le b (p+16) 8 ≤ le b 24 8 + 4095 := by omega
    have high : le b 24 8 ≤ le b (p+16) 8 + 4161 := by omega
    obtain ⟨h0,h1,h2,h3,h4,h5⟩ := h.magic
    have m : b 18 = 62 := by simp [le] at mach; omega
    have compact : le b (p+8) 8 ≤ 66 := by omega
    clear h pos sz f l hp hj ht count one mach
    have narrow : p=0 ∨ p=1 ∨ p=2 ∨ p=3 ∨ p=4 ∨ p=5 ∨ p=6 ∨ p=7 ∨
      p=8 ∨ p=9 ∨ p=10 ∨ p=11 := by omega
    rcases narrow with rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl
    all_goals first
      | solve | simp [le] at load compact; omega
      | skip
    · refine slot10 (le b 24 8) (le b 26 8) ?_ ?_ ?_ low high
      all_goals simp [le] at ph compact congr ⊢; omega
    · refine slot11 (le b 24 8) (le b 27 8) ?_ ?_ low high
      all_goals simp [le] at ph compact ⊢; omega
  · omega

-- Multiplicity of byte fields left after identifying the kind, count and
-- table offset. All other 22-byte projection fields have forced values.
def coefficient (n m : Nat) := 2 * m * (n+1-28*(m+1))

theorem fraction (n m : Nat) (size : n ≤ 572971) (limit : m ≤ 1170) :
    coefficient n m * 2^145 < 2^176 := by
  have h : coefficient n m ≤ 2*1170*572972 :=
    Nat.mul_le_mul (Nat.mul_le_mul_left 2 limit) (by omega)
  omega

end ElfFrontier
