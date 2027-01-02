import Field
namespace MinArc.BinaryField

def obj2_control : Cost := ⟨80905, 11, 42820⟩
def obj2_field : Cost := ⟨82418, 11, 42891⟩
theorem obj2_minimum : ∀ c ∈ [obj2_control, obj2_field], 123736 ≤ total c :=
  minimum obj2_control obj2_field (by decide)

def pic_control : Cost := ⟨80904, 11, 18253⟩
def pic_field : Cost := ⟨82419, 11, 19570⟩
theorem pic_minimum : ∀ c ∈ [pic_control, pic_field], 99168 ≤ total c :=
  minimum pic_control pic_field (by decide)

def book1_control : Cost := ⟨80905, 1826, 179485⟩
def book1_field : Cost := ⟨82417, 1826, 179485⟩
theorem book1_minimum : ∀ c ∈ [book1_control, book1_field], 262216 ≤ total c :=
  minimum book1_control book1_field (by decide)

end MinArc.BinaryField
