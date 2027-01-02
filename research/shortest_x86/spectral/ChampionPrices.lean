import Std

namespace MinArc.ChampionPrices

def fixed := 37467 + 4573 + 18249 + 1080
theorem fixed_price : fixed = 61369 := by decide

def control := 492914 + 14801 + fixed
theorem control_price : control = 569084 := by decide

def feedback := 492993 + 14870 + fixed
theorem feedback_price : feedback = 569232 := by decide

theorem minimum : min control feedback = control ∧
    control = 569084 := by decide

def ageRetention := 492908 + 14802 + fixed
theorem witnessedMinimum : min ageRetention (min control feedback) = ageRetention ∧
    ageRetention = 569079 := by decide

end MinArc.ChampionPrices
