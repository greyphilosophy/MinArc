import proofs.ArithmeticLanes

namespace MinArc.ArithmeticCoder.X86.Linked
open Machine

def putArg (events : List Event) :=
  match events with
  | e::_ => decide (e.arg = 1)
  | [] => false

def drain (b : Bool) (z : Nat) : Nat → List Bool
  | 0 => []
  | n+1 =>
    let s := emit_loop.run {bp := b.toNat ^^^ 1,r12 := 24,pending := z}
    putArg s.calls :: (if s.pc = emit_loop.start then drain b s.pending n else [])

theorem drain_eq (b : Bool) (z : Nat) (w : z < W64) :
    drain b z z = List.replicate z (!b) := by
  induction z with
  | zero => rfl
  | succ n ih =>
    have step := emit_loop_code b.toNat (n+1)
    have c := congrArg (fun t => t.2.2.2.2.2) step
    have p := congrArg Prod.fst step
    have k := congrArg (fun t => t.2.2.2.2.1) step
    dsimp only at c p k
    have r := (pending_decreases _ w (Nat.succ_pos _)).1
    rw [drain,c,p,k,r,Nat.add_sub_cancel,List.replicate_succ]
    have bit : putArg [⟨put_entry.start,24,b.toNat ^^^ 1,1,n+1⟩] = !b := by cases b <;> rfl
    rw [bit]
    have loc : emit_loop.start = 0x402530 := rfl
    rw [loc]
    cases n with
    | zero => rfl
    | succ n =>
      rw [if_pos (by simp), ih (by omega)]

def issue (b : Bool) (z : Nat) :=
  let t := emit_first.run {si := b.toNat,pending := z}
  putArg t.calls :: (if t.pc = emit_pad.start then drain b t.pending z else [])

theorem issue_eq (b : Bool) (z : Nat) (w : z < W64) : issue b z = emit b z := by
  have step := emit_first_code b.toNat z
  have c := congrArg (fun t => t.2.2.2.2.2) step
  have p := congrArg Prod.fst step
  have k := congrArg (fun t => t.2.2.2.2.1) step
  dsimp only at c p k
  unfold issue emit
  dsimp only
  rw [c,p,k,drain_eq b z w]
  have bit : putArg [⟨put_entry.start,24,b.toNat,1,z⟩] = b := by cases b <;> rfl
  rw [bit]
  cases z with
  | zero => rfl
  | succ n => simp

/-- Lookup the actual byte selected by the getter and consume one bit. -/
def fetch (buf : List (BitVec 8)) (p : Nat) :=
  (buf[p/8]?).map fun v => decide (readNext p 0 v.toNat = 1)

theorem fetch_eq (buf : List (BitVec 8)) (p : Nat) :
    fetch buf p = (buf.flatMap unpackByte)[p]? := by
  rw [← getBit_ok]
  unfold fetch getBit
  cases buf[p/8]? with
  | none => rfl
  | some v => simp [bit_load p 0 v.toNat (by decide),BitVec.testBit_toNat]

theorem get_one (buf : List (BitVec 8)) (p : Nat) (v : BitVec 8)
    (in_buf : buf[p/8]? = some v) (w : p < W64) :
    let t := get_step.run (get_head.run (reader p (buf.length*8) (p+1) 0 v.toNat))
    t.reads = [p/8] ∧ some (decide (t.ax = 1)) = (buf.flatMap unpackByte)[p]? := by
  have r := get_step_code p (buf.length*8) (p+1) 0 v.toNat
  have a := congrArg (fun t => t.2.2.2.1) r
  have i := congrArg (fun t => t.2.2.1) r
  dsimp only at a i
  have t : (0+p/2^3)%W64 = p/8 := by rw [Nat.mod_eq_of_lt (by omega),Nat.zero_add]
  rw [t] at i
  refine ⟨i,?_⟩
  rw [← fetch_eq]
  unfold fetch
  rw [in_buf]
  exact congrArg (fun x => some (decide (x = 1))) a

theorem final_returns (s : CPU) :
    (emit_pad.run s).pc = emit_loop.start ∧
    (emit_ret.run s).pc = 0 ∧ (get_ret.run s).pc = 0 ∧
    (put_ret.run s).pc = 0 ∧ (check_ret.run s).pc = 0 ∧
    (get_empty.run s).ax = 0 ∧ (get_empty.run s).pc = 0 ∧
    (put_empty.run s).pc = 0 := by
  exact ⟨rfl,rfl,rfl,rfl,rfl,rfl,rfl,rfl⟩

end MinArc.ArithmeticCoder.X86.Linked
