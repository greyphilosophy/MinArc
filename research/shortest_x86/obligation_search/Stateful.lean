import ALU

namespace Stateful

-- Only AL and DL survive a kernel boundary. AX scratch is initialized
-- before use, and no instruction consumes incoming flags or a counter.
structure Registers where
  a : UInt8
  d : UInt8
  deriving DecidableEq, Repr

inductive Cond where | eq | ne | below | aboveEq
structure Flags where
  zf : Bool
  cf : Bool

def cmp (a b : UInt8) : Flags := ⟨a == b, decide (a < b)⟩

def taken (f : Flags) : Cond → Bool
  | .eq => f.zf
  | .ne => !f.zf
  | .below => f.cf
  | .aboveEq => !f.cf

def jcc : Cond → UInt8
  | .eq => 116
  | .ne => 117
  | .below => 114
  | .aboveEq => 115

inductive Step where
  | alu (op : WideALU.Op)
  | setD (v : UInt8)
  | addD (v : UInt8)
  | addAD | xorAD | swap
  | skip (c : Cond) (test replacement : UInt8)
  | wrapD (limit : UInt8)
  | lookup
  | mul
  | high (bias : UInt16)
  | div (hi : UInt8)

def encode : Step → List UInt8
  | .alu op => [(WideALU.enc op).1,(WideALU.enc op).2]
  | .setD v => [178,v]
  | .addD v => [128,194,v]
  | .addAD => [0,208]
  | .xorAD => [48,208]
  | .swap => [134,208]
  | .skip c t v => [60,t,jcc c,2,176,v]
  | .wrapD k => [128,250,k,117,2,178,0]
  | .lookup => [138,4,19]
  | .mul => [246,226]
  | .high k => [246,226,102,5,k.toUInt8,(k >>> 8).toUInt8,136,224]
  | .div hi => [180,hi,246,242]

abbrev Result := Option (Registers × Nat)
def exec (table : List UInt8) (s : Registers) : Step → Result
  | .alu op => some (⟨WideALU.step s.a op,s.d⟩,1)
  | .setD v => some (⟨s.a,v⟩,1)
  | .addD v => some (⟨s.a,s.d+v⟩,1)
  | .addAD => some (⟨s.a+s.d,s.d⟩,1)
  | .xorAD => some (⟨s.a ^^^ s.d,s.d⟩,1)
  | .swap => some (⟨s.d,s.a⟩,1)
  | .skip c t v => if taken (cmp s.a t) c then some (s,2) else some (⟨v,s.d⟩,3)
  | .wrapD k => if taken (cmp s.d k) .ne then some (s,2) else some (⟨s.a,0⟩,3)
  | .lookup => table[s.d.toNat]?.map fun v => (⟨v,s.d⟩,1)
  | .mul => some (⟨s.a*s.d,s.d⟩,1)
  | .high k =>
    let ax := s.a.toUInt16*s.d.toUInt16+k
    some (⟨(ax >>> 8).toUInt8,s.d⟩,3)
  | .div hi =>
    let dividend := hi.toNat*256+s.a.toNat
    if s.d = 0 ∨ dividend/s.d.toNat ≥ 256 then none
    else some (⟨UInt8.ofNat (dividend/s.d.toNat),s.d⟩,2)

def bindRun (r : Result) (f : Registers → Result) : Result := do
  let (s,t) ← r
  let (u,v) ← f s
  pure (u,t+v)

def seqRun {α : Type} (f : Registers → α → Result) (s : Registers) : List α → Result
  | [] => some (s,0)
  | x::xs => bindRun (f s x) fun t => seqRun f t xs

inductive Instr where
  | single (op : Step)
  | inner (count : UInt8) (body : List Step)

def machine : Instr → List UInt8
  | .single op => encode op
  | .inner n body =>
    let code := body.flatMap encode
    [189,n,0,0,0] ++ code ++ [255,205,117,UInt8.ofNat (252-code.length)]

def repeatRun (table : List UInt8) (body : List Step) (s : Registers) : Nat → Result
  | 0 => some (s,0)
  | k+1 => bindRun (seqRun (exec table) s body) fun t =>
    bindRun (some (t,2)) fun u => repeatRun table body u k

def instruction (table : List UInt8) (s : Registers) : Instr → Result
  | .single op => exec table s op
  | .inner n body =>
    if n = 0 ∨ (body.flatMap encode).length > 124 then none
    else bindRun (some (s,1)) fun t => repeatRun table body t n.toNat

structure Program where
  init : List Step
  body : List Instr
  table : List UInt8

def image (p : Program) : List UInt8 :=
  let body := p.body.flatMap machine
  let main := p.init.flatMap encode ++ body ++ [170,226,UInt8.ofNat (253-body.length),195]
  let base := if p.table.isEmpty then [] else [72,141,29,UInt8.ofNat main.length,0,0,0]
  base ++ main ++ p.table

