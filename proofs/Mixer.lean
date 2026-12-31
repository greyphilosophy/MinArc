import proofs.Primitives

/-! V2 reserves byte 20 at the program root. The predictor follows the OCM1
integer update. V2 uses the V1 ANS rank rather than native arithmetic framing. -/
namespace MinArc.Adaptive
open MinArc.V1
abbrev U := UInt32

def hash32 (x : U) : U :=
  let h := (x ^^^ (x >>> 16)) * 0x7feb352d
  let h := (h ^^^ (h >>> 15)) * 0x846ca68b
  h ^^^ (h >>> 16)

def logCount (n : Nat) : Int :=
  let x := 4*n+1
  let k := Nat.log2 x
  Int.ofNat (16*k + ((16*x) >>> k) - 16)

def probabilities : Array Nat := Id.run do
  let mut a := #[]
  let mut v := 2^30
  for _ in [:4097] do
    let t := v / 4096
    a := a.push ((t * 65536 + (t+262144)/2) / (t+262144))
    v := v + (v*2843 + 524288)/1048576
  return a

def probability (score : Int) : Nat :=
  let k := score / 4096
  let r := probabilities.getD (min 4096 k.natAbs) 32768
  if k < 0 then 65536 - r else r

structure Cell where
  tag : Nat := 0
  zero : Nat := 0
  one : Nat := 0

def update (c : Cell) (b : Bool) : Cell :=
  let decay := fun n : Nat => if n > 5 then 3+n/2 else n
  if b then {c with one := min 255 (c.one+1), zero := decay c.zero}
  else {c with zero := min 255 (c.zero+1), one := decay c.one}

structure Model where
  data : Array UInt8 := Array.replicate 132 0
  last : Std.HashMap Nat Nat := {}
  cells : Std.HashMap Nat Cell := {}
  weights : Std.HashMap Nat Int := {}
  word : U := 0
  prev : U := 0
  older : U := 0
  classes : U := 0
  folded : U := 0
  col : U := 0
  pos : Nat := 0
  len : Nat := 0
  keys : Array U := #[]
  extensionKeys : Array U := #[]
  extendKeys : Array U → U → U → Array U := fun _ _ _ => #[]
  pre : Nat := 1
  k : Nat := 0

def prepare (m : Model) : Model := Id.run do
  let i := m.data.size
  let atByte := fun j => (m.data.getD j 0).toUInt32
  let back := fun j => atByte (i-j)
  let a := back 1
  let b := back 2
  let c := back 3
  let d := back 4
  let u := a ||| 32
  let letter := decide (97 ≤ u ∧ u ≤ 122)
  let word := if letter then m.word*263+u else 0
  let boundary := !letter && m.word != 0
  let prev := if boundary then m.word else m.prev
  let older := if boundary then m.prev else m.older
  let cls : U := if letter then 1 else if a == 32 then 2 else
    if 48 ≤ a ∧ a ≤ 57 then 3 else if a == 10 then 4 else
    if a < 32 then 5 else if a ≥ 128 then 6 else 7
  let classes := m.classes*8+cls
  let folded := m.folded*32+(u &&& 31)
  let col := if a == 10 then 0 else m.col+1
  let h := a+256*b+65536*c+16777216*d
  let slot := (hash32 h).toNat % (2^21)
  let mut pos := m.last.getD slot 0
  let mut len := 0
  if m.len > 0 && atByte m.pos == a then
    pos := m.pos+1
    len := min 255 (m.len+1)
  else if pos != 0 then
    for j in [:128] do
      if back (1+j) != atByte (pos-1-j) then break
      len := len+1
    if len < 4 then len := 0
  let h6 := h*65537 + back 5*256 + back 6
  let h8 := h6*65537 + back 7*256 + back 8
  let raw := #[0,a,h &&& 65535,h &&& 16777215,h,h6,h8,h8*257+back 10,
    b,c,a+c*256,a+d*256,a+back 5*256,back 4*256+back 8,
    word,word*197+prev,word+older*271,prev*197+older+a*65537,
    classes &&& 4095,classes,a+256*(classes &&& 32767),folded,col%128*256+a]
  let mut keys := #[]
  for j in [:23] do
    keys := keys.push (hash32 (raw.getD j 0 + UInt32.ofNat j * 2654435769))
  let extensionKeys := m.extendKeys m.extensionKeys b a
  for v in extensionKeys do
    keys := keys.push (hash32 (v + UInt32.ofNat keys.size * 2654435769))
  return {m with extensionKeys, last := m.last.insert slot i, word, prev, older, classes, folded, col, pos, len, keys}

