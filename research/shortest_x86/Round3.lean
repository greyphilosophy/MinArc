import Std

namespace Fax

def reflect (n x : Nat) := n-1-x

theorem involution (n x : Nat) (hx : x < n) :
    reflect n x < n ∧ reflect n (reflect n x) = x := by unfold reflect; omega

def turn (flag : Bool) (n x : Nat) := if flag then reflect n x else x

def orient (v h : Bool) (r c : Nat) := (turn v 2376 r, turn h 1728 c)

theorem inverse (v h : Bool) (r c : Nat) (hr : r < 2376) (hc : c < 1728) :
    let p := orient v h r c
    orient v h p.1 p.2 = (r,c) := by
  cases v <;> cases h <;> simp [orient,turn,(involution _ _ hr).2,(involution _ _ hc).2]

theorem within (r c : Nat) (hr : r < 2376) (hc : c < 1728) :
    r*1728+c < 513216*8 := by omega

theorem lag (rows i : Nat) (hr : 0 < rows) (hi : rows*1728-8 ≤ i) :
    i-(rows*1728-8) < i := by omega

theorem bank (localCode suffix : Nat) :
    1 + localCode%256 + 256*(suffix%4) < 1025 := by omega

theorem family : 4*3*3 = 36 := by decide

end Fax
