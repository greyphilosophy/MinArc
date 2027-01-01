import proofs.ArithmeticRefinement
namespace MinArc.ArithmeticCoder.Machine

def send (e : EncState) : List (Nat × Bool) → EncState
  | [] => e
  | (p,b)::xs => send (write e p b) xs

def receive (d : DecState) : List Nat → List Bool × DecState
  | [] => ([],d)
  | p::ps =>
    let r := read d p
    let t := receive r.2 ps
    (r.1::t.1,t.2)

theorem send_ok (xs : List (Nat × Bool)) (e : EncState) (i : Inv e.lo e.hi)
    (v : ∀ a ∈ xs, ValidPair a) : send e xs = encodeAll e xs := by
  induction xs generalizing e with
  | nil => rfl
  | cons a xs ih =>
    obtain ⟨p,b⟩ := a
    have hp := (v (p,b) (by simp)).1
    rw [send, encodeAll, write_ok e p b i hp]
    exact ih _ (encStep_preserves_inv e p b i hp) (fun a h => v a (by simp [h]))

theorem receive_ok (xs : List Nat) (d : DecState) (i : Inv d.lo d.hi)
    (v : ∀ p ∈ xs, p ≤ QUARTER) : receive d xs = decodeAll d xs := by
  induction xs generalizing d with
  | nil => rfl
  | cons p xs ih =>
    obtain ⟨eq,j⟩ := read_ok d p i (v p (by simp))
    have r := ih _ j (fun a h => v a (by simp [h]))
    rw [eq] at r
    simp only [receive, r, eq, decodeAll]

def wire (xs : List (Nat × Bool)) := bytes (finishBits (send EncState.init xs))

theorem packed_roundtrip (xs : List (Nat × Bool)) (v : ∀ a ∈ xs, ValidPair a) :
    let d := DecState.init ((wire xs).flatMap unpackByte)
    let t := receive d (xs.map Prod.fst)
    t.1 = xs.map Prod.snd ∧ 2 ≤ t.2.rest.length ∧ t.2.rest.length ≤ 9 ∧
      t.2.rest.all (fun b => !b) = true := by
  have hp : ∀ p ∈ xs.map Prod.fst, p ≤ QUARTER := by
    intro p h
    obtain ⟨a,ha,rfl⟩ := List.mem_map.mp h
    exact (v a ha).1
  simp only [wire, bytes_ok, send_ok xs EncState.init inv_init v]
  rw [receive_ok _ _ inv_init hp]
  simpa using roundtrip_exact xs v

theorem loop_budget (n l h z : Nat) (bs : List Bool) :
    let r := loopEnc l h z bs n
    r.2.2.1 + r.2.2.2.length ≤ z + bs.length + n := by
  induction n generalizing l h z bs with
  | zero => exact Nat.le_refl _
  | succ n ih =>
    simp only [loopEnc]
    cases branch l h <;> simp only
    all_goals first | omega | apply Nat.le_trans (ih _ _ _ _)
    all_goals try simp only [emit,List.length_append,List.length_cons,List.length_replicate]
    all_goals omega

theorem write_budget (e : EncState) (p : Nat) (b : Bool) :
    let r := write e p b
    r.pending + r.emitted.length ≤ e.pending + e.emitted.length + 32 := by
  unfold write
  split
  · simp
  · exact loop_budget _ _ _ _ _

theorem budget (xs : List (Nat × Bool)) (e : EncState) :
    let r := send e xs
    r.pending + r.emitted.length ≤ e.pending + e.emitted.length + 32 * xs.length := by
  induction xs generalizing e with
  | nil => simp [send]
  | cons a xs ih =>
    obtain ⟨p,b⟩ := a
    simp only [send,List.length_cons]
    exact Nat.le_trans (ih _) (by have h := write_budget e p b; dsimp at h; omega)

theorem fits (xs : List (Nat × Bool)) (size : 32*xs.length + 41 < 2^64) :
    let e := send EncState.init xs
    e.pending + 1 < 2^64 ∧ (padToByte (finishBits e)).length < 2^64 := by
  have h := budget xs EncState.init
  simp only [EncState.init, List.length_nil, Nat.zero_add] at h
  obtain ⟨k,hk,eq⟩ := padToByte_append_zeros (finishBits (send EncState.init xs))
  dsimp only
  rw [eq]
  simp only [finishBits, emit, List.length_append, List.length_replicate, List.length_cons, EncState.init]
  omega