-- Calculate the bit probability before consuming the bit. The continuation
-- applies the same update in both directions, including repeated cell hits.
def predict (input : Model) : Nat × (Bool → Model) := Id.run do
  let m := if input.k == 0 then prepare input else input
  let mut cells := m.cells
  let mut rows := #[]
  let mut xs := #[]
  let mut depth := 0
  let n := m.keys.size+1
  for j in [:m.keys.size] do
    let id := (m.keys.getD j 0 + UInt32.ofNat m.pre * 0x9e3779b9).toNat
    let idx := if j < 23 then id / 128 else 2^25 + id / 1024
    let tag := id % 65536
    let old := cells.getD idx {}
    let cell := if old.tag == tag then old else {tag := tag : Cell}
    cells := cells.insert idx cell
    rows := rows.push idx
    let x := logCount cell.one - logCount cell.zero
    xs := xs.push x
    if j < 8 && x != 0 then depth := j
  let v := (m.data.getD m.pos 0).toNat
  let active := m.len != 0 && ((256+v) >>> (8-m.k)) == m.pre
  let sign : Int := if v.testBit (7-m.k) then 1 else -1
  xs := xs.push (if active then sign * (32+logCount m.len) else 0)
  let a := (m.data.getD (m.data.size-1) 0).toNat
  let groups := #[m.k, 8+a, 264+m.pre,
    520+depth+(if active then 8 else 0)+16*(m.classes.toNat%4)]
  let mut score : Int := 0
  for g in groups do
    for j in [:n] do
      score := score + (m.weights.getD (n*g+j) 0) * xs.getD j 0
  let q := probability score
  return (q, fun bit => Id.run do
    let err : Int := (if bit then 65536 else 0) - Int.ofNat q
    let mut weights := m.weights
    for j in [:n] do
      let delta := (err * xs.getD j 0 + 8192) / 16384
      for g in groups do
        let idx := n*g+j
        weights := weights.insert idx (max (-65536) (min 65536 (weights.getD idx 0 + delta)))
    let mut updated := cells
    for idx in rows do
      updated := updated.insert idx (update (updated.getD idx {}) bit)
    let pre := 2*m.pre + bit.toNat
    let done := m.k == 7
    return {m with weights, cells := updated, k := (m.k+1)%8, pre := if done then 1 else pre,
                    data := if done then m.data.push (UInt8.ofNat pre) else m.data})

def bits (b : UInt8) : List Bool :=
  [b.toNat.testBit 7, b.toNat.testBit 6, b.toNat.testBit 5, b.toNat.testBit 4,
   b.toNat.testBit 3, b.toNat.testBit 2, b.toNat.testBit 1, b.toNat.testBit 0]

def trace (input : Bytes) : List Nat := Id.run do
  let mut model : Model := {}
  let mut qs := #[]
  for b in input do
    for bit in bits b do
      let (q, next) := predict model
      qs := qs.push q
      model := next bit
  return qs.toList

def byteOf (bs : List Bool) : UInt8 :=
  bs.foldl (fun v b => 2*v + UInt8.ofNat b.toNat) 0

def bytesOf : List Bool → Bytes
  | a::b::c::d::e::f::g::h::rest => byteOf [a,b,c,d,e,f,g,h] :: bytesOf rest
  | _ => []

theorem byte_inverse (b : UInt8) : byteOf (bits b) = b := by
  have all : alphabet.all (fun x => decide (byteOf (bits x) = x)) = true := by
    decide +kernel
  exact of_decide_eq_true (List.all_eq_true.mp all b (alphabet_complete b))

theorem bytes_inverse (x : Bytes) : bytesOf (x.flatMap bits) = x := by
  induction x with
  | nil => rfl
  | cons b bs ih =>
    change byteOf (bits b) :: bytesOf (bs.flatMap bits) = b :: bs
    rw [byte_inverse, ih]

theorem bits_size (x : Bytes) : (x.flatMap bits).length = 8*x.length := by
  induction x with
  | nil => rfl
  | cons b bs ih =>
    rw [List.flatMap_cons, List.length_append, ih, List.length_cons]
    have h : (bits b).length = 8 := rfl
    omega

-- Quantize the probability of zero to V1's positive frequencies out of 257.
def weight (q : Nat) := UInt8.ofNat (min 255 ((65536-q)/256))

def adaptiveRank (m : Model) : List Bool → Nat
  | [] => 0
  | b :: bs =>
    let (q, next) := predict m
    pushRank (weight q) b (adaptiveRank (next b) bs)

def adaptiveRead (m : Model) : Nat → Nat → Option (List Bool)
  | 0, r => if r = 0 then some [] else none
  | n+1, r =>
    let (q, next) := predict m
    let (b, s) := popRank (weight q) r
    (adaptiveRead (next b) n s).map (b :: ·)

theorem synchronized (m : Model) (bs : List Bool) :
    adaptiveRead m bs.length (adaptiveRank m bs) = some bs := by
  induction bs generalizing m with
  | nil => rfl
  | cons b bs ih =>
    rw [List.length_cons, adaptiveRank, adaptiveRead]
    cases predict m with
    | mk q next => simp only [pop_push, ih]; rfl

def online (x : Bytes) : Bytes :=
  20 :: UInt8.ofNat x.length :: toLE (adaptiveRank {} (x.flatMap bits))

