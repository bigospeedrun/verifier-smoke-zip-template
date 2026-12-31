import Submission.OverheadStatement
/-! The school method in the circuit model: `n ^ 3` products and `n ^ 3` additions. -/

namespace School

open OAI.MatrixMultiplication.Arithmetic

variable {F Input : Type} [Field F]

/-- Some register of the program holds the value `f`, for every input. -/
def Has {r : ℕ} (p : Program F Input r) (f : (Input → F) → F) : Prop :=
  ∃ i, ∀ x, p.eval x i = f x

/-- Every value of `p` is also a value of `q`. -/
def Le {r s : ℕ} (p : Program F Input r) (q : Program F Input s) : Prop :=
  ∀ f, Has p f → Has q f

theorem step_le {r : ℕ} (p : Program F Input r) (g : Gate F Input (Fin r)) : Le p (p.step g) := by
  rintro f ⟨i, hi⟩
  exact ⟨i.succ, fun x => by simpa [Program.eval] using hi x⟩

theorem step_has {r : ℕ} (p : Program F Input r) (g : Gate F Input (Fin r)) :
    Has (p.step g) fun x => g.eval x (p.eval x) :=
  ⟨0, fun x => by simp [Program.eval]⟩

theorem has_const {r : ℕ} (p : Program F Input r) (z : F) :
    ∃ s, ∃ q : Program F Input s, Le p q ∧ Has q (fun _ => z) ∧ q.cost ≤ p.cost + 0 :=
  ⟨_, p.step (.constant z), step_le _ _, step_has p (.constant z), le_rfl⟩

theorem has_input {r : ℕ} (p : Program F Input r) (i : Input) :
    ∃ s, ∃ q : Program F Input s, Le p q ∧ Has q (fun x => x i) ∧ q.cost ≤ p.cost + 0 :=
  ⟨_, p.step (.input i), step_le _ _, step_has p (.input i), le_rfl⟩

theorem has_mul {r : ℕ} (p : Program F Input r) {f g : (Input → F) → F} (hf : Has p f) (hg : Has p g) :
    ∃ s, ∃ q : Program F Input s, Le p q ∧ Has q (fun x => f x * g x) ∧ q.cost ≤ p.cost + 1 := by
  obtain ⟨i, hi⟩ := hf
  obtain ⟨j, hj⟩ := hg
  refine ⟨_, p.step (.mul i j), step_le _ _, ?_, by simp [Program.cost, Gate.cost]⟩
  simpa [Gate.eval, hi, hj] using step_has p (.mul i j)

theorem has_add {r : ℕ} (p : Program F Input r) {f g : (Input → F) → F} (hf : Has p f) (hg : Has p g) :
    ∃ s, ∃ q : Program F Input s, Le p q ∧ Has q (fun x => f x + g x) ∧ q.cost ≤ p.cost + 1 := by
  obtain ⟨i, hi⟩ := hf
  obtain ⟨j, hj⟩ := hg
  refine ⟨_, p.step (.add i j), step_le _ _, ?_, le_rfl⟩
  simpa [Gate.eval, hi, hj] using step_has p (.add i j)

/-- Compute the values `f i` of a list one after the other, at cost at most `c` each. -/
theorem has_all {ι : Type} (f : ι → (Input → F) → F) (c : ℕ) {r₀ : ℕ} (p₀ : Program F Input r₀)
    (h : ∀ (i : ι) (r : ℕ) (p : Program F Input r), Le p₀ p →
      ∃ s, ∃ q : Program F Input s, Le p q ∧ Has q (f i) ∧ q.cost ≤ p.cost + c) (l : List ι) :
    ∃ s, ∃ q : Program F Input s, Le p₀ q ∧ (∀ i ∈ l, Has q (f i)) ∧ q.cost ≤ p₀.cost + c * l.length := by
  induction l with
  | nil => exact ⟨_, p₀, fun _ h => h, by simp, by simp⟩
  | cons i l ih =>
    obtain ⟨_, p, h0, hl, hc⟩ := ih
    obtain ⟨_, q, h1, hi, hq⟩ := h i _ p h0
    refine ⟨_, q, fun f hf => h1 f (h0 f hf), ?_, ?_⟩
    · intro j hj
      rcases List.mem_cons.mp hj with rfl | hj
      · exact hi
      · exact h1 _ (hl j hj)
    · rw [List.length_cons, Nat.mul_succ]; omega

/-- The sum of the first `m` products, at cost `2 * m`. -/
theorem has_sum {r : ℕ} (u v : ℕ → (Input → F) → F) (m : ℕ) (p : Program F Input r)
    (hu : ∀ j < m, Has p (u j)) (hv : ∀ j < m, Has p (v j)) :
    ∃ s, ∃ q : Program F Input s, Le p q ∧
      Has q (fun x => ∑ j ∈ Finset.range m, u j x * v j x) ∧ q.cost ≤ p.cost + 2 * m := by
  induction m with
  | zero => simpa using has_const p 0
  | succ m ih =>
    obtain ⟨_, q, h1, hs, hc⟩ := ih (fun j hj => hu j (by omega)) (fun j hj => hv j (by omega))
    obtain ⟨_, q2, h2, hm, hc2⟩ := has_mul q (h1 _ (hu m (by omega))) (h1 _ (hv m (by omega)))
    obtain ⟨_, q3, h3, ha, hc3⟩ := has_add q2 (h2 _ hs) hm
    refine ⟨_, q3, fun f hf => h3 f (h2 f (h1 f hf)), ?_, by omega⟩
    simpa [Finset.sum_range_succ] using ha