def start (p : Program) : Result :=
  if (p.body.flatMap machine).length > 125 ∨
     (p.init.flatMap encode).length+(p.body.flatMap machine).length+4 > 255 ∨
     p.table.length > 256 then none
  else bindRun (some (⟨0,0⟩,if p.table.isEmpty then 0 else 1))
    fun s => seqRun (exec p.table) s p.init

def tick (p : Program) (s : Registers) : Result :=
  bindRun (seqRun (instruction p.table) s p.body) fun t => some (t,2)

-- The deterministic completion at traps is for overapproximation only.
-- A witness additionally requires a successful time computation.
def advance (p : Program) (s : Registers) := ((tick p s).getD (s,0)).1

def stream (p : Program) (s : Registers) : Nat → List UInt8
  | 0 => []
  | n+1 => (advance p s).a :: stream p (advance p s) n

def time (p : Program) (s : Registers) : Nat → Option Nat
  | 0 => some 1
  | n+1 => do
    let (t,u) ← tick p s
    let v ← time p t n
    pure (u+v)

inductive Produces (fuel : Nat) : List UInt8 → List UInt8 → Prop
  | literal (xs : List UInt8) (room : xs.length+2 ≤ fuel) :
      Produces fuel ([243,164,195]++xs) xs
  | kernel (p : Program) (s : Registers) (n setup elapsed : Nat)
      (pos : n > 0) (fits : n < 2^64) (entry : start p = some (s,setup))
      (ok : time p s n = some elapsed) (room : setup+elapsed ≤ fuel) :
      Produces fuel (image p) (stream p s n)

theorem lengthStream (p : Program) (s : Registers) (n : Nat) :
    (stream p s n).length = n := by
  induction n generalizing s with
  | zero => rfl
  | succ n ih => simp [stream,ih]

theorem shortStream (p : Program) (s : Registers) (k n : Nat) (h : k ≤ n) :
    (stream p s n).take k = stream p s k := by
  induction k generalizing s n with
  | zero => simp [stream]
  | succ k ih =>
    cases n with
    | zero => omega
    | succ n => simp [stream,ih _ _ (show k ≤ n by omega)]

def Window (xs : List UInt8) (a : UInt8) (k : Nat) (w : List UInt8) :=
  ∃ i : Nat, xs[i]? = some a ∧ i+1+k ≤ xs.length ∧ (xs.drop (i+1)).take k = w

theorem future (p : Program) (a : UInt8) (k : Nat) (w : List UInt8)
    (n : Nat) (s : Registers) (h : Window (stream p s n) a k w) :
    ∃ d : UInt8, stream p ⟨a,d⟩ k = w := by
  obtain ⟨i,v,l,e⟩ := h
  rw [lengthStream] at l
  induction i generalizing n s with
  | zero =>
    cases n with
    | zero => omega
    | succ n =>
      simp [stream] at v
      refine ⟨(advance p s).d,?_⟩
      rw [← v]
      simp only [stream,List.drop_succ_cons,List.drop_zero] at e
      exact (shortStream p (advance p s) k n (by omega)).symm.trans e
  | succ i ih =>
    cases n with
    | zero => omega
    | succ n =>
      exact ih n (advance p s) (by simpa [stream] using v) (by omega)
        (by simpa [stream] using e)

theorem capacity {α : Type} [DecidableEq α] (xs ys : List α)
    (distinct : xs.Nodup) (contained : ∀ x ∈ xs, x ∈ ys) : xs.length ≤ ys.length := by
  induction xs generalizing ys with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨fresh,rest⟩ := List.nodup_cons.mp distinct
    have mem := contained x (by simp)
    have small := ih (ys.erase x) rest (by
      intro y hy
      apply (List.mem_erase_of_ne (show y ≠ x by intro e; subst y; contradiction)).2
      exact contained y (by simp [hy]))
    rw [List.length_erase_of_mem mem] at small
    have pos := List.length_pos_of_mem mem
    simp only [List.length_cons]
    omega

theorem exclude (xs code : List UInt8) (fuel : Nat) (run : Produces fuel code xs)
    (a : UInt8) (k : Nat) (ws : List (List UInt8)) (distinct : ws.Nodup)
    (seen : ∀ w ∈ ws, Window xs a k w) (many : ws.length > 256) :
    xs.length+3 ≤ code.length := by
  cases run with
  | literal => simp
  | kernel p s n _ _ _ _ _ _ _ =>
    let choices := (List.range 256).map fun d => stream p ⟨a,UInt8.ofNat d⟩ k
    have h := capacity ws choices distinct (by
      intro w hw
      obtain ⟨d,v⟩ := future p a k w n s (seen w hw)
      exact List.mem_map.mpr ⟨d.toNat,List.mem_range.mpr (UInt8.toNat_lt d),by simpa using v⟩)
    simp [choices] at h
    omega

