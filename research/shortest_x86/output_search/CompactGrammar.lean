import Std.Tactic.BVDecide

namespace CompactGrammar

-- Both heads are words. The learned history's high half is dead at
-- the next head. The two parsers may take this step at different times.
def pair (old field : BitVec 32) := (old <<< 16) ||| field

theorem history (history head field : BitVec 32)
    (previous : history &&& 65535 = head) (word : field ≤ 65535) :
    ((history <<< 16) ^^^ field) = pair head field ∧
    (pair head field &&& 65535) = field ∧
    (pair head field ^^^ (pair head field >>> 16)) = (pair head field ^^^ head) := by
  unfold pair
  bv_decide

def mix (x : BitVec 32) :=
  let y := x * 0x7feb352d
  y ^^^ (y >>> 15)

theorem installKey (head field mask : BitVec 32) (h : head ≤ 65535) (f : field ≤ 65535) :
    (mix (pair head field ^^^ (pair head field >>> 16)) &&& mask) =
    (mix (pair head field ^^^ head) &&& mask) := by
  have e : pair head field >>> 16 = head := by unfold pair; bv_decide
  rw [e]

-- Abstract a parser by its head and successor memory. A none event does
-- not install a head. Each parser supplies its own event stream. This
-- includes repeated keys and collisions, and writes before the next read.
structure Memory where
  key : BitVec 32
  next : BitVec 32 → BitVec 32

def put (m : Memory) (field key : BitVec 32) : Memory :=
  ⟨key, fun i => if i = m.key then field else m.next i⟩

abbrev Events := List (Option (BitVec 16))

def original (mask : BitVec 32) : Events → BitVec 32 → Memory → Memory
  | [], _, m => m
  | none :: es, h, m => original mask es h m
  | some w :: es, h, m =>
    let x := (h <<< 16) ^^^ w.zeroExtend 32
    original mask es x (put m (w.zeroExtend 32) (mix (x ^^^ (x >>> 16)) &&& mask))

def reduced (mask : BitVec 32) : Events → BitVec 32 → Memory → Memory
  | [], _, m => m
  | none :: es, h, m => reduced mask es h m
  | some w :: es, h, m =>
    let f := w.zeroExtend 32
    reduced mask es f (put m f (mix (pair h f ^^^ h) &&& mask))

theorem sameMemory (mask : BitVec 32) (es : Events) (h head : BitVec 32)
    (m : Memory) (low : h &&& 65535 = head) :
    original mask es h m = reduced mask es head m := by
  induction es generalizing h head m with
  | nil => rfl
  | cons event es ih =>
    cases event with
    | none => exact ih h head m low
    | some w =>
      have bound : w.zeroExtend 32 ≤ 65535 := by bv_decide
      obtain ⟨eq, next, fold⟩ := history h head (w.zeroExtend 32) low bound
      simp only [original, reduced, eq, fold]
      exact ih _ _ _ next

theorem independent (fixedEvents learnedEvents : Events) (s g : Memory) :
    (original 4095 fixedEvents 0 s, original 16383 learnedEvents 0 g) =
    (reduced 4095 fixedEvents 0 s, reduced 16383 learnedEvents 0 g) := by
  rw [sameMemory 4095 fixedEvents 0 0 s rfl, sameMemory 16383 learnedEvents 0 0 g rfl]

-- Index ranges are byte addresses relative to the two state bases.
theorem disjoint (i j : Nat) (a : i < 4096) (b : j < 16384) :
    40 + 4*i + 4 ≤ 16424 ∧ 16424 ≤ 16424 + 40 + 4*j ∧
    16424 + 40 + 4*j + 4 ≤ 82000 := by omega

theorem production (head k : Nat) (h : head < 65536) (v : k < 3) :
    32*head + 4*k + 4 ≤ 32*head + 12 ∧
    32*head + 12 + 4*k + 4 ≤ 32*head + 24 ∧
    32*head + 24 + 8 ≤ 32*65536 := by omega

-- BOUNDARY=1, including the precedence of the high-nibble exception.
def fixed (x : BitVec 32) : Nat :=
  let mode := (x >>> 3) &&& 7
  if x >>> 12 = 6 then (if x &&& 255 = 0 then 1 else 0)
  else if x &&& 63 = 57 ∨ (x &&& 63 = 60 ∧ (x >>> 6) &&& 3 = 2) then 2
  else if mode = 5 ∨ mode = 6 ∨ (mode = 7 ∧ x &&& 7 ≤ 4) then 1 else 0

