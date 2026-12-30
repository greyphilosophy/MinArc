import Std

namespace MinArc.Functions

abbrev Predictor := ByteArray → UInt8

structure Operation where
  forward : UInt8 → UInt8 → UInt8
  inverse : UInt8 → UInt8 → UInt8
  cancel : ∀ x p, inverse (forward x p) p = x

def subtract : Operation := ⟨(· - ·), (· + ·), UInt8.sub_add_cancel⟩
def xorOp : Operation := ⟨(· ^^^ ·), (· ^^^ ·), by intro x y; bv_decide⟩

abbrev Bytes := List UInt8

def encode (op : Operation) (f : Predictor) (h : ByteArray) : Bytes → Bytes
  | [] => []
  | x :: xs => op.forward x (f h) :: encode op f (h.push x) xs

def scan (op : Operation) (f : Predictor) (h : ByteArray) : Bytes → ByteArray
  | [] => h
  | y :: ys => scan op f (h.push (op.inverse y (f h))) ys

theorem scan_encode (op : Operation) (f : Predictor) (h : ByteArray) (xs : Bytes) :
    scan op f h (encode op f h xs) = xs.foldl ByteArray.push h := by
  induction xs generalizing h with
  | nil => rfl
  | cons x xs ih => rw [encode, scan, op.cancel, ih]; rfl

structure Transform where
  direct : Bytes → Bytes
  undo : Bytes → Bytes
  correct : ∀ x, undo (direct x) = x

private theorem pushed (xs : Bytes) (h : ByteArray) :
    (xs.foldl ByteArray.push h).data.toList = h.data.toList ++ xs := by
  induction xs generalizing h with
  | nil => simp
  | cons x xs ih =>
    rw [List.foldl_cons, ih]
    simp [ByteArray.push]

def lift (op : Operation) (f : Predictor) : Transform :=
  ⟨encode op f .empty, fun ys => (scan op f .empty ys).data.toList, by
    intro xs
    dsimp only
    rw [scan_encode, pushed]
    rfl⟩

def identity : Transform := ⟨id, id, fun _ => rfl⟩
def compose (a b : Transform) : Transform :=
  ⟨b.direct ∘ a.direct, a.undo ∘ b.undo, by
    intro x; simp [Function.comp, b.correct, a.correct]⟩

def previous (d : Nat) (h : ByteArray) : UInt8 :=
  if 0 < d ∧ d ≤ h.size then h[h.size-d]! else 0

def functionOf (kind lag : Nat) (m c : UInt8) : Predictor := fun h =>
  let x := previous lag h
  let p := match kind with
    | 0 => x * m
    | 1 => x + x - previous (2*lag) h
    | _ => x ^^^ (x >>> (1 : UInt8))
  p + c

def layer (tag lag : Nat) (m c : UInt8) : Transform :=
  lift (if tag % 2 = 0 then subtract else xorOp) (functionOf (tag/2) lag m c)

/-- Discover a composition by searching a cross product of function-valued
arguments. The supplied price may include any serialization charges. -/
def extend (first second : List Transform) :=
  first.flatMap fun a => second.map (compose a)

theorem covers (a b : Transform) (xs ys : List Transform) (ha : a ∈ xs) (hb : b ∈ ys) :
    compose a b ∈ extend xs ys :=
  List.mem_flatMap.mpr ⟨a, ha, List.mem_map.mpr ⟨b, hb, rfl⟩⟩

def choose (cost : Transform → Nat) (base : Transform) : List Transform → Transform
  | [] => base
  | t :: ts => choose cost (if cost t < cost base then t else base) ts

theorem best (cost : Transform → Nat) (base : Transform) (ts : List Transform) :
    choose cost base ts ∈ base :: ts ∧
    ∀ t ∈ base :: ts, cost (choose cost base ts) ≤ cost t := by
  induction ts generalizing base with
  | nil => simp [choose]
  | cons a ts ih =>
    rw [choose]
    split
    · obtain ⟨mem, h⟩ := ih a
      refine ⟨List.mem_cons_of_mem _ mem, ?_⟩
      intro t ht
      rcases List.mem_cons.mp ht with rfl | ht
      · have := h a (by simp); omega
      · exact h t ht
    · obtain ⟨mem, h⟩ := ih base
      simp only [List.mem_cons] at *
      constructor
      · exact mem.imp_right Or.inr
      · intro t ht
        rcases ht with rfl | rfl | ht
        · exact h _ (.inl rfl)
        · have := h base (.inl rfl); omega
        · exact h _ (.inr ht)

