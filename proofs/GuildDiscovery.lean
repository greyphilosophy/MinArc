import proofs.GuildOptimization
import proofs.GuildPredictive
import proofs.GuildBytes

namespace MinArc.Guild.Discovery

-- Aligned block indices, before removing duplicate samples. At least two slots.
def slot (last steps i : Nat) := last * i / steps

theorem coverage (last steps : Nat) (hs : 0 < steps) :
    slot last steps 0 = 0 ∧ slot last steps steps = last ∧
    ∀ i ≤ steps, slot last steps i ≤ last := by
  unfold slot
  refine ⟨by simp, Nat.mul_div_cancel last hs, ?_⟩
  intro i hi
  apply Nat.div_le_of_le_mul
  rw [Nat.mul_comm steps]
  exact Nat.mul_le_mul_left last hi

-- Offsets divisible by every tested word size preserve byte alignment.
theorem alignment (k : Nat) : (8192*k) % 4 = 0 ∧ (8192*k) % 2 = 0 := by omega

abbrev Image := Nat × Nat
def price (x : Image) := x.1 + x.2

-- A representative per terminal suffices even with different inverse sizes.
theorem nested {A : Type} (offers : A → List Image) (rep : A → Image)
    (valid : ∀ a, rep a ∈ offers a)
    (best : ∀ a x, x ∈ offers a → price (rep a) ≤ price x)
    (winner : A) (final : ∀ a, price (rep winner) ≤ price (rep a)) :
    rep winner ∈ offers winner ∧
    ∀ a x, x ∈ offers a → price (rep winner) ≤ price x :=
  ⟨valid winner, fun a x h => Nat.le_trans (final a) (best a x h)⟩

-- Canonicalization is safe before a common suffix. It need not equate readers.
theorem synthesize {A B : Type} (left right : A → A) (same : ∀ a, left a = right a)
    (suffix : A → B) (a : A) : suffix (left a) = suffix (right a) :=
  congrArg suffix (same a)

-- Extrapolation in the transformed byte domain, followed by an inverse.
def predict (f inv : UInt8 → UInt8) (a b : UInt8) :=
  inv (f a + f a - f b)

theorem grayFusion (a b : UInt8) :
    predict (Bytes.gray ∘ Bytes.gray) Bytes.unfoldTwo a b =
    predict Bytes.fold Bytes.unfoldTwo a b := by
  simp [predict, Bytes.gray_pair]

theorem oneTap (f inv : UInt8 → UInt8) (h : ∀ x, inv (f x) = x) (a b : UInt8) :
    inv (f a) = a ∧ (f a = f b ↔ a = b) := by
  refine ⟨h a, ⟨fun eq => ?_, fun eq => congrArg f eq⟩⟩
  simpa [h] using congrArg inv eq

-- Identical causal feature and mixer state give identical next state after
-- the recovered bit. No assumption of predictive accuracy is needed.
def steps {S : Type} (vote : S → UInt8) (learn : S → UInt8 → Bool → S)
    (s : S) (ys : List Bool) :=
  ys.foldl (fun h y => learn h (vote h) y) s

theorem synchronize {S : Type} (v w : S → UInt8) (h : ∀ s, v s = w s)
    (learn : S → UInt8 → Bool → S) (s : S) (ys : List Bool) :
    steps v learn s ys = steps w learn s ys := by rw [funext h]

-- Accumulate excess loss over the per-window oracle. Compare means by
-- multiplying the work penalty by the common number of observations.
def score (excess : List Nat) (work : Nat) := excess.sum + excess.length * work

theorem update (prior : List Nat) (loss oracle work : Nat) :
    score (prior ++ [loss - oracle]) work =
      score prior work + (loss - oracle) + work := by
  have add : (prior ++ [loss - oracle]).sum = prior.sum + (loss - oracle) := by
    induction prior with
    | nil => simp
    | cons x xs ih => simp [ih, Nat.add_assoc]
  simp [score, Nat.add_mul, add]
  omega

theorem penalty (xs : List Nat) (a b : Nat) (h : a ≤ b) :
    score xs a ≤ score xs b :=
  Nat.add_le_add_left (Nat.mul_le_mul_left _ h) _

-- Vote magnitude is 0.125 and 0.5 on agreement, or 1/64 and 1/16 on mismatch.
def vote64 (bit hit agrees : Bool) : Int :=
  let m : Int := (if hit then 4 else 1) * (if agrees then 8 else 1)
  if bit then m else -m

theorem confidence (b h : Bool) : vote64 b h true = 8 * vote64 b h false := by
  cases b <;> cases h <;> decide

-- Empirical calibration on an observed trial. At zero additional map cost
-- and unchanged prediction the estimate recovers the measured image delta.
def estimate (proposal prior actual packed extra unit : Int) :=
  proposal + (actual - prior) + packed + extra * unit

theorem calibrated (prior actual packed unit : Int) :
    estimate prior prior actual packed 0 unit = actual + packed := by
  unfold estimate
  simp
  omega

-- A minute costs one byte in the proposal queue. Final ELF pricing ignores
-- this tariff. A slower equal-size proposal cannot jump ahead.
theorem priority (bytes slow fast : Int) (h : fast ≤ slow) :
    60 * bytes + fast ≤ 60 * bytes + slow := by omega

end MinArc.Guild.Discovery