def packed (x : BitVec 32) : Nat :=
  if x >>> 12 = 6 then (if x &&& 255 = 0 then 1 else 0)
  else if x &&& 63 = 57 ∨ x &&& 255 = 188 then 2
  else if ((x &&& 63) - 40) &&& 255 < 21 then 1 else 0

theorem sameLength (x : BitVec 32) : fixed x = packed x := by
  have e : (x &&& 63 = 60 ∧ (x >>> 6) &&& 3 = 2) ↔ x &&& 255 = 188 := by
    bv_decide
  have f : ((x >>> 3) &&& 7 = 5 ∨ (x >>> 3) &&& 7 = 6 ∨
      ((x >>> 3) &&& 7 = 7 ∧ x &&& 7 ≤ 4)) ↔
      ((x &&& 63) - 40) &&& 255 < 21 := by bv_decide
  simp only [fixed, packed, e, f]

-- The byte comparison reads the stored, shifted kind.
theorem readKind (k : BitVec 32) (hk : k ≤ 2) :
    (((k <<< 16) >>> 16) &&& 255) = k := by bv_decide

-- The low half of unsigned wrapping arithmetic is arithmetic modulo 65536.
theorem relativeVote (field pos last prior : Nat) (hw : last + prior ≤ 4294967296)
    (hp : pos ≤ 4294967296) :
    (field + pos + 4294967296 - (last + prior)) % 65536 = 0 ↔
    (prior + 4294967296 - pos + last) % 65536 = field % 65536 := by omega

theorem upper (a b : BitVec 32) (ha : a ≤ 65535) (hb : b ≤ 65535) :
    (a >>> 8 = b >>> 8 ↔ (a >>> 8) &&& 255 = (b >>> 8) &&& 255) ∧
    (a &&& 0xffffff00 = a &&& 0xff00) := by bv_decide

def firstMax (a b c : Nat) :=
  if b > a then (if c > b then 2 else 1) else (if c > a then 2 else 0)

theorem vote (a b c : Nat) :
    firstMax a b c = (if max a b < c then 2 else if a < b then 1 else 0) := by
  unfold firstMax
  split <;> split <;> split <;> first | rfl | omega | (split <;> omega)

-- Both role encodings consume the same phase and depth positions. Sequence
-- caches a Boolean while the learner caches its selected 0..2 kind.
def role (pos depth tag : BitVec 32) :=
  (((pos &&& 1) <<< 24) ||| (depth <<< 20)) ||| tag

theorem commonRole (pos depth k head : BitVec 32) (d : depth ≤ 2)
    (h : head ≤ 65535) (small : k ≤ 2) :
    let seq := role pos depth (1 <<< 19) ||| head
    let aug := role pos depth (k <<< 16) ||| head
    seq &&& 65535 = head ∧ aug &&& 65535 = head ∧
    (seq >>> 20) &&& 3 = depth ∧ (aug >>> 20) &&& 3 = depth ∧
    (seq >>> 19) &&& 1 = 1 ∧ (aug >>> 16) &&& 3 = k ∧
    (seq >>> 24) = pos &&& 1 ∧ (aug >>> 24) = pos &&& 1 := by
  unfold role
  bv_decide

theorem relativePrediction (last prior pos : BitVec 32) :
    ((last + prior - pos - 2) &&& 65535) =
    ((last + prior - pos - 2).truncate 16).zeroExtend 32 := by bv_decide

-- Rotate the two most recent words together using a little-endian load.
theorem rotate (newest middle : BitVec 32) :
    let pair := middle ++ newest
    pair.extractLsb' 0 32 = newest ∧ pair.extractLsb' 32 32 = middle := by
  bv_decide

-- A reduction in the old overhead wins strictly at 265. With identical
-- packaging, only the difference in reader code may spend the 283 bytes.
theorem threshold (overhead : Nat) :
    695682 + overhead < 698904 ↔ overhead + 265 ≤ 3486 := by omega

theorem matched (control augmented : Nat) :
    695682 + augmented < 695965 + control ↔ augmented ≤ control + 282 := by omega

end CompactGrammar