theorem discovery (x : Bytes) (cost : Transform → Nat) (xs ys : List Transform) :
    let t := choose cost identity (extend xs ys)
    t.undo (t.direct x) = x ∧
    ∀ a ∈ xs, ∀ b ∈ ys, cost t ≤ cost (compose a b) := by
  exact ⟨Transform.correct _ _, fun a ha b hb =>
    (best cost identity (extend xs ys)).2 _ (List.mem_cons_of_mem _ (covers a b xs ys ha hb))⟩

#print axioms scan_encode
#print axioms discovery
end MinArc.Functions

namespace MinArc.Functions

/-- Input is the indexed codebook and the already entropy-decoded residual.
Slot zero is identity. The last page can be short. -/
def decode (data : ByteArray) : Option ByteArray := do
  guard (data.size > 0)
  let count := data[0]!.toNat
  let mut table := #[identity]
  let mut pos := 1
  for _ in [:count] do
    guard (pos < data.size)
    let n := data[pos]!.toNat
    pos := pos+1
    guard (1 ≤ n && n ≤ 32 && pos+n*5 ≤ data.size)
    let mut program := identity
    for _ in [:n] do
      let tag := data[pos]!.toNat
      let lag := data[pos+1]!.toNat + 256 * data[pos+2]!.toNat
      guard (tag < 6 && 0 < lag && lag ≤ 512)
      program := compose program (layer tag lag data[pos+3]! data[pos+4]!)
      pos := pos+5
    table := table.push program
  if count == 0 then return data.extract pos data.size
  let pages := (data.size-pos+16384)/16385
  guard (pages > 0 && pos+pages < data.size)
  let start := pos+pages
  guard (pages == (data.size-start+16383)/16384)
  let mut out := ByteArray.empty
  for i in [:pages] do
    let slot := data[pos+i]!.toNat
    let t ← table[slot]?
    let chunk := data.extract (start+i*16384) (start+(i+1)*16384)
    if slot == 0 then out := out ++ chunk
    else
      let recovered := t.undo chunk.data.toList
      guard (recovered.length == chunk.size)
      out := out ++ ByteArray.mk recovered.toArray
  return out
end MinArc.Functions

namespace MinArc.Functions

/-- The generator and the shortlist are parameters, so second-layer
parameters may be inferred from the actual residual of the first layer. -/
def propose (fit : Bytes → List Transform) (beam : List Transform → List Transform)
    (x : Bytes) : List Transform :=
  let first := fit x
  first ++ (beam first).flatMap fun a => (fit (a.direct x)).map (compose a)

def synthesize (fit : Bytes → List Transform) (beam : List Transform → List Transform)
    (price : Transform → Nat) (x : Bytes) :=
  choose price identity (propose fit beam x)

theorem synthesis (fit : Bytes → List Transform) (beam : List Transform → List Transform)
    (price : Transform → Nat) (x : Bytes) :
    let t := synthesize fit beam price x
    t.undo (t.direct x) = x ∧ price t ≤ price identity ∧
    (∀ a ∈ fit x, price t ≤ price a) ∧
    (∀ a ∈ beam (fit x), ∀ b ∈ fit (a.direct x), price t ≤ price (compose a b)) := by
  have h := (best price identity (propose fit beam x)).2
  refine ⟨Transform.correct _ _, h _ (by simp), ?_, ?_⟩
  · intro a ha
    exact h _ (List.mem_cons_of_mem _ (List.mem_append_left _ ha))
  · intro a ha b hb
    exact h _ (List.mem_cons_of_mem _ (List.mem_append_right _
      (List.mem_flatMap.mpr ⟨a, ha, List.mem_map.mpr ⟨b, hb, rfl⟩⟩)))

/-- Length preservation justifies fixed page boundaries. -/
theorem encoded_size (op : Operation) (f : Predictor) (h : ByteArray) (xs : Bytes) :
    (encode op f h xs).length = xs.length := by
  induction xs generalizing h with
  | nil => rfl
  | cons x xs ih => simp [encode, ih]

#print axioms synthesis
#print axioms encoded_size
end MinArc.Functions
