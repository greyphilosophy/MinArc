import proofs.Primitives

namespace MinArc.V1.Abstraction

abbrev Action := Option State → Option State

/-- The witness is erased. Running a block never constructs its unrolling. -/
def Implements (f : Action) (n : Nat) : Prop :=
  ∃ fs : List Frame, fs.length = n ∧ ∀ p, f (exec p) = exec (context fs p)

structure Block where
  run : Action
  steps : Nat
  sound : Implements run steps

def atom (f : Frame) : Action :=
  match f with
  | .byte b => fun s => s.map fun (x, st) => (b :: x, st)
  | .run n b => fun s => s.map fun (x, st) => (List.replicate n.toNat b ++ x, st)
  | .apply op _ _ _ => fun s => s.bind (step op)

def single (f : Frame) : Block := ⟨atom f, 1, by
  refine ⟨[f], rfl, fun p => ?_⟩
  change atom f (exec p) = exec (wrap f p)
  cases f with
  | byte b => exact (byte_exec b p).symm
  | run n b => exact (run_exec n b p).symm
  | apply op a b c => exact (exec_op op p a b c).symm⟩

def empty : Block := ⟨id, 0, ⟨[], rfl, fun _ => rfl⟩⟩

theorem compose {f g : Action} {n m : Nat}
    (a : Implements f n) (b : Implements g m) :
    Implements (fun s => g (f s)) (n + m) := by
  obtain ⟨xs, hx, ax⟩ := a
  obtain ⟨ys, hy, ay⟩ := b
  refine ⟨ys ++ xs, by simp [hx, hy, Nat.add_comm], fun p => ?_⟩
  dsimp only
  rw [ax, ay]
  simp [context]

def followedBy (a b : Block) : Block :=
  ⟨fun s => b.run (a.run s), a.steps + b.steps, compose a.sound b.sound⟩

def iterate (f : Action) : Nat → Action
  | 0 => id
  | n+1 => fun s => iterate f n (f s)

theorem iteration (b : Block) (n : Nat) :
    Implements (iterate b.run n) (n * b.steps) := by
  induction n with
  | zero => simpa [iterate, empty] using empty.sound
  | succ n ih =>
    rw [Nat.succ_mul, Nat.add_comm (n * b.steps)]
    exact compose (f := b.run) (g := iterate b.run n) b.sound ih

def times (b : Block) (n : Nat) : Block :=
  ⟨iterate b.run n, n * b.steps, iteration b n⟩

def finish : Option State → Option Bytes
  | some (x, []) => some x
  | _ => none

def restore (b : Block) (seed : Bytes) := finish (b.run (some (seed, [])))

theorem conservative (b : Block) :
    ∃ fs : List Frame, fs.length = b.steps ∧
      ∀ seed, restore b seed = decode (context fs (literal seed)) := by
  obtain ⟨fs, h, ok⟩ := b.sound
  refine ⟨fs, h, fun seed => ?_⟩
  change finish (b.run (exec (literal seed))) = _
  rw [ok]
  unfold decode
  cases exec (context fs (literal seed)) with
  | none => rfl
  | some s => rcases s with ⟨x, _ | st⟩ <;> rfl

-- A declared body costs two length bytes plus its code. A repeat costs six.
theorem repeat_wins (body count common : Nat) :
    common + (2 + body) + 6 < common + count * body ↔
      body + 8 < count * body := by omega

#print axioms conservative
#print axioms iteration
#print axioms repeat_wins
end MinArc.V1.Abstraction

namespace MinArc.V1.Abstraction

def sequence : List Block → Block
  | [] => empty
  | b :: bs => followedBy b (sequence bs)

def limit := 16777216

/-- Parse in execution order. All call targets have already been checked. -/
def readBody (defs : Array Block) (wire : Bytes) : Option Block := do
  let mut rest := wire
  let mut acc := []
  let mut total := 0
  for _ in [:wire.length] do
    if rest.isEmpty then break
    let b ← match rest with
      | 1 :: x :: _ => pure (single (.byte x))
      | 2 :: n :: x :: _ => pure (single (.run n x))
      | 20 :: i :: _ => defs[i.toNat]?
      | 21 :: i :: a :: b :: c :: d :: _ => do
        let count := fromLE [a,b,c,d]
        guard (count > 0)
        pure (times (← defs[i.toNat]?) count)
      | op :: _ => do
        guard (op.toNat < 20)
        if h : op ≠ 0 ∧ op ≠ 1 ∧ op ≠ 2 then
          pure (single (.apply op h.1 h.2.1 h.2.2))
        else failure
      | [] => failure
    rest := rest.drop (match rest.head! with
      | 1 | 20 => 2
      | 2 => 3
      | 21 => 6
      | _ => 1)
    total := total + b.steps
    guard (total ≤ limit)
    acc := b :: acc
  return sequence acc.reverse

/-- The outer reader handles magic and SHA-256. -/
def parse (data : ByteArray) : Option (Block × ByteArray) := do
  guard (data.size > 0)
  let n := data[0]!.toNat
  let mut pos := 1
  let mut defs := #[]
  for i in [:n+1] do
    guard (pos+2 ≤ data.size)
    let len := data[pos]!.toNat + 256 * data[pos+1]!.toNat
    pos := pos+2
    guard (pos+len ≤ data.size && len ≤ 1024)
    let b ← readBody defs (data.extract pos (pos+len)).data.toList
    guard (i == n || b.steps > 0)
    defs := defs.push b
    pos := pos+len
  return (← defs[n]?, data.extract pos data.size)

def unpack (data : ByteArray) : Option Bytes := do
  let (b, seed) ← parse data
  restore b seed.data.toList

theorem unpack_sound (data : ByteArray) (out : Bytes) (ok : unpack data = some out) :
    ∃ b seed fs, parse data = some (b, seed) ∧ fs.length = b.steps ∧
      decode (context fs (literal seed.data.toList)) = some out := by
  cases h : parse data with
  | none => simp [unpack, h] at ok
  | some pair =>
    obtain ⟨b, seed⟩ := pair
    obtain ⟨fs, count, eq⟩ := conservative b
    refine ⟨b, seed, fs, rfl, count, ?_⟩
    simpa [unpack, h, eq] using ok

#print axioms unpack_sound
end MinArc.V1.Abstraction