theorem floor (xs code : List UInt8) (fuel : Nat) (run : Produces fuel code xs) :
    min (xs.length+3) 4 ≤ code.length := by
  cases run with
  | literal => simp; omega
  | kernel p s n _ _ _ _ _ _ _ =>
    simp only [image,List.length_append,List.length_cons,List.length_nil]
    omega

-- Every witness includes init, loop control, RET, addressing and table.
theorem charged (p : Program) :
    (image p).length = (p.init.flatMap encode).length +
      (p.body.flatMap machine).length + 4 + p.table.length +
      (if p.table.isEmpty then 0 else 7) := by
  unfold image
  split <;> simp <;> omega


-- Linear-size distinctness certificate. Equal windows necessarily have
-- equal ranks. This direction needs no assumption about window lengths.
def rank (w : List UInt8) := w.foldl (fun n b => n*256+b.toNat) 0

def rising (lo : Nat) : List (List UInt8) → Bool
  | [] => true
  | w::ws => decide (lo ≤ rank w) && rising (rank w + 1) ws

theorem unique (lo : Nat) (ws : List (List UInt8)) (ok : rising lo ws = true) :
    ws.Nodup ∧ ∀ w ∈ ws, lo ≤ rank w := by
  induction ws generalizing lo with
  | nil => simp
  | cons w ws ih =>
    simp only [rising,Bool.and_eq_true,decide_eq_true_eq] at ok
    obtain ⟨nd,all⟩ := ih _ ok.2
    refine ⟨List.nodup_cons.mpr ⟨?_,nd⟩,?_⟩
    · intro h
      have := all w h
      omega
    · intro v h
      rcases List.mem_cons.mp h with rfl|m
      · exact ok.1
      have := all v m
      omega


-- Reuse a learned zero-start orbit cover only after paying for extra
-- instructions, setup and data. Hidden state is unrestricted above it.
theorem stepSize (op : Step) : 2 ≤ (encode op).length := by
  cases op <;> simp [encode]

theorem instrSize (i : Instr) : 2 ≤ (machine i).length := by
  cases i with
  | single op => exact stepSize op
  | inner => simp [machine]

theorem simple (R : UInt8 → UInt8 → Prop) (cover : WideALU.Covers R)
    (p : Program) (s : Registers) (setup : Nat) (entry : start p = some (s,setup))
    (cheap : (image p).length < 8) :
    (advance p s).a = (advance p (advance p s)).a ∨
    R (advance p s).a (advance p (advance p s)).a := by
  rcases p with ⟨init,body,table⟩
  rw [charged] at cheap
  cases table with
  | cons => simp at cheap; omega
  | nil =>
    simp only [List.isEmpty_nil, ↓reduceIte,List.length_nil] at cheap
    cases body with
    | nil =>
      left
      rfl
    | cons op rest =>
      have bound := instrSize op
      simp only [List.flatMap_cons,List.length_append] at cheap
      cases init with
      | cons x xs =>
        have := stepSize x
        simp only [List.flatMap_cons,List.length_append] at cheap
        omega
      | nil =>
        cases rest with
        | cons x xs =>
          have := instrSize x
          simp only [List.flatMap_cons,List.length_append] at cheap
          omega
        | nil =>
          simp only [List.flatMap_nil,List.length_nil] at cheap
          have h : (machine op).length ≤ 3 := by omega
          have st : s = ⟨0,0⟩ := by
            simp [start,show (machine op).length ≤ 125 by omega,show (machine op).length+4 ≤ 255 by omega,
              bindRun,seqRun] at entry
            exact entry.1.symm
          subst s
          cases op with
          | inner => simp [machine] at h
          | single op =>
            cases op with
            | alu o => exact .inr (cover o)
            | skip | high | wrapD | div => simp [machine,encode] at h
            | _ => left; rfl

theorem orbit (R : UInt8 → UInt8 → Prop) (cover : WideALU.Covers R)
    (xs code : List UInt8) (fuel : Nat) (run : Produces fuel code xs)
    (x y : UInt8) (rest : List UInt8) (out : xs = x::y::rest)
    (diff : x ≠ y) (bad : ¬ R x y) : min (xs.length+3) 8 ≤ code.length := by
  cases run with
  | literal => simp; omega
  | kernel p s n setup elapsed pos fits entry ok room =>
    by_cases cheap : (image p).length < 8
    · cases n with
      | zero => omega
      | succ n =>
        cases n with
        | zero => simp [stream] at out
        | succ n =>
          have h := simple R cover p s setup entry cheap
          simp only [stream,List.cons.injEq] at out
          rw [out.1,out.2.1] at h
          exact (h.elim diff bad).elim
    omega

end Stateful
