import proofs.Witness

namespace MinArc.Splice
open MinArc.Witness

abbrev Bytes := List UInt8

-- A decoder consumes a local representation and leaves the remaining
-- bytes untouched. The header includes every selector and join byte.
def unpack (undo : Bytes → Option Bytes) (skip size : Nat) (wire : Bytes) :=
  (undo ((wire.drop skip).take size)).map (· ++ wire.drop (skip + size))

theorem roundTrip (undo : Bytes → Option Bytes) (header body original tail : Bytes)
    (localOK : undo body = some original) :
    unpack undo header.length body.length (header ++ body ++ tail) =
      some (original ++ tail) := by
  have len : header.length + body.length = (header ++ body).length := by simp
  unfold unpack
  rw [len, List.drop_left, List.append_assoc, List.drop_left, List.take_left, localOK]
  rfl

-- Here the single join byte *follows* the recoded prefix. Treat the
-- prefix and join together as the local body.
def wire (tag body join tail : Bytes) := tag ++ (body ++ join) ++ tail

theorem cheaper (tag body join original tail : Bytes) (fee : Nat) :
    (wire tag body join tail).length + fee < (original ++ tail).length ↔
      tag.length + body.length + join.length + fee < original.length := by
  simp only [wire, List.length_append]
  omega

-- The installed decoder can distinguish raw and wrapped descriptions.
-- No overhead is inferred from the sum type. The caller supplies all fees.
def language {X : Type} (read : Bytes → Option X)
    (restore : Bytes → Option Bytes) (fee : Nat) : Language (Bytes ⊕ Bytes) X where
  read := Sum.elim read (fun w => restore w >>= read)
  cost := Sum.elim List.length (fun w => w.length + fee)

theorem improve {X : Type} (read : Bytes → Option X) (x : X)
    (restore : Bytes → Option Bytes) (raw packed : Bytes) (fee : Nat)
    (ok : read raw = some x) (back : restore packed = some raw)
    (win : packed.length + fee < raw.length) :
    Valid (language read restore fee) x raw.length ∧
    ¬ Optimal (language read restore fee) x raw.length ∧
    ∀ o, Optimal (language read restore fee) x o →
      raw.length - (packed.length + fee) ≤ raw.length - o := by
  refine ⟨⟨.inl raw, ok, rfl⟩, counterexample ?_ win⟩
  exact ⟨.inr packed, show (restore packed >>= read) = some x by simp [back,ok], rfl⟩

-- The evidence boundary is explicit. Neither the arithmetic model nor
-- execution of the C++ decoder is an axiom of this development.
theorem calgaryPayload {X : Type} (read : Bytes → Option X) (x : X)
    (restore : Bytes → Option Bytes) (raw packed : Bytes)
    (ok : read raw = some x) (back : restore packed = some raw)
    (a : raw.length = 498866) (b : packed.length = 498860) :
    ¬ Optimal (language read restore 0) x 498866 ∧
    ∀ o, Optimal (language read restore 0) x o → 6 ≤ 498866 - o := by
  have h := (improve read x restore raw packed 0 ok back (by omega)).2
  rw [a,b] at h
  exact h

theorem threshold (chargedExtra : Nat) :
    1 + 2947 + 1 + 495911 + chargedExtra < 2955 + 495911 ↔ chargedExtra < 6 := by
  omega

-- Observed 32-bit range at the join. With no join byte the suffix
-- starts too low. A byte 0x48 followed by the first three suffix bytes fits.
def fits (code : Nat) := 1194561280 ≤ code ∧ code ≤ 1914183405

theorem joinMinimal :
    ¬ fits 0x30c4ec10 ∧ fits (0x48 * 2^24 + 0x30c4ec) ∧
    815800378 ≤ (0x30c4ec10 : Nat) ∧ (0x30c4ec10 : Nat) ≤ 847683408 := by
  unfold fits
  decide

-- A verified candidate wins only on a strict reduction. Ties preserve the incumbent.
def choose (decode : Bytes → Option Bytes) (data prior proposal : Bytes) :=
  if proposal.length < prior.length ∧ decode proposal = some data then proposal else prior

theorem safeChoice (decode : Bytes → Option Bytes) (data prior proposal : Bytes)
    (ok : decode prior = some data) :
    decode (choose decode data prior proposal) = some data ∧
    (choose decode data prior proposal).length ≤ prior.length ∧
    (decode proposal = some data →
      (choose decode data prior proposal).length = min prior.length proposal.length) := by
  unfold choose
  split
  · next h => exact ⟨h.2, Nat.le_of_lt h.1, fun _ => (Nat.min_eq_right (Nat.le_of_lt h.1)).symm⟩
  · next h =>
      refine ⟨ok, Nat.le_refl _, fun hp => ?_⟩
      exact (Nat.min_eq_left (Nat.le_of_not_gt (fun lt => h ⟨lt,hp⟩))).symm

end MinArc.Splice

namespace MinArc.Splice

def rankPrice (n k width cut : Nat) :=
  6 + k + (cut * width + 7) / 8 + (n - cut)

-- Dominance certificate for skipping every cut inside a constant-alphabet run.
theorem rightEndpoint (n k width i j : Nat) (order : i ≤ j)
    (limit : j ≤ n) (bits : width ≤ 8) :
    rankPrice n k width j ≤ rankPrice n k width i := by
  have bound := Nat.mul_le_mul_left (j-i) bits
  rw [Nat.sub_mul] at bound
  unfold rankPrice
  omega

theorem rawDominates (n k cut : Nat) (h : cut ≤ n) :
    n + 1 < rankPrice n k 8 cut := by
  unfold rankPrice
  omega

end MinArc.Splice

namespace MinArc.Splice
variable {S : Type}

-- The state can include the prefix trie, model weights and any shared
-- history. The two sides must advance on implicit as well as explicit bits.
def dropForced (force : S → Option Bool) (step : S → Bool → S) :
    S → List Bool → Option (List Bool)
  | _, [] => some []
  | s, b :: bs =>
    match force s with
    | none => (dropForced force step (step s b) bs).map (b :: ·)
    | some expected => if expected = b then dropForced force step (step s b) bs else none

def expand (force : S → Option Bool) (step : S → Bool → S) :
    Nat → S → List Bool → Option (List Bool × S × List Bool)
  | 0, s, rest => some ([], s, rest)
  | n+1, s, bits =>
    match force s, bits with
    | some b, _ =>
      (expand force step n (step s b) bits).map (fun r => (b :: r.1, r.2))
    | none, b :: tail =>
      (expand force step n (step s b) tail).map (fun r => (b :: r.1, r.2))
    | none, [] => none

theorem synchronized (force : S → Option Bool) (step : S → Bool → S)
    (s : S) (input coded tail : List Bool) (h : dropForced force step s input = some coded) :
    expand force step input.length s (coded ++ tail) =
      some (input, input.foldl step s, tail) := by
  induction input generalizing s coded with
  | nil =>
    simp [dropForced] at h
    subst coded
    rfl
  | cons b bs ih =>
    cases hf : force s with
    | none =>
      simp [dropForced, hf] at h
      obtain ⟨rest, hr, rfl⟩ := h
      simp [expand, hf, ih (step s b) rest hr]
    | some expected =>
      by_cases he : expected = b
      · subst expected
        simp [dropForced, hf] at h
        simp [expand, hf, ih (step s b) coded h]
      · simp [dropForced, hf, he] at h

end MinArc.Splice
