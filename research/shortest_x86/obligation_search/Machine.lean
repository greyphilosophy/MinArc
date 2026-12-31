import Model

namespace TinyProof

-- Complete byte classification at a boundary for this profile. Unsupported
-- opcodes are not evidence against the less restricted native universe.
inductive Instr where
  | op (o : Op)
  | loop (distance : Nat)
  | ret
  | other
  deriving DecidableEq

def decode : List UInt8 → Instr
  | [] => .other
  | x::xs =>
    if x = 0xaa then .op .put
    else if x = 0xc3 then .ret
    else match xs with
    | [] => .other
    | y::_ =>
      if x = 0xb0 then .op (.mov y)
      else if x = 0xfe ∧ y = 0xc0 then .op .inc
      else if x = 0xfe ∧ y = 0xc8 then .op .dec
      else if x = 0xe2 ∧ 128 ≤ y.toNat then .loop (256-y.toNat)
      else .other

theorem decodeOp (o : Op) (tail : List UInt8) :
    decode (bytes o ++ tail) = .op o := by
  cases o <;> simp [bytes,decode] <;> decide

theorem decodeLoop (d : Nat) (lo : 2 ≤ d) (hi : d ≤ 128) (tail : List UInt8) :
    decode (0xe2 :: UInt8.ofNat (256-d) :: tail) = .loop d := by
  have v : (UInt8.ofNat (256-d)).toNat = 256-d := by
    exact UInt8.toNat_ofNat_of_lt' (by change 256-d < 256; omega)
  have h : 128 ≤ (UInt8.ofNat (256-d)).toNat := by omega
  simp [decode,h,v,show 128 ≤ 256-d by omega,show 256-(256-d)=d by omega]

def straight (p : Block) := p.flatMap bytes ++ [0xc3]

def loopBytes (p b s : Block) : List UInt8 :=
  p.flatMap bytes ++ b.flatMap bytes ++ [0xe2,UInt8.ofNat (256-(size b+2))] ++ straight s

def copyBytes (xs : List UInt8) := [0xf3,0xa4,0xc3] ++ xs

def after (b : Block) : Nat → Nat → Nat
  | 0, a => a
  | t+1, a => after b t (next b a)

-- Successful executions of the structured raw grammar. A target supplies
-- only the output length at entry. No data, flags or calls from the host.
inductive Produces (fuel : Nat) : List UInt8 → List Nat → Prop where
  | copy (data : List UInt8) (room : data.length+2 ≤ fuel) :
      Produces fuel (copyBytes data) (data.map UInt8.toNat)
  | flat (b : Block) (time : b.length+1 ≤ fuel) :
      Produces fuel (straight b) (output b 0)
  | loop (p b s : Block) (t : Nat) (xs : List Nat)
      (disp : size b + 2 ≤ 128) (positive : t > 0)
      (time : p.length + t*(b.length+1) + s.length + 1 ≤ fuel)
      (exit : counter xs.length t = 0)
      (out : output p 0 ++ iterations b t (next p 0) ++
        output s (after b t (next p 0)) = xs) :
      Produces fuel (loopBytes p b s) xs

theorem relax (fuel : Nat) (code : List UInt8) (xs : List Nat)
    (h : Produces fuel code xs) : Run xs fuel code.length := by
  cases h with
  | copy data room =>
    have e := Run.literal (target := data.map UInt8.toNat) (fuel := fuel) (by simpa using room)
    have len : (copyBytes data).length = (data.map UInt8.toNat).length + 3 := by
      simp [copyBytes]
    rw [len]; exact e
  | flat b t =>
    have e := Run.flat (target := output b 0) b rfl t
    simpa [straight,size] using e
  | loop p b s t xs d pos time ex out =>
    have e := Run.loop p b s _ t d pos time ex out
    have len : (loopBytes p b s).length = size p + size b + size s + 3 := by
      simp [loopBytes,straight,size]; omega
    rw [len]; exact e

-- Strong enough to certify a ramp or constant even when no change of
-- successive differences can be found.
theorem shortNext (b : Block) (a : Nat) (h : size b < writes b + 2) : next b a = a := by
  induction b with
  | nil => rfl
  | cons o xs ih =>
    have le := (blockCost xs).1
    unfold size at h le
    cases o <;> simp only [List.flatMap_cons,List.length_append,bytes,List.length_cons,
      List.length_nil,writes] at h
    · exact ih (by unfold size; omega)
    all_goals omega

theorem zeroIter (b : Block) (n : Nat) (small : size b < writes b + 2) :
    ∀ x ∈ iterations b n 0, x = 0 := by
  induction n with
  | zero => simp [iterations]
  | succ n ih =>
    rw [iterations,shortNext b 0 small]
    intro x hx
    rcases List.mem_append.mp hx with l|r
    · exact (blockCost b).2 (by omega) 0 _ l
    · exact ih x r

def Nonzero (xs : List Nat) := ∃ x ∈ xs, x ≠ 0

def floorCost (xs : List Nat) (charge : Nat) :=
  min (xs.length+1+charge) (4+charge)

