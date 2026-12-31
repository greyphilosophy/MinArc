import Stateful
import Std

namespace Stateful

-- Slicing the actual execution keeps DL existential, never inferred from AL.
theorem slice (p : Program) (s : Registers) (n i k : Nat)
    (room : i+k ≤ n) :
    ∃ t, ((stream p s n).drop i).take k = stream p t k := by
  induction i generalizing n s with
  | zero => exact ⟨s,by simpa using shortStream p s k n (by omega)⟩
  | succ i ih =>
    cases n with
    | zero => omega
    | succ n => simpa [stream] using ih (advance p s) n (by omega)

def four (x y z w : UInt8) := (z-y)-(y-x) = (w-z)-(z-y)

theorem registers (p : Program) (s : Registers) (n i : Nat) (step x y z w : UInt8)
    (body : p.body = [.single .addAD,.single (.addD step)])
    (room : i+4 ≤ n) (obs : ((stream p s n).drop i).take 4 = [x,y,z,w]) :
    four x y z w := by
  obtain ⟨t,h⟩ := slice p s n i 4 room
  have eq (u : Registers) : advance p u = ⟨u.a+u.d,u.d+step⟩ := by
    unfold advance tick
    rw [body]
    rfl
  rw [h] at obs
  simp only [stream,eq,List.cons.injEq] at obs
  obtain ⟨rfl,rfl,rfl,rfl,_⟩ := obs
  unfold four
  bv_decide

def edge (delta v x y : UInt8) := y-x = delta ∨ y = v

theorem branch (p : Program) (s : Registers) (n i : Nat) (c : Cond)
    (delta test v x y : UInt8)
    (body : p.body = [.single (.alu (.add delta)),.single (.skip c test v)])
    (room : i+2 ≤ n) (obs : ((stream p s n).drop i).take 2 = [x,y]) :
    edge delta v x y := by
  obtain ⟨t,h⟩ := slice p s n i 2 room
  rw [h] at obs
  simp only [stream,List.cons.injEq] at obs
  obtain ⟨rfl,rfl,_⟩ := obs
  generalize advance p t = u
  have eq : (advance p u).a = u.a + delta ∨ (advance p u).a = v := by
    unfold advance tick
    rw [body]
    simp [seqRun,instruction,exec,bindRun,WideALU.step]
    split <;> simp
  unfold edge
  rcases eq with e|e
  · left; rw [e]; bv_decide
  · exact .inr e

theorem incompatible (d v a b c e f g : UInt8)
    (ab : edge d v a b) (ce : edge d v c e) (fg : edge d v f g)
    (outputs : b ≠ e ∧ b ≠ g ∧ e ≠ g)
    (deltas : b-a ≠ e-c ∧ b-a ≠ g-f ∧ e-c ≠ g-f) : False := by
  unfold edge at *
  rcases ab with h|h <;> rcases ce with j|j
  · exact deltas.1 (h.trans j.symm)
  · rcases fg with k|k
    · exact deltas.2.1 (h.trans k.symm)
    · exact outputs.2.2 (j.trans k.symm)
  · rcases fg with k|k
    · exact deltas.2.2 (j.trans k.symm)
    · exact outputs.2.1 (h.trans k.symm)
  · exact outputs.1 (h.trans j.symm)

-- A successful indexed load determines AL until the implicit store.
-- The optional compare and reset only affect the next address.
def lookupBody (d : UInt8) (limit : Option UInt8) : List Instr :=
  [.single .lookup,.single (.addD d)] ++
    match limit with
    | none => []
    | some k => [.single (.wrapD k)]

theorem loaded (p : Program) (s u : Registers) (ticks : Nat)
    (d : UInt8) (limit : Option UInt8) (body : p.body = lookupBody d limit)
    (ok : tick p s = some (u,ticks)) : u.a ∈ p.table := by
  unfold tick at ok
  rw [body] at ok
  cases rd : p.table[s.d.toNat]? with
  | none => cases limit <;> simp [lookupBody,seqRun,instruction,exec,rd,bindRun] at ok
  | some v =>
    have mem := List.mem_of_getElem? rd
    cases limit with
    | none =>
      simp [lookupBody,seqRun,instruction,exec,rd,bindRun] at ok
      rw [← ok.1]; exact mem
    | some k =>
      simp [lookupBody,seqRun,instruction,exec,rd,bindRun] at ok
      split at ok <;> simp at ok <;> rw [← ok.1] <;> exact mem

theorem tableValues (p : Program) (s : Registers) (n elapsed : Nat)
    (d : UInt8) (limit : Option UInt8) (body : p.body = lookupBody d limit)
    (ok : time p s n = some elapsed) :
    ∀ x ∈ stream p s n, x ∈ p.table := by
  induction n generalizing s elapsed with
  | zero => simp [stream]
  | succ n ih =>
    cases h : tick p s with
    | none => simp [time,h] at ok
    | some pair =>
      obtain ⟨u,t⟩ := pair
      cases rest : time p u n with
      | none => simp [time,h,rest] at ok
      | some v =>
        have eq : advance p s = u := by simp [advance,h]
        rw [stream,eq]
        intro x hx
        rcases List.mem_cons.mp hx with e|tail
        · subst x; exact loaded p s u t d limit body h
        · exact ih u v rest x tail

-- Linear check for the sorted distinct-byte evidence, even for all 256 values.
theorem distinctValues (xs : List UInt8)
    (h : rising 0 (xs.map fun x => [x]) = true) : xs.Nodup := by
  have nd := (unique _ _ h).1
  clear h
  induction xs with
  | nil => simp
  | cons x xs ih =>
    simp only [List.map_cons,List.nodup_cons] at nd ⊢
    exact ⟨fun m => nd.1 (List.mem_map.mpr ⟨x,m,rfl⟩),ih nd.2⟩

theorem tableFloor (p : Program) (s : Registers) (n elapsed : Nat)
    (d : UInt8) (limit : Option UInt8) (body : p.body = lookupBody d limit)
    (ok : time p s n = some elapsed)
    (values : List UInt8) (distinct : values.Nodup) (nonempty : 0 < values.length)
    (obs : ∀ v ∈ values, v ∈ stream p s n) :
    17 + values.length ≤ (image p).length := by
  have le := capacity values p.table distinct fun x hx =>
    tableValues p s n elapsed d limit body ok x (obs x hx)
  rw [charged,body]
  have t : p.table.isEmpty = false := by
    cases ht : p.table <;> simp_all
  rw [t]
  cases limit <;> simp [lookupBody,machine,encode] <;> omega

end Stateful
