import proofs.ChampionBudget

open MinArc.V1

namespace MinArc.V1.Champion
def combine : Bytes := [14,16,2,2,0,2,2,1,18,5]
def digit (i h : UInt8) : Bytes := [16,14,16,2,h,0,1,1,2,255-h,2,18,14,1,i,18,3]

/-- Fixed threshold, variable four-byte code. Each higher digit combines
its <, =, > classification with the comparison of the lower digits. -/
def compareProgram (k : Nat) : Bytes :=
  combine ++ combine ++ combine ++
  [14,16,2,k.toUInt8,0,2,255-k.toUInt8,1,1,1,18,14,1,3,18] ++
  digit 2 (k/256).toUInt8 ++ digit 1 (k/65536).toUInt8 ++
  digit 0 (k/16777216).toUInt8 ++ [0]

theorem compare_size (k : Nat) : (compareProgram k).length = 97 := by
  simp [compareProgram, combine, digit]

theorem digit_rule (a h x y base : Nat) (hx : x < base) (hy : y < base) :
    (h*base+y ≤ a*base+x) ↔
    2 ≤ (if a < h then 0 else if a = h then 1 else 2) + (if y ≤ x then 1 else 0) := by
  by_cases lt : a < h
  · have b := Nat.mul_le_mul_right base lt
    rw [Nat.succ_mul] at b
    simp only [if_pos lt]
    split <;> omega
  by_cases eq : a = h
  · subst a; simp; split <;> omega
  have b := Nat.mul_le_mul_right base (show h+1 ≤ a by omega)
  rw [Nat.succ_mul] at b
  simp only [if_neg lt, if_neg eq]
  omega

/-- Explicit serial translations with no instruction sharing across decisions. -/
theorem serial_floor (blocks : List Bytes) (n : 65440 ≤ blocks.length)
    (live : ∀ b ∈ blocks, b ≠ []) :
    564307 ≤ blocks.flatten.length + 1 + 498866 := by
  have h : blocks.length ≤ blocks.flatten.length := by
    clear n
    induction blocks with
    | nil => simp
    | cons b bs ih =>
      have p := live b (by simp)
      have q := ih (by intro x hx; exact live x (by simp [hx]))
      have : 0 < b.length := by cases b <;> simp_all
      simp only [List.flatten_cons, List.length_append, List.length_cons]
      omega
  omega

#print axioms serial_floor
#print axioms digit_rule

def replay (trace : String) (raw : ByteArray) : IO Unit := do
  let mut lo := 0
  let mut hi := 0xffffffff
  let mut pos := 0
  let mut count := 0
  for row in trace.splitOn "\n" do
    if row.isEmpty then continue
    let [some i,_,_,_,_,_,some p,some y] := (row.splitOn ",").map String.toNat?
      | throw (IO.userError "invalid row")
    if i >= 8192 then break
    let k := lo + (hi-lo)*p/65536 + 1
    unless 0 < p && p < 65536 && lo < k && k ≤ hi && y < 2 && pos+4 ≤ raw.size do
      throw (IO.userError "invalid interval")
    let word := (raw.extract pos (pos+4)).data.toList
    let z := fromLE word.reverse
    let some [bit] := decode (compareProgram k ++ word)
      | throw (IO.userError "V1 rejected comparison")
    unless lo ≤ z && z ≤ hi && bit.toNat == y && (k ≤ z) == (y == 1) do
      throw (IO.userError s!"decision mismatch at {count}")
    if bit == 1 then lo := k else hi := k-1
    while lo / 16777216 == hi / 16777216 do
      pos := pos+1
      lo := lo*256 % 4294967296
      hi := (hi*256+255) % 4294967296
    count := count+1
  unless count == 65440 && pos == 2955 && lo == 815800378 && hi == 847683408 do
    throw (IO.userError "wrong final state")
  IO.println s!"Verified {count} V1 comparisons, {pos} settled bytes"
end MinArc.V1.Champion

def main (args : List String) : IO Unit := do
  let [trace, raw] := args | throw (IO.userError "expected bits.csv and d")
  MinArc.V1.Champion.replay (← IO.FS.readFile trace) (← IO.FS.readBinFile raw)
