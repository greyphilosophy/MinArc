import Std

namespace GeneralX86

abbrev Bytes := List UInt8

-- Inclusion-exclusion used by rank/unrank. Ranges contain 251 neutral
-- bytes, one C3 and four STOS/MOVS opcodes, all disjoint.
def all (n : Nat) : Int := 256^n
def ret (n : Nat) : Int := 256^n - 255^n
def store (n : Nat) : Int := 256^n - 252^n
def both (n : Nat) : Int := 256^n - 255^n - 252^n + 251^n

theorem rankCounts (n : Nat) :
    all (n+1) = 256 * all n ∧
    ret (n+1) = 255 * ret n + all n ∧
    store (n+1) = 252 * store n + 4 * all n ∧
    both (n+1) = 251 * both n + store n + 4 * ret n := by
  simp only [all,ret,store,both,Int.pow_succ]
  omega

-- Rank blocks partition a parent interval even if some children have
-- no compatible completion. The zero-width block admits no rank.
theorem split (i size rest : Nat) (valid : i < size + rest) :
    i < size ∨ (size ≤ i ∧ i - size < rest) := by omega

theorem block (rank width count : Nat) (h : rank < width * count) :
    rank / width < count ∧ rank % width < width ∧
    rank % width + width * (rank / width) = rank := by
  have pos : 0 < width := Nat.pos_of_mul_pos_right (Nat.lt_of_le_of_lt (Nat.zero_le _) h)
  exact ⟨(Nat.div_lt_iff_lt_mul pos).mpr (by rw [Nat.mul_comm]; exact h),
         Nat.mod_lt rank pos, Nat.mod_add_div _ _⟩

-- OPEN may contain successes, including shorter ones. A bound can be
-- closed only if every such success is excluded below the witness.
inductive Status where | impossible | openCase | found

def Sound (works : Bytes → Prop) (verdict : Bytes → Status) :=
  (∀ p, verdict p = .impossible → ¬works p) ∧
  (∀ p, verdict p = .found → works p)

theorem minimum (works : Bytes → Prop) (v : Bytes → Status)
    (sound : Sound works v) (w : Bytes) (witness : v w = .found)
    (closed : ∀ p : Bytes, p.length < w.length → v p = .impossible) :
    works w ∧ ∀ p, works p → w.length ≤ p.length :=
  ⟨sound.2 w witness, fun p hp => Nat.le_of_not_lt (fun lt => sound.1 p (closed p lt) hp)⟩

-- Fuel and semantics remain fixed across a resume.
theorem resume (excluded : Nat → Prop) (lo cursor hi : Nat)
    (before : ∀ i, lo ≤ i → i < cursor → excluded i)
    (after : ∀ i, cursor ≤ i → i < hi → excluded i) :
    ∀ i, lo ≤ i → i < hi → excluded i := by
  intro i l h
  by_cases b : i < cursor
  · exact before i l b
  · exact after i (by omega) h

-- Success requires execution of a literal, unprefixed C3 in immutable
-- code. A nonempty output precludes stopping at entry.
structure Raw (code output : Bytes) : Prop where
  stop : 195 ∈ code
  entry : output ≠ [] → code.head? ≠ some 195

theorem rawBound (code output : Bytes) (h : Raw code output) (nz : output ≠ []) :
    2 ≤ code.length := by
  have stop := h.stop
  have entry := h.entry nz
  match code with
  | [] => simp at stop
  | [x] =>
    simp at stop
    simp [stop] at entry
  | _::_::_ => simp

-- The only two-byte successful tape programs producing nonempty
-- output start with a single-byte string emitter. A4/A5 read past the
-- end of the two-byte image, since RSI begins at offset three.
def stringByte (x : UInt8) : Prop := x=164 ∨ x=165 ∨ x=170 ∨ x=171

def single (op : UInt8) : Option Bytes :=
  if op = 170 then some [0] else if op = 171 then some [0,0,0,0] else none

structure Tape (code output : Bytes) : Prop extends Raw code output where
  stores : output ≠ [] → ∃ b ∈ code, stringByte b
  shortRun : ∀ x : UInt8, stringByte x → code = [x,195] → single x = some output

