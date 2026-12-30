import proofs.Frontier
import proofs.TransformBytes

/-!
An independent executable check for small pages. Unlike the abstract
frontier ledger, this enumerates the concrete instruction menu in Lean.
It needs the input bytes and proposed winner but no Python search trace.
-/
namespace MinArc.TransformPage
open TransformBytes

deriving instance DecidableEq for Op

def lags := [1,2,4,8,16,27,32,64]
def menu : List Op :=
  lags.map Op.delta ++ lags.map Op.xorLag ++
    [.complement,.reverseBits,.zigzag,.unzigzag,.gray,.ungray]

def legal (p : List Op) (d : Nat) : Prop :=
  p.length ≤ d ∧ ∀ op ∈ p, op ∈ menu

def cost (xs : Bytes) (p : List Op) :=
  1 + p.length + quote xs.length (run p xs)

def proved (xs : Bytes) (p : List Op) (d lo hi : Nat) : Prop :=
  legal p d ∧ cost xs p = hi ∧ restore p (run p xs) = xs ∧
    ∀ q, legal q d → lo ≤ cost xs q

-- A subtree costs at least the bytes already paid. If this is not enough
-- to certify lo, check the stopping price and every one-step continuation.
def covers (ys : Bytes) (paid lo : Nat) : Nat → Bool
  | 0 => decide (lo ≤ paid + quote ys.length ys)
  | d+1 => decide (lo ≤ paid + quote ys.length ys) &&
      (decide (lo ≤ paid + 1) ||
       menu.all fun op => covers (forward op [] ys) (paid+1) lo d)

theorem covered {ys : Bytes} {paid lo d : Nat}
    (h : covers ys paid lo d = true) (q : List Op) (ok : legal q d) :
    lo ≤ paid + q.length + quote ys.length (run q ys) := by
  induction d generalizing q ys paid with
  | zero =>
    have len : q.length = 0 := Nat.eq_zero_of_le_zero ok.1
    have := List.eq_nil_of_length_eq_zero len
    subst q
    simpa [covers, run] using h
  | succ d ih =>
    simp only [covers, Bool.and_eq_true, Bool.or_eq_true, decide_eq_true_eq,
      List.all_eq_true] at h
    cases q with
    | nil => simpa [run] using h.1
    | cons a q =>
      have mem := ok.2 a (List.mem_cons_self ..)
      have tail : legal q d := by
        refine ⟨Nat.le_of_succ_le_succ ok.1, fun op hm => ok.2 op (List.mem_cons_of_mem a hm)⟩
      rcases h.2 with done | more
      · rw [List.length_cons]
        omega
      · have bound := ih (more a mem) q tail
        rw [forwardLength] at bound
        rw [List.length_cons, run]
        omega

def check (xs : Bytes) (p : List Op) (d lo hi : Nat) :=
  decide (p.length ≤ d) && p.all (fun op => menu.contains op) &&
  decide (cost xs p = hi) && covers xs 1 lo d

theorem sound {xs : Bytes} {p : List Op} {d lo hi : Nat}
    (h : check xs p d lo hi = true) : proved xs p d lo hi := by
  simp only [check, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true,
    List.contains_iff_mem] at h
  exact ⟨h.1.1, h.1.2, restoreRun p xs, covered h.2⟩

theorem minimum {xs : Bytes} {p : List Op} {d k : Nat}
    (h : proved xs p d k k) :
    legal p d ∧ ∀ q, legal q d → cost xs p ≤ cost xs q := by
  rw [h.2.1]
  exact ⟨h.1, h.2.2.2⟩

-- Instantiate the two-sided reachability result with the finite menu.
abbrev Instr := {op : Op // op ∈ menu}
def fwd (xs : Bytes) (op : Instr) := forward op.val [] xs
def rev (xs : Bytes) (op : Instr) := backward op.val [] xs

theorem reach (x y : Bytes) (l r k : Nat) :
    (∃ p : List Instr, p.length ≤ l+r ∧ p.length ≤ k ∧ Frontier.run fwd x p = y) ↔
    (∃ u v : List Instr, u.length ≤ l ∧ v.length ≤ r ∧ u.length + v.length ≤ k ∧
      Frontier.run fwd x u = Frontier.run rev y v) :=
  Frontier.meetIff fwd rev (fun _ _ => backwardForward _ _ _)
    (fun _ _ => forwardBackward _ _ _) x y l r k

#print axioms sound
#print axioms minimum
#print axioms reach
end MinArc.TransformPage
