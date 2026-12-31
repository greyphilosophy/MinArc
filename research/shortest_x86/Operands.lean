import Std
namespace Operands
def frame (allocation scale : Nat) (last : Bool) : Option Bool :=
  if last then some false else if 0 < allocation ∧ allocation < scale then some true else none

theorem localNegative (n s : Nat) (hn : 0 < n) (hs : n < s) :
    frame n s false = some true := by simp [frame, hn, hs]

def slot (i : Nat) := 8*i+2
theorem symbolic (i : Nat) : slot i / 8 = i ∧ slot i % 8 = 2 := by unfold slot; omega

def relative (oldPC newPC displacement : Int) := displacement + oldPC - newPC
theorem target (a b d : Int) : b + relative a b d = a + d := by unfold relative; omega

def branch (pc skip : Nat) := pc + 2*skip
theorem landing (pc skip : Nat) : branch pc skip % 2 = pc % 2 := by unfold branch; omega

def context (history : List (Nat × Nat)) (op : Nat) :=
  (history.find? (fun e => e.1 == op)).map Prod.snd
theorem recent (h : List (Nat × Nat)) (op operand : Nat) :
    context ((op,operand)::h) op = some operand := by simp [context,List.find?]

def mix (p k : Nat) (guess : Bool) :=
  if guess then p+(32767-p)/2^k else p-p/2^k
theorem valid (p k : Nat) (g : Bool) (hp : p ≤ 32767) : mix p k g ≤ 32767 := by
  have := Nat.div_le_self (32767-p) (2^k)
  unfold mix
  split
  · omega
  · exact Nat.le_trans (Nat.sub_le _ _) hp
end Operands
namespace Operands
def price (reader main : Nat) := 1102 + reader + main + 4628 + 37781 + 18275
def linked := [price 13127 496757, price 13215 496723, price 13224 496756, price 13290 496748, price 13279 496694, price 13257 497088, price 13410 497074]
theorem minimum : 571670 ∈ linked ∧ ∀ n ∈ linked, 571670 ≤ n := by decide
end Operands