theorem genericFloor (xs : List Nat) (fuel cost charge : Nat)
    (space : xs.length+2 ≤ fuel) (bounded : fuel < modulus)
    (price : charge = 0 ∨ (charge = 2 ∧ Nonzero xs))
    (run : Run xs fuel cost) : floorCost xs charge ≤ cost := by
  unfold floorCost
  have hn : xs.length < modulus := by omega
  cases run with
  | literal _ => omega
  | many _ t u ht later tm x y =>
    exact (noSecond _ t u hn ht later (by omega) x y).elim
  | flat b out tm =>
    have len := count b 0
    rw [out] at len
    have h := (blockCost b).1
    rcases price with z|⟨c,x,hx,nz⟩
    · omega
    by_cases big : writes b + 2 ≤ size b
    · omega
    rw [← out] at hx
    exact (nz ((blockCost b).2 (by omega) 0 x hx)).elim
  | loop p b s al t d pos tm ex out =>
    rw [Nat.mul_add,Nat.mul_one] at tm
    have eq := fall _ t hn pos (by omega) ex
    subst t
    have len := congrArg List.length out
    simp only [List.length_append, count, iterLength] at len
    have cp := (blockCost p).1
    have cb := (blockCost b).1
    have cs := (blockCost s).1
    rcases partition _ _ _ _ pos len with empty|active
    · omega
    rcases price with z|⟨c,x,hx,nz⟩
    · omega
    by_cases big : 6 ≤ size p + size b + size s + 3
    · omega
    have left : output p 0 = [] := List.eq_nil_of_length_eq_zero (by rw [count,active.2.1])
    have right : output s al = [] := List.eq_nil_of_length_eq_zero (by rw [count,active.2.2])
    rw [left,right,List.nil_append,List.append_nil,shortNext p 0 (by omega)] at out
    rw [← out] at hx
    exact (nz (zeroIter b xs.length (by omega) _ hx)).elim

-- Generic recursive proof composition. Revisiting a node after learning a
-- new bound is sound only when every child covers its stated region.
inductive Tree (α : Type) where
  | leaf (region : α → Prop) (lower : Nat)
  | split (region : α → Prop) (left right : Tree α)

def Tree.region {α} : Tree α → α → Prop
  | .leaf r _ => r
  | .split r _ _ => r

def Tree.bound {α} : Tree α → Nat
  | .leaf _ l => l
  | .split _ x y => min x.bound y.bound

def Tree.valid {α} (cost : α → Nat) : Tree α → Prop
  | .leaf r l => ∀ a, r a → l ≤ cost a
  | .split r x y => (∀ a, r a → x.region a ∨ y.region a) ∧ x.valid cost ∧ y.valid cost

theorem Tree.sound {α} (cost : α → Nat) (t : Tree α) (h : t.valid cost)
    (a : α) (m : t.region a) : t.bound ≤ cost a := by
  induction t with
  | leaf r l => exact h a m
  | split r x y ix iy =>
    rw [Tree.bound]
    rcases h.1 a m with l|r
    · exact Nat.le_trans (Nat.min_le_left _ _) (ix h.2.1 l)
    · exact Nat.le_trans (Nat.min_le_right _ _) (iy h.2.2 r)

end TinyProof

namespace TinyProof

-- Cost dominance is local to a block with the same entry and exit.
-- Re-encoding the displacement after a shortening is required.
theorem suffixDominance (x y z : Block) (h : Same x y)
    (cheaper : size y ≤ size x) (faster : y.length ≤ x.length) :
    Same (x++z) (y++z) ∧ size (y++z) ≤ size (x++z) ∧
    (y++z).length ≤ (x++z).length := by
  refine ⟨congruent x y z h, ?_, ?_⟩
  · unfold size at *
    simp only [List.flatMap_append,List.length_append]
    omega
  · simp only [List.length_append]
    omega

-- A separate execution environment must supply its own simulation and
-- coverage facts. No native result follows just from the grammar.
structure Contract (σ : Type) where
  load : List UInt8 → σ → Prop
  step : σ → σ → Prop
  finalOutput : σ → List Nat → Prop
  charge : List UInt8 → Nat
  fuel : Nat

inductive Trace {σ : Type} (m : Contract σ) : Nat → σ → σ → Prop where
  | done (x : σ) : Trace m 0 x x
  | more {x y z : σ} {t : Nat} (step : m.step x y) (tail : Trace m t y z) :
      Trace m (t+1) x z

def Success {σ : Type} (m : Contract σ) (code : List UInt8) (target : List Nat) :=
  ∃ start stop ticks, m.load code start ∧ Trace m ticks start stop ∧
    ticks ≤ m.fuel ∧ m.finalOutput stop target

theorem transfer {σ : Type} (m : Contract σ) (target : List Nat) (limit : Nat)
    (simulation : ∀ p, Success m p target → Produces m.fuel p target)
    (account : ∀ p, p.length ≤ m.charge p)
    (lower : ∀ cost, Run target m.fuel cost → limit ≤ cost) :
    ∀ p, Success m p target → limit ≤ m.charge p := by
  intro p hp
  exact Nat.le_trans (lower _ (relax _ _ _ (simulation p hp))) (account p)

end TinyProof