def decodeV2 : Decoder
  | 20 :: n :: payload =>
    (adaptiveRead {} (8*n.toNat) (fromLE payload)).map bytesOf
  | p => MinArc.V1.decode p

theorem online_roundtrip (x : Bytes) (h : x.length < 256) :
    decodeV2 (online x) = some x := by
  change (adaptiveRead {} (8*(UInt8.ofNat x.length).toNat)
    (fromLE (toLE (adaptiveRank {} (x.flatMap bits))))).map bytesOf = _
  have size : (UInt8.ofNat x.length).toNat = x.length := Nat.mod_eq_of_lt h
  rw [size, ← bits_size, fromLE_toLE, synchronized]
  exact congrArg some (bytes_inverse x)

theorem preserves (p x : Bytes) (h : MinArc.V1.decode p = some x) :
    decodeV2 p = some x := by
  unfold decodeV2
  split
  · next n tail =>
    unfold MinArc.V1.decode at h
    rw [exec_op 20 _ (by decide) (by decide) (by decide)] at h
    cases e : exec (n :: tail) with
    | none => rw [e] at h; contradiction
    | some s => rw [e] at h; contradiction
  · exact h

-- Practical challenger for an existing V1 program. Never truncate a count.
def improve (x p : Bytes) : Bytes :=
  if x.length < 256 then
    let q := online x
    if q.length < p.length then q else p
  else p

theorem improve_spec (x p : Bytes) (h : MinArc.V1.decode p = some x) :
    decodeV2 (improve x p) = some x ∧ (improve x p).length ≤ p.length := by
  unfold improve
  split
  · next count =>
    dsimp only
    split
    · next better => exact ⟨online_roundtrip x count, Nat.le_of_lt better⟩
    · exact ⟨preserves p x h, Nat.le_refl _⟩
  · exact ⟨preserves p x h, Nat.le_refl _⟩

def solveV2 (x : Bytes) : Bytes :=
  pick decodeV2 x (through x.length) (literal x)

theorem optimalV2 (x : Bytes) : Shortest decodeV2 x (solveV2 x) := by
  obtain ⟨ok, cost, bound⟩ := pick_spec decodeV2 x (through x.length) (literal x)
    (preserves _ _ (universal x))
  refine ⟨ok, ?_⟩
  intro q h
  by_cases le : q.length ≤ x.length
  · exact bound q ((through_iff q _).mpr le) h
  · exact Nat.le_trans cost (show x.length + 1 ≤ q.length by omega)

theorem non_regression (x : Bytes) : (solveV2 x).length ≤ (solve x).length :=
  extension preserves (solve_optimal x) (optimalV2 x)

#print axioms online_roundtrip
#print axioms non_regression
end MinArc.Adaptive

namespace MinArc.Adaptive
open MinArc.V1

private theorem rank_zero (m : Model) (bs : List Bool)
    (hz : ∀ b ∈ bs, b = false) : adaptiveRank m bs = 0 := by
  induction bs generalizing m with
  | nil => rfl
  | cons b bs ih =>
    have h := hz b (by simp)
    subst b
    rw [adaptiveRank]
    cases predict m with
    | mk q next =>
      simp only [ih (next false) (fun c hc => hz c (List.mem_cons_of_mem _ hc))]
      simp [pushRank, offset]

theorem zero_optimal (n : UInt8) (nz : n ≠ 0) :
    Shortest decodeV2 (List.replicate n.toNat 0) [20,n] := by
  let x : Bytes := List.replicate n.toNat 0
  have size : x.length = n.toNat := List.length_replicate
  have nonempty : x ≠ [] := by
    intro e
    rw [e] at size
    apply nz
    rw [← UInt8.ofNat_toNat (x := n), ← size]
    rfl
  have zeros : ∀ b ∈ x.flatMap bits, b = false := by
    intro b h
    obtain ⟨v, hv, mem⟩ := List.mem_flatMap.mp h
    have eq : v = 0 := (List.mem_replicate.mp hv).2
    subst v
    simp [bits] at mem
    exact mem
  have ok := online_roundtrip x (by rw [size]; exact n.toNat_lt)
  unfold online at ok
  rw [size, UInt8.ofNat_toNat, rank_zero _ _ zeros, toLE, if_pos rfl] at ok
  refine ⟨ok, ?_⟩
  intro p h
  change decodeV2 p = some x at h
  match p with
  | [] => change some [] = some x at h; exact False.elim (nonempty (Option.some.inj h.symm))
  | [b] =>
    have same : decodeV2 [b] = MinArc.V1.decode [b] := by
      unfold decodeV2; split <;> simp_all
    rw [same] at h
    change finish (exec [b]) = some x at h
    rcases one_exec b with e|e|e <;> rw [e] at h <;> simp [finish] at h
    exact False.elim (nonempty h)
  | _ :: _ :: _ => simp

#print axioms zero_optimal
end MinArc.Adaptive
