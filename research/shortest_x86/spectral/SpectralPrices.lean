import Spectral
namespace MinArc.Spectral

def book1 : List Price := [
  ⟨80905, 1826, 0, 179485⟩,
  ⟨84215, 1826, 1, 179486⟩,
  ⟨84208, 1826, 1, 179485⟩,
  ⟨84214, 1826, 1, 179487⟩,
  ⟨84215, 1826, 1, 179486⟩,
  ⟨84214, 1826, 1, 179487⟩,
  ⟨84215, 1826, 1, 179486⟩,
  ⟨84213, 1826, 1, 179488⟩]
def book1_all : Price := ⟨80905, 1826, 0, 179485⟩
theorem book1_all_min : book1_all ∈ book1 ∧ total book1_all = 262216 ∧
    (∀ x ∈ book1, total book1_all ≤ total x) := by
  exact ⟨by decide, rfl, (minimum book1_all book1 (by decide)).2⟩
def book1_spectral : Price := ⟨84208, 1826, 1, 179485⟩
theorem book1_spectral_min : book1_spectral ∈ book1.tail ∧ total book1_spectral = 265520 ∧
    (∀ x ∈ book1.tail, total book1_spectral ≤ total x) := by
  exact ⟨by decide, rfl, (minimum book1_spectral book1.tail (by decide)).2⟩

def obj2 : List Price := [
  ⟨80905, 11, 0, 42820⟩,
  ⟨84209, 11, 1, 42819⟩,
  ⟨84208, 11, 1, 42820⟩,
  ⟨84209, 11, 1, 42819⟩,
  ⟨84209, 11, 1, 42819⟩,
  ⟨84209, 11, 1, 42819⟩,
  ⟨84209, 11, 1, 42819⟩,
  ⟨84209, 11, 1, 42819⟩]
def obj2_all : Price := ⟨80905, 11, 0, 42820⟩
theorem obj2_all_min : obj2_all ∈ obj2 ∧ total obj2_all = 123736 ∧
    (∀ x ∈ obj2, total obj2_all ≤ total x) := by
  exact ⟨by decide, rfl, (minimum obj2_all obj2 (by decide)).2⟩
def obj2_spectral : Price := ⟨84209, 11, 1, 42819⟩
theorem obj2_spectral_min : obj2_spectral ∈ obj2.tail ∧ total obj2_spectral = 127040 ∧
    (∀ x ∈ obj2.tail, total obj2_spectral ≤ total x) := by
  exact ⟨by decide, rfl, (minimum obj2_spectral obj2.tail (by decide)).2⟩

def pic : List Price := [
  ⟨80904, 11, 0, 18253⟩,
  ⟨84215, 11, 1, 18253⟩,
  ⟨84215, 11, 1, 18253⟩,
  ⟨84215, 11, 1, 18253⟩,
  ⟨84215, 11, 1, 18253⟩,
  ⟨84215, 11, 1, 18253⟩,
  ⟨84214, 11, 1, 18254⟩,
  ⟨84215, 11, 1, 18253⟩]
def pic_all : Price := ⟨80904, 11, 0, 18253⟩
theorem pic_all_min : pic_all ∈ pic ∧ total pic_all = 99168 ∧
    (∀ x ∈ pic, total pic_all ≤ total x) := by
  exact ⟨by decide, rfl, (minimum pic_all pic (by decide)).2⟩
def pic_spectral : Price := ⟨84215, 11, 1, 18253⟩
theorem pic_spectral_min : pic_spectral ∈ pic.tail ∧ total pic_spectral = 102480 ∧
    (∀ x ∈ pic.tail, total pic_spectral ≤ total x) := by
  exact ⟨by decide, rfl, (minimum pic_spectral pic.tail (by decide)).2⟩

end MinArc.Spectral
