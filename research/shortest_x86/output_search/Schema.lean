import Std

namespace RecordSchema

abbrev Bytes := List UInt8

def header (label : Bytes) (n : Nat) : Bytes :=
  label ++ (toString n).toUTF8.data.toList ++ [10]

def lines (suffix : Bytes) : Nat := (suffix.filter (· == 10)).length

structure Field where
  before : Bytes
  original : Bytes
  after : Bytes

structure Packed where
  before : Bytes
  literal : Option Bytes
  after : Bytes

def calculated (label : Bytes) (bias : Int) (suffix : Bytes) : Bytes :=
  header label (Int.toNat (Int.ofNat (lines suffix) + bias))

def pack (label : Bytes) (bias : Int) (x : Field) : Packed :=
  ⟨x.before, if x.original = calculated label bias x.after then none else some x.original,
   x.after⟩

def unpack (label : Bytes) (bias : Int) (p : Packed) : Bytes :=
  p.before ++ p.literal.getD (calculated label bias p.after) ++ p.after

def body (x : Field) : Bytes := x.before ++ x.original ++ x.after

theorem field_roundtrip (label : Bytes) (bias : Int) (x : Field) :
    unpack label bias (pack label bias x) = body x := by
  unfold pack
  split <;> simp_all [unpack, body]

def frame (label payload : Bytes) := header label payload.length ++ payload

theorem framed_roundtrip (outer inner : Bytes) (bias : Int) (xs : List Field) :
    ((xs.map (pack inner bias)).map (fun p => frame outer (unpack inner bias p))).flatten =
    (xs.map (fun x => frame outer (body x))).flatten := by
  simp [List.map_map, Function.comp_def, field_roundtrip]

-- Backwards expansion never overwrites unread tokens if each token expands
-- to at least one byte and the output buffer has the exact decoded length.
theorem room (unread : List Bytes) (h : ∀ t ∈ unread, 0 < t.length) :
    unread.length ≤ unread.flatten.length := by
  induction unread with
  | nil => simp
  | cons x xs ih =>
    have hx := h x (by simp)
    have ht := ih (fun t ht => h t (by simp [ht]))
    simp only [List.length_cons, List.flatten_cons, List.length_append]
    omega

theorem retain (old lengths labels counts : Nat) :
    min old (min lengths (min labels counts)) ≤ old := Nat.min_le_left _ _

end RecordSchema

namespace RecordSchema

-- At any marker the byte length is a difference of restored positions.
theorem distance (base label payload : Nat) :
    (base + label + payload) - (base + label) = payload := by omega

-- Prices from the four complete ELFs, not a lower bound outside this list.
theorem fourPrices :
    min (676175+3369) (min (675629+3475) (min (675603+3517) (675401+3639))) = 679040 ∧
    679040 + 504 = 679544 := by decide

end RecordSchema