/-- For every `n`, a correct circuit with at most `2 * n ^ 3` operations. -/
theorem school (n : ℕ) : ∃ P : MatrixAlgorithm F n n n, P.Correct ∧ P.cost ≤ 2 * n ^ 3 := by
  classical
  obtain ⟨_, p, _, hin, hp⟩ := has_all (F := F) (fun i (x : MatrixInput n n n → F) => x i) 0 .nil
    (fun i _ p _ => has_input p i) (Finset.univ : Finset (MatrixInput n n n)).toList
  have hin' : ∀ i : MatrixInput n n n, Has p fun x => x i := fun i => hin i (by simp)
  let u (i : Fin n) (j : ℕ) (x : MatrixInput n n n → F) : F := if h : j < n then x (.inl (i, ⟨j, h⟩)) else 0
  let v (k : Fin n) (j : ℕ) (x : MatrixInput n n n → F) : F := if h : j < n then x (.inr (⟨j, h⟩, k)) else 0
  obtain ⟨s, q, _, hout, hq⟩ := has_all (F := F)
    (fun (e : Fin n × Fin n) x => ∑ j ∈ Finset.range n, u e.1 j x * v e.2 j x) (2 * n) p
    (fun e _ q hle => has_sum (u e.1) (v e.2) n q
      (fun j hj => by simpa [u, hj] using hle _ (hin' (.inl (e.1, ⟨j, hj⟩))))
      (fun j hj => by simpa [v, hj] using hle _ (hin' (.inr (⟨j, hj⟩, e.2)))))
    (Finset.univ : Finset (Fin n × Fin n)).toList
  have hout' : ∀ e : Fin n × Fin n, Has q fun x => ∑ j ∈ Finset.range n, u e.1 j x * v e.2 j x :=
    fun e => hout e (by simp)
  choose out ho using hout'
  refine ⟨⟨s, q, fun i k => out (i, k)⟩, ?_, ?_⟩
  · intro A B
    ext i k
    simp only [MatrixAlgorithm.eval, ho, Matrix.mul_apply]
    rw [Finset.sum_range]
    exact Finset.sum_congr rfl fun j _ => by simp [u, v, matrixInputs]
  · have h0 : (Program.nil : Program F (MatrixInput n n n) 0).cost = 0 := rfl
    have hl : (Finset.univ : Finset (Fin n × Fin n)).toList.length = n * n := by simp
    rw [hl] at hq
    show q.cost ≤ 2 * n ^ 3
    calc q.cost ≤ 2 * n * (n * n) := by omega
      _ = 2 * n ^ 3 := by ring

end School

namespace BigOSpeedrun.MatrixMultiplicationOverhead

theorem attained_three : Attained 3 := by
  refine ⟨2, two_pos, fun n _ => ?_⟩
  obtain ⟨P, hP, hc⟩ := School.school (F := ℂ) n
  refine ⟨P, hP, ?_⟩
  have h : (P.cost : ℝ) ≤ 2 * (n : ℝ) ^ (3 : ℕ) := by exact_mod_cast hc
  have e : (n : ℝ) ^ (3 : ℝ) = (n : ℝ) ^ (3 : ℕ) := by exact_mod_cast Real.rpow_natCast (n : ℝ) 3
  rw [e]; exact h

/-- An attained bound gives the bound with every shape that is never negative. -/
theorem Attained.bound {r : ℝ} (h : Attained r) {M : ℕ → ℝ} (hM : ∀ n, 0 ≤ M n) {C : ℝ} (hC : 0 ≤ C) : Bound r M C := by
  obtain ⟨D, hD, h1⟩ := h
  refine ⟨D, hD, fun n hn => ?_⟩
  obtain ⟨P, hP, hc⟩ := h1 n hn
  refine ⟨P, hP, hc.trans (le_mul_of_one_le_right (by positivity) ?_)⟩
  exact Real.one_le_rpow (by norm_num) (mul_nonneg hC (hM n))

theorem log_ge (n : ℕ) : 4 ≤ log n := by
  unfold log; rw [Real.le_logb_iff_rpow_le (by norm_num) (by positivity)]
  exact le_trans (by norm_num) (le_max_right _ _)
theorem logLog_ge (n : ℕ) : 2 ≤ logLog n := by
  have := log_ge n
  unfold logLog; rw [Real.le_logb_iff_rpow_le (by norm_num) (by linarith)]; norm_num; linarith
theorem logLogLog_ge (n : ℕ) : 1 ≤ logLogLog n := by
  have := logLog_ge n
  unfold logLogLog; rw [Real.le_logb_iff_rpow_le (by norm_num) (by linarith)]; norm_num; linarith
theorem logPower_pos (a b : ℝ) (n : ℕ) : 0 < logPower a b n := by
  have := log_ge n; have := logLog_ge n; unfold logPower; positivity

/-- All shapes are at least 0, as `mono` and `shape_order` need. -/
theorem nonneg (n : ℕ) : 0 ≤ logStar n ∧ 0 ≤ logLogLog n ∧ (∀ a b, 0 ≤ logPower a b n) ∧ 0 ≤ logOverLogLogLog n ∧ 0 ≤ logOverLogStar n := by
  have h1 := log_ge n
  have h3 := logLogLog_ge n
  have hs : 0 ≤ logStar n := Nat.cast_nonneg _
  exact ⟨hs, by linarith, fun a b => (logPower_pos a b n).le, div_nonneg (by linarith) (by linarith), div_nonneg (by linarith) hs⟩

end BigOSpeedrun.MatrixMultiplicationOverhead
