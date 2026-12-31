-- Big O Speedrun smoke fixture (matrix multiplication at the exponent 3): the school method for the bound "n^3".
import Submission.School

open BigOSpeedrun.MatrixMultiplicationOverhead

theorem Race.bound : Attained ((3 : ℝ) / 1) := by
  have h : Attained ((3 : ℝ) / 1) := by simpa using attained_three
  exact h
