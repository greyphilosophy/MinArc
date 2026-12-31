import Std

namespace Regions

-- Numerical words. On the admitted grid the magnitude is a signed rank.
-- Map each exponent to its 24-bit significand. A zero is represented separately.
def fields (x : Nat) : Nat × Nat :=
  if x = 0 then (0,0) else
  if x < 4 then (63,x*4194304) else
  if x < 64 then (64,x*262144) else
  if x < 1024 then (65,x*16384) else
  if x < 16384 then (66,x*1024) else
  if x < 77824 then (67,(x-12288)*256) else
  if x < 139264 then (68,(x-73728)*256) else (69,(x-135168)*256)

def rank (w : Nat × Nat) : Nat :=
  if w.1 = 63 then w.2 / 4194304 else
  if w.1 = 64 then w.2 / 262144 else
  if w.1 = 65 then w.2 / 16384 else
  if w.1 = 66 then w.2 / 1024 else
  if w.1 = 67 then w.2 / 256 + 12288 else
  if w.1 = 68 then w.2 / 256 + 73728 else
  if w.1 = 69 then w.2 / 256 + 135168 else 0

theorem sampleRank (x : Nat) : rank (fields x) = x := by
  unfold fields
  (repeat' split) <;> simp [rank] <;> omega

theorem sampleBits (x : Nat) (h : x < 200704) : (fields x).2 < 16777216 := by
  unfold fields
  (repeat' split) <;> simp only <;> omega

def physical (x : Nat) :=
  if x < 16384 then x else if x < 77824 then (x-12288)*4 else
  if x < 139264 then (x-73728)*64 else (x-135168)*1024

def quantize (x : Nat) :=
  if x < 16384 then x else if x < 262144 then x/4+12288 else
  if x < 4194304 then x/64+73728 else x/1024+135168

theorem grid (x : Nat) : quantize (physical x) = x := by
  unfold physical
  (repeat' split) <;> unfold quantize <;> (repeat' split) <;> omega

theorem headerDelta (previous value : BitVec 32) :
    previous ^^^ (previous ^^^ value) = value := by bv_decide

-- Eight complete groups and the final partial record.
theorem records : (8*(1394+1394+320)+736)*4 = 102400 := by decide

-- Any deterministic predictor may be updated using the recovered sample.
def zig (x : Int) : Nat := if x < 0 then (-2*x-1).toNat else (2*x).toNat
def unzig (z : Nat) : Int := if z%2=0 then (z/2 : Nat) else -((z/2 : Nat) : Int)-1

theorem residual (x p : Int) : p + unzig (zig (x-p)) = x := by
  unfold zig
  split <;> unfold unzig <;> split <;> omega

theorem adaptive {S : Type} (forecast : S → Int) (learn : S → Int → S) (s : S) (x : Int) :
    let p := forecast s
    let restored := p + unzig (zig (x-p))
    restored = x ∧ learn s restored = learn s x := by
  simp [residual]

-- Raster contexts. The 16-bit window ends just before i-lag. The upper
-- and second rows include eight bits to the right of the target column.
theorem spatial (i lag k : Nat) (h : lag + 16 ≤ i) (hk : k < 16) :
    i-lag-16+k < i := by omega

theorem rowOffsets : 0 < 8*216-8 ∧ 8*216-8 < 2*8*216-8 := by decide

-- The other entropy choice uses a 32-bit inclusive interval. The
-- renormalizer runs until the two high bytes differ.
theorem arithmetic (lo hi p : Nat) (hl : lo < hi) (hp : p < 4096) :
    lo ≤ lo+(hi-lo)*p/4096 ∧ lo+(hi-lo)*p/4096 < hi := by
  have h := Nat.mul_lt_mul_of_pos_left hp (show 0 < hi-lo by omega)
  have : (hi-lo)*p/4096 < hi-lo := (Nat.div_lt_iff_lt_mul (by decide)).2 h
  omega

-- rANS core and byte renormalization. Frequencies partition 4096 slots.
def push (x start freq : Nat) := x/freq*4096 + (start + x%freq)
def pop (x start freq : Nat) := x/4096*freq + (x%4096-start)

theorem ans (x start f : Nat) (hf : 0 < f) (hb : start + f ≤ 4096) :
    let y := push x start f
    start ≤ y%4096 ∧ y%4096 < start+f ∧ pop y start f = x := by
  have h := Nat.mod_lt x hf
  have r : push x start f % 4096 = start + x%f := by unfold push; omega
  have q : push x start f / 4096 = x/f := by unfold push; omega
  dsimp only [pop]
  rw [r,q]
  have hx := Nat.mod_add_div x f
  rw [Nat.mul_comm (x/f) f]
  omega

theorem refill (x : Nat) : x/256*256 + x%256 = x := by omega

-- Normalize rel32 displacements to absolute targets, then byte swap.
def swap32 (v : BitVec 32) : BitVec 32 :=
  (v <<< 24) ||| ((v &&& 0xff00) <<< 8) |||
  ((v &&& 0xff0000) >>> 8) ||| (v >>> 24)

theorem branch (ip delta : BitVec 32) :
    swap32 (swap32 (ip + 5 + delta)) - ip - 5 = delta := by
  unfold swap32
  bv_decide

-- Scanning for candidates is heuristic. Every admitted wrapper must also
-- pass the whole-inner-ELF comparison, including untouched bytes.
structure Geo where
  physicalScale : Bool
  order16 : Bool
  ansCoder : Bool

structure Program where
  picture : Fin 3
  geo : Option Geo
  normalized : Bool

def route : Option Geo → Nat
  | none => 0
  | some g => 1 + 4*g.physicalScale.toNat + 2*g.order16.toNat + g.ansCoder.toNat

def index (p : Program) := 18*p.picture.val + 2*route p.geo + p.normalized.toNat

def atIndex (i : Fin 54) : Program :=
  let g := (i.val/2)%9
  ⟨⟨i.val/18,by omega⟩,
    if g=0 then none else some ⟨decide (4 ≤ g-1),decide ((g-1)/2%2=1),decide ((g-1)%2=1)⟩,
    decide (i.val%2=1)⟩

theorem coverage : ∀ i : Fin 54, index (atIndex i) = i.val := by decide

theorem bound (p : Program) : index p < 54 := by
  have b (v : Bool) : v.toNat ≤ 1 := by cases v <;> decide
  have g : route p.geo ≤ 8 := by
    cases p.geo with
    | none => decide
    | some a =>
      have := b a.ansCoder
      have := b a.order16
      have := b a.physicalScale
      simp only [route]
      omega
  have := b p.normalized
  unfold index
  omega

structure Row where
  id : Nat
  main : Nat
  geo : Nat
  pic : Nat
  reader : Nat
  bootstrap : Nat
  file : Nat

def bytes (r : Row) := r.main + 5702 + r.geo + r.pic + r.reader + r.bootstrap
def realizes (rows : List Row) (p : Program) (n : Nat) :=
  ∃ r ∈ rows, r.id = index p ∧ r.file = n

def check (rows : List Row) (i n previous : Nat) :=
  (rows.map Row.id == List.range 54) && decide (n ≤ previous ∧ i < 54) &&
  rows.all (fun r => decide (r.file = bytes r ∧ n ≤ r.file ∧ (r.id = i → r.file = n)))

theorem minimum (rows : List Row) (i n previous : Nat) (ok : check rows i n previous = true) :
    n ≤ previous ∧ (∃ p, realizes rows p n) ∧
    (∀ p, ∃ c, realizes rows p c) ∧ (∀ p c, realizes rows p c → n ≤ c) := by
  simp only [check,Bool.and_eq_true,beq_iff_eq,List.all_eq_true,decide_eq_true_eq] at ok
  obtain ⟨⟨ids,hprev,hi⟩,valid⟩ := ok
  have present (p : Program) : ∃ r ∈ rows, r.id = index p := by
    have m := List.mem_range.mpr (bound p)
    rw [← ids] at m
    exact List.mem_map.mp m
  let w := atIndex ⟨i,hi⟩
  obtain ⟨r,hr,hk⟩ := present w
  refine ⟨hprev,⟨w,r,hr,hk,(valid r hr).2.2 (hk.trans (coverage ⟨i,hi⟩))⟩,?_,?_⟩
  · intro p
    obtain ⟨a,ha,he⟩ := present p
    exact ⟨_,a,ha,he,rfl⟩
  · rintro p c ⟨a,ha,_,rfl⟩
    exact (valid a ha).2.1

end Regions
