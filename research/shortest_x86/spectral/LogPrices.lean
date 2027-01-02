import Std

namespace MinArc.LogPrices

structure Price where
  reader : Nat
  header : Nat
  selector : Nat
  stream : Nat

def cost (p : Price) := p.reader + p.header + p.selector + p.stream

def book1_control : Price := ⟨80969, 1826, 0, 179485⟩
def book1_network : Price := ⟨80520, 1826, 0, 179430⟩
def book1_joint : Price := ⟨83767, 1826, 7, 179432⟩
def book1_prior : Price := ⟨80905, 1826, 0, 179485⟩
theorem book1_minimum :
    cost book1_network = 261776 ∧
    cost book1_network ≤ cost book1_control ∧ cost book1_network ≤ cost book1_network ∧ cost book1_network ≤ cost book1_joint ∧ cost book1_network ≤ cost book1_prior := by decide

def obj2_control : Price := ⟨80969, 11, 0, 42820⟩
def obj2_network : Price := ⟨80521, 11, 0, 42796⟩
def obj2_joint : Price := ⟨83770, 11, 7, 42796⟩
def obj2_prior : Price := ⟨80905, 11, 0, 42820⟩
theorem obj2_minimum :
    cost obj2_network = 123328 ∧
    cost obj2_network ≤ cost obj2_control ∧ cost obj2_network ≤ cost obj2_network ∧ cost obj2_network ≤ cost obj2_joint ∧ cost obj2_network ≤ cost obj2_prior := by decide

def pic_control : Price := ⟨80968, 11, 0, 18253⟩
def pic_network : Price := ⟨80520, 11, 0, 18253⟩
def pic_joint : Price := ⟨83769, 11, 7, 18253⟩
def pic_prior : Price := ⟨80904, 11, 0, 18253⟩
theorem pic_minimum :
    cost pic_network = 98784 ∧
    cost pic_network ≤ cost pic_control ∧ cost pic_network ≤ cost pic_network ∧ cost pic_network ≤ cost pic_joint ∧ cost pic_network ≤ cost pic_prior := by decide

end MinArc.LogPrices
