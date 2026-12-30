import Std
namespace WindowBound
abbrev Bytes := List UInt8

def occurs (k : Nat) (s v : Bytes) := ∃ i, i + k ≤ s.length ∧ (s.drop i).take k = v

def windows (k : Nat) (s : Bytes) :=
  (List.range (s.length + 1 - k)).map fun i => (s.drop i).take k

theorem distinctCount (xs ys : List Bytes) (nd : xs.Nodup) (sub : xs ⊆ ys) :
    xs.length ≤ ys.length := by
  induction xs generalizing ys with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨hx,hn⟩ := List.nodup_cons.mp nd
    have m := sub List.mem_cons_self
    have smaller : xs ⊆ ys.erase x := by
      intro a ha
      have e : a ≠ x := fun h => hx (h ▸ ha)
      exact (List.mem_erase_of_ne e).mpr (sub (List.mem_cons_of_mem x ha))
    have h := ih _ hn smaller
    rw [List.length_erase_of_mem m] at h
    have ne : ys ≠ [] := by intro e; simp [e] at m
    have pos : ys.length ≠ 0 := fun e => ne (List.length_eq_zero_iff.mp e)
    simp only [List.length_cons]
    omega

-- One step appends a block. Every interesting window wholly inside a
-- block must already occur in the program. For k >= 9 the scalar and
-- 4-periodic blocks have no such windows. The remaining blocks copy code.
def Good (k : Nat) (interesting : Bytes → Prop) (code piece : Bytes) :=
  ∀ v, interesting v → occurs k piece v → occurs k code v

def crossing (k : Nat) (a b : Bytes) :=
  (List.range (k-1)).map fun j => ((a ++ b).drop (a.length - (j+1))).take k

theorem append_cases {k : Nat} {a b v : Bytes} (h : occurs k (a++b) v) :
    occurs k a v ∨ occurs k b v ∨ v ∈ crossing k a b := by
  obtain ⟨i,hi,rfl⟩ := h
  rw [List.length_append] at hi
  by_cases left : i+k ≤ a.length
  · left
    refine ⟨i,left,?_⟩
    rw [List.drop_append_of_le_length (by omega : i ≤ a.length)]
    rw [List.take_append_of_le_length (by rw [List.length_drop]; omega : k ≤ (a.drop i).length)]
  by_cases right : a.length ≤ i
  · right; left
    obtain ⟨j,rfl⟩ := Nat.exists_eq_add_of_le right
    exact ⟨j,by omega,by rw [List.drop_append]⟩
  · right; right
    apply List.mem_map.mpr
    refine ⟨a.length - i - 1,List.mem_range.mpr (by omega),?_⟩
    simp only [show a.length - (a.length - i - 1 + 1) = i by omega]

theorem cover (k : Nat) (interesting : Bytes → Prop) (code : Bytes)
    (pieces : List Bytes) (ok : ∀ b ∈ pieces, Good k interesting code b) :
    ∃ extra : List Bytes, extra.length ≤ (pieces.length-1)*(k-1) ∧
      ∀ v, interesting v → occurs k pieces.flatten v → occurs k code v ∨ v ∈ extra := by
  induction pieces with
  | nil =>
    refine ⟨[],by simp,?_⟩
    intro v _ h
    obtain ⟨i,hi,e⟩ := h
    simp at hi
    simp at e
    subst v
    exact .inl ⟨0,by simp [hi.2],by simp [hi.2]⟩
  | cons x xs ih =>
    have first := ok x List.mem_cons_self
    cases xs with
    | nil =>
      refine ⟨[],by simp,?_⟩
      intro v hv h
      simp at h
      exact .inl (first v hv h)
    | cons a rest =>
      obtain ⟨extra,he,hprev⟩ := ih fun b hb => ok b (List.mem_cons_of_mem _ hb)
      refine ⟨crossing k x (a::rest).flatten ++ extra,?_,?_⟩
      · simp [crossing] at he ⊢
        rw [Nat.add_mul,Nat.one_mul]
        omega
      intro v hv h
      rw [List.flatten_cons] at h
      rcases append_cases h with h|h|h
      · exact .inl (first v hv h)
      · rcases hprev v hv h with h|h
        · exact .inl h
        · exact .inr (List.mem_append_right _ h)
      · exact .inr (List.mem_append_left _ h)

theorem bound (k : Nat) (interesting : Bytes → Prop) (code : Bytes)
    (pieces distinct : List Bytes)
    (ok : ∀ b ∈ pieces, Good k interesting code b)
    (nd : distinct.Nodup)
    (present : ∀ v ∈ distinct, interesting v ∧ occurs k pieces.flatten v) :
    distinct.length ≤ (code.length+1-k) + (pieces.length-1)*(k-1) := by
  obtain ⟨extra,he,h⟩ := cover k interesting code pieces ok
  have sub : distinct ⊆ windows k code ++ extra := by
    intro v hv
    obtain ⟨a,b⟩ := present v hv
    rcases h v a b with ⟨i,hi,e⟩|m
    · exact List.mem_append_left _ (List.mem_map.mpr ⟨i,List.mem_range.mpr (by omega),e⟩)
    · exact List.mem_append_right _ m
  have c := distinctCount _ _ nd sub
  simp only [List.length_append,windows,List.length_map,List.length_range] at c
  omega