theorem tapeBound (code output : Bytes) (h : Tape code output) (nz : output ≠ [])
    (unusual : output ≠ [0] ∧ output ≠ [0,0,0,0]) : 3 ≤ code.length := by
  have l := rawBound _ _ h.toRaw nz
  have stop := h.stop
  have entry := h.entry nz
  obtain ⟨b,hb,hs⟩ := h.stores nz
  match code with
  | [] => simp at l
  | [_] => simp at l
  | [x,y] =>
    have hx : x ≠ 195 := by simpa using entry
    have hy : y = 195 := by simpa [Ne.symm hx,eq_comm] using stop
    subst y
    have hb' : b = x := by
      simp at hb
      rcases hb with e | e
      · exact e
      · subst b; simp [stringByte] at hs
    subst b
    have u := h.shortRun _ hs rfl
    unfold single at u
    split at u
    · exact False.elim (unusual.1 (Option.some.inj u).symm)
    · split at u
      · exact False.elim (unusual.2 (Option.some.inj u).symm)
      · contradiction
  | _::_::_::_ => simp

-- An independently executable fragment for the witnesses. Model the
-- 32-bit exchange, repeated little-endian low byte extraction and fuel.
-- The correspondence to the host interpreter remains an empirical test.
def lowBytes (rax : Nat) : Nat → Bytes
  | 0 => []
  | n+1 => UInt8.ofNat rax :: lowBytes (rax / 256) n

def exec (rax rcx : Nat) (emitted : Bytes) : Nat → Bytes → Option Bytes
  | 0, _ => none
  | _+1, 195::_ => some emitted
  | fuel+1, 145::rest =>
    exec (rcx % 2^32) (rax % 2^32) emitted fuel rest
  | fuel+1, 170::rest => exec rax rcx (emitted ++ lowBytes rax 1) fuel rest
  | fuel+1, 171::rest => exec rax rcx (emitted ++ lowBytes rax 4) fuel rest
  | fuel+1, 72::171::rest => exec rax rcx (emitted ++ lowBytes rax 8) fuel rest
  | _+1, _ => none

theorem witnesses :
    exec 0 1 [] 2 [170,195] = some [0] ∧
    exec 0 4 [] 2 [171,195] = some [0,0,0,0] ∧
    exec 0 1 [] 3 [145,170,195] = some [1] ∧
    exec 0 8 [] 2 [72,171,195] = some (List.replicate 8 0) := by decide

theorem minima :
    (∀ p : Bytes, Raw p [0] → [170,195].length ≤ p.length) ∧
    (∀ p : Bytes, Raw p [0,0,0,0] → [171,195].length ≤ p.length) ∧
    (∀ p : Bytes, Tape p [1] → [145,170,195].length ≤ p.length) ∧
    (∀ p : Bytes, Tape p (List.replicate 8 0) → [72,171,195].length ≤ p.length) := by
  refine ⟨fun p h => rawBound p _ h (by decide), fun p h => rawBound p _ h (by decide),
          fun p h => tapeBound p _ h (by decide) (by decide),
          fun p h => tapeBound p _ h (by decide) (by decide)⟩

end GeneralX86

namespace GeneralX86

-- The extra premise is supplied by the pinned two-byte flow/write audit.
-- It applies only to Intel-iced user mode with trapped exceptions and
-- port I/O, immutable fetch, and a private stack. Unlike Tape it imposes
-- no writer whitelist on programs longer than two bytes.
structure StrictRaw (code output : Bytes) : Prop extends Raw code output where
  short : ∀ x : UInt8, code = [x,195] → output ≠ [] → single x = some output

theorem strictLower (code output : Bytes) (h : StrictRaw code output)
    (nz : output ≠ []) (unusual : output ≠ [0] ∧ output ≠ [0,0,0,0]) :
    3 ≤ code.length := by
  have l := rawBound _ _ h.toRaw nz
  have stop := h.stop
  have entry := h.entry nz
  match code with
  | [] => simp at l
  | [_] => simp at l
  | [x,y] =>
    have hx : x ≠ 195 := by simpa using entry
    have hy : y = 195 := by simpa [Ne.symm hx,eq_comm] using stop
    subst y
    have u := h.short x rfl nz
    unfold single at u
    split at u
    · exact False.elim (unusual.1 (Option.some.inj u).symm)
    · split at u
      · exact False.elim (unusual.2 (Option.some.inj u).symm)
      · contradiction
  | _::_::_::_ => simp

theorem strictOne :
    exec 0 1 [] 3 [145,170,195] = some [1] ∧
    ∀ p : Bytes, StrictRaw p [1] → [145,170,195].length ≤ p.length :=
  ⟨by decide, fun p h => strictLower p _ h (by decide) (by decide)⟩

theorem strictCalgary (p data : Bytes) (size : data.length = 3141622)
    (ok : StrictRaw p data) : 3 ≤ p.length := by
  apply strictLower p data ok
  · intro x; simp [x] at size
  · constructor <;> intro x <;> simp [x] at size

end GeneralX86