/-- Empty input is absorbing. A positive final remainder therefore rules
    out even a single zero-filled read, including within renormalization. -/
theorem empty_loop (n l h x : Nat) : (loopDec l h x [] n).rest = [] := by
  induction n generalizing l h x with
  | zero => rfl
  | succ n ih =>
    rw [loopDec]
    cases branch l h <;> simp [nextBit, ih]

theorem empty_read (d : DecState) (p : Nat) (h : d.rest = []) :
    (read d p).2.rest = [] := by
  unfold read
  split
  · exact h
  split
  · exact h
  simp only [h,empty_loop]

theorem empty_receive (ps : List Nat) (d : DecState) (h : d.rest = []) :
    (receive d ps).2.rest = [] := by
  induction ps generalizing d with
  | nil => exact h
  | cons p ps ih => exact ih _ (empty_read d p h)

def enough (d : DecState) : List Nat → Prop
  | [] => d.rest ≠ []
  | p::ps => d.rest ≠ [] ∧ enough (read d p).2 ps

theorem no_short (ps : List Nat) (d : DecState) (h : (receive d ps).2.rest ≠ []) :
    enough d ps := by
  induction ps generalizing d with
  | nil => exact h
  | cons p ps ih =>
    exact ⟨fun e => h (empty_receive (p::ps) d e), ih _ h⟩

theorem safe_input (xs : List (Nat × Bool)) (v : ∀ a ∈ xs, ValidPair a) :
    let stream := (wire xs).flatMap unpackByte
    32 < stream.length ∧ enough (DecState.init stream) (xs.map Prod.fst) := by
  have r := (packed_roundtrip xs v).2.1
  have h := no_short (xs.map Prod.fst) (DecState.init ((wire xs).flatMap unpackByte))
    (fun e => by rw [e] at r; simp at r)
  refine ⟨?_,h⟩
  have u : (DecState.init ((wire xs).flatMap unpackByte)).rest ≠ [] := by
    intro e
    have k := empty_receive (xs.map Prod.fst) _ e
    rw [k] at r; simp at r
  simp [DecState.init] at u
  simpa using u

def checkEnd (xs : List Bool) : Bool :=
  decide (2 ≤ xs.length) && decide (xs.length ≤ 9) && xs.all (!·)

theorem checkEnd_ok (xs : List Bool) :
    checkEnd xs = true ↔ 2 ≤ xs.length ∧ xs.length ≤ 9 ∧ ∀ b ∈ xs, b = false := by
  simp [checkEnd, and_assoc]


def closeBytes (e : EncState) :=
  bytes (e.emitted ++ emit (decide (e.lo / QUARTER = 1)) (e.pending+1) ++ List.replicate 32 false)

theorem close_ok (xs : List (Nat × Bool)) (v : ∀ a ∈ xs, ValidPair a) :
    closeBytes (send EncState.init xs) = wire xs := by
  unfold closeBytes wire finishBits
  rw [send_ok xs EncState.init inv_init v]
  have i := (encodeAll_preserves_inv xs EncState.init inv_init (fun a h => (v a h).1)).1
  have eq : (encodeAll EncState.init xs).lo / QUARTER = 1 ↔
      QUARTER ≤ (encodeAll EncState.init xs).lo := by unfold QUARTER; omega
  simp only [eq]

theorem capacity (xs : List (Nat × Bool)) (size : 32*xs.length + 41 < 2^64) :
    (wire xs).length * 8 < 2^64 := by
  have t := (fits xs size).2
  change (padToByte (finishBits (send EncState.init xs))).length < 2^64 at t
  rw [← bytes_ok] at t
  have len (buf : List (BitVec 8)) : (buf.flatMap unpackByte).length = buf.length * 8 := by
    induction buf with
    | nil => rfl
    | cons x xs ih =>
      rw [List.flatMap_cons,List.length_append,ih,List.length_cons]
      have h : (unpackByte x).length = 8 := by simp [unpackByte]
      omega
  rw [len] at t
  exact t

end MinArc.ArithmeticCoder.Machine
