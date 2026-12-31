import Std

namespace Inclusion

-- The external implementation of a node is an explicit parameter.
-- Wires index the newest result first, then earlier results and inputs.
structure Node where
  operation : Nat
  parameter : Nat
  wires : List Nat

abbrev Ops := Nat → Nat → List Nat → Nat
def graph (op : Ops) (xs : List Nat) : List Node → List Nat
  | [] => xs
  | n :: ns =>
    graph op (op n.operation n.parameter (n.wires.map (xs[·]?.getD 0)) :: xs) ns

theorem compose (op : Ops) (xs : List Nat) (a b : List Node) :
    graph op xs (a ++ b) = graph op (graph op xs a) b := by
  induction a generalizing xs with
  | nil => rfl
  | cons n ns ih => simp only [List.cons_append, graph, ih]

-- One update kernel with separate learned parameters per stream.
abbrev Lane := Fin 5
def train {S : Type} (kernel : S → Bool → S) (s : Lane → S) (i : Lane) (y : Bool) :=
  fun j => if j = i then kernel (s i) y else s j

theorem isolated {S : Type} (kernel : S → Bool → S) (s : Lane → S)
    (i j : Lane) (y : Bool) (h : j ≠ i) :
    train kernel s i y i = kernel (s i) y ∧ train kernel s i y j = s j := by
  simp [train,h]

-- Retrieve by any learned distance over earlier observations. Ties keep the first.
def nearest {A : Type} (dist : A → Nat) (best : A) : List A → A
  | [] => best
  | x :: xs => nearest dist (if dist x < dist best then x else best) xs

theorem retrieved {A : Type} (dist : A → Nat) (b : A) (past : List A) :
    nearest dist b past ∈ b :: past ∧
    ∀ x ∈ b :: past, dist (nearest dist b past) ≤ dist x := by
  induction past generalizing b with
  | nil => simp [nearest]
  | cons a xs ih =>
    simp only [nearest]
    split
    · rename_i h
      obtain ⟨mem,least⟩ := ih a
      exact ⟨List.mem_cons_of_mem _ mem, fun x hx => by
        rcases List.mem_cons.mp hx with rfl | hx
        · exact Nat.le_trans (least a (by simp)) (Nat.le_of_lt h)
        · exact least x hx⟩
    · rename_i h
      obtain ⟨mem,least⟩ := ih b
      refine ⟨?_, ?_⟩
      · simp only [List.mem_cons] at *
        exact mem.imp_right Or.inr
      · intro x hx
        rcases List.mem_cons.mp hx with rfl | hx
        · exact least _ (by simp)
        rcases List.mem_cons.mp hx with rfl | hx
        · exact Nat.le_trans (least b (by simp)) (Nat.le_of_not_lt h)
        · exact least x (List.mem_cons_of_mem _ hx)

-- Price the joint routing, stream models and packed reader together.
structure Plan where
  header : Nat
  streams : List Nat
  reader : Nat
  framing : Nat

def price (p : Plan) := p.header + p.streams.sum + p.reader + p.framing

def champion : Plan := ⟨131,[444324,7467,40443,37361,17944],13796,15⟩

theorem trade (p q : Plan) (fixed : p.header + p.framing = q.header + q.framing) :
    price p < price q ↔ p.streams.sum + p.reader < q.streams.sum + q.reader := by
  unfold price
  omega

theorem budget : price champion = 561481 := by decide

theorem fixedPayload (n : Nat) : 547670 + n ≤ 561481 ↔ n ≤ 13811 := by omega

-- Transport equality transfers the behavior of a specified environment.
-- The reader may fail. An observed successful reference is a separate premise.
structure Package where
  payload : ByteArray
  compressedSource : ByteArray

theorem inclusion (environment : Package → Option (List ByteArray))
    (ref generated : Package) (target : List ByteArray)
    (data : generated.payload = ref.payload)
    (src : generated.compressedSource = ref.compressedSource)
    (success : environment ref = some target) :
    environment generated = some target ∧ price champion ≤ 561481 := by
  have same : generated = ref := by
    cases generated
    cases ref
    simp_all
  exact ⟨same.symm ▸ success, Nat.le_of_eq budget⟩

end Inclusion