theorem calgary (code pieces distinct) (interesting : Bytes → Prop)
    (ok : ∀ b ∈ pieces, Good 11 interesting code b)
    (nd : List.Nodup distinct)
    (present : ∀ v ∈ distinct, interesting v ∧ occurs 11 (List.flatten pieces) v)
    (measurement : distinct.length = 1975826) (budget : pieces.length ≤ 140287) :
    572976 ≤ code.length := by
  have := bound 11 interesting code pieces distinct ok nd present
  omega
end WindowBound

namespace WindowBound
def Novel (v : Bytes) := v.drop 4 ≠ v.take (v.length - 4)

-- Source blocks can start anywhere, even in the middle of an instruction.
theorem codeCopy (k offset count : Nat) (positive : 0 < k) (s : Bytes) :
    Good k Novel s ((s.drop offset).take count) := by
  rintro v _ ⟨i,h,rfl⟩
  rw [List.length_take,List.length_drop] at h
  refine ⟨offset+i,by omega,?_⟩
  rw [List.drop_take,List.drop_drop,List.take_take,Nat.min_eq_left (by omega : k ≤ count-i)]

theorem scalar (k : Nat) (large : 9 ≤ k) (s b : Bytes) (short : b.length ≤ 8) :
    Good k Novel s b := by
  rintro v _ ⟨i,h,_⟩
  omega

theorem repeated (k : Nat) (s b : Bytes)
    (period : b.drop 4 = b.take (b.length-4)) :
    Good k Novel s b := by
  rintro v hv ⟨i,h,rfl⟩
  apply False.elim
  apply hv
  rw [List.drop_take,List.drop_drop,Nat.add_comm i,← List.drop_drop,period,
      List.drop_take,List.take_take,List.length_take,List.length_drop,List.take_take]
  rw [Nat.min_eq_left (by omega : k-4 ≤ b.length-4-i),
      Nat.min_eq_left (by omega : k ≤ b.length-i),
      Nat.min_eq_left (by omega : k-4 ≤ k)]
end WindowBound

namespace WindowBound

-- A second contract for arbitrary instruction traces. Keep a list of
-- windows ever created in memory, output or registers. A write splits
-- the old value into a retained prefix and suffix around a replacement.
-- Reusing an earlier value, including a substring, costs no interior
-- windows. Actual machine-to-trace correspondence is a separate premise.
def Known (k : Nat) (seen : List Bytes) (s : Bytes) :=
  ∀ v, Novel v → occurs k s v → v ∈ seen

theorem initial (k : Nat) (s : Bytes) : Known k (windows k s) s := by
  rintro v _ ⟨i,h,e⟩
  exact List.mem_map.mpr ⟨i,List.mem_range.mpr (by omega),e⟩

theorem slice {k offset count : Nat} {seen : List Bytes} {s : Bytes}
    (pos : 0 < k) (h : Known k seen s) :
    Known k seen ((s.drop offset).take count) :=
  fun v hv hv' => h v hv (codeCopy k offset count pos s v hv hv')

theorem join {k : Nat} {seen : List Bytes} {a b : Bytes}
    (ha : Known k seen a) (hb : Known k seen b) :
    Known k (crossing k a b ++ seen) (a++b) := by
  intro v hv h
  rcases append_cases h with m|m|m
  · exact List.mem_append_right _ (ha v hv m)
  · exact List.mem_append_right _ (hb v hv m)
  · exact List.mem_append_left _ m

theorem extend {k : Nat} {seen : List Bytes} {s : Bytes}
    (h : Known k seen s) (extra : List Bytes) : Known k (extra++seen) s :=
  fun v hv m => List.mem_append_right _ (h v hv m)

-- This accounts for both ends of an arbitrary overwrite. Copy operations
-- use an empty 'new' list. An arbitrary computed word may supply all
-- its interior windows, even if some of those already occurred.
theorem edit {k : Nat} {seen new : List Bytes} {a b c : Bytes}
    (ha : Known k seen a) (hb : Known k (new++seen) b) (hc : Known k seen c) :
    ∃ fresh, fresh.length = new.length + 2*(k-1) ∧
      Known k (fresh ++ seen) ((a++b)++c) := by
  have t := join (join (extend ha new) hb) (extend (extend hc new) (crossing k a b))
  refine ⟨crossing k (a++b) c ++ (crossing k a b ++ new),?_,?_⟩
  · simp [crossing]; omega
  · simpa only [List.append_assoc] using t

-- A reusable certificate over any list of charged events. A boundary
-- costs k-1, a computed word of width W has at most W+1-k internal
-- windows (truncated at zero). No instruction whitelist is assumed.
inductive History (k : Nat) (code : Bytes) : Nat → List Bytes → Prop where
  | start : History k code 0 (windows k code)
  | step {paid cost : Nat} {seen fresh : List Bytes} :
      History k code paid seen → fresh.length ≤ cost →
      History k code (paid + cost) (fresh ++ seen)

theorem ledger {k paid : Nat} {code : Bytes} {seen : List Bytes}
    (trace : History k code paid seen) :
    seen.length ≤ code.length+1-k+paid := by
  induction trace with
  | start => simp [windows]
  | step _ cap ih =>
    rw [List.length_append]
    omega

theorem necessary {code output : Bytes} {paid : Nat} {seen distinct : List Bytes}
    (trace : History 11 code paid seen) (covered : Known 11 seen output)
    (nd : distinct.Nodup) (present : ∀ v ∈ distinct, Novel v ∧ occurs 11 output v)
    (d : distinct.length = 1975826) (short : code.length ≤ 572971) :
    1402865 ≤ paid := by
  have counted := distinctCount distinct seen nd fun v hv =>
    covered v (present v hv).1 (present v hv).2
  have := ledger trace
  omega

end WindowBound
