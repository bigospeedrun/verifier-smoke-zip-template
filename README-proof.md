# Big O Speedrun verifier smoke: matrix multiplication

This repository is a test fixture of the [Big O Speedrun verifier](https://github.com/bigospeedrun/verifier), for the
[matrix multiplication board](https://bigospeedrun.com/matrix-multiplication). It is not a submission and gives no row on the board.

The board asks for the running time behind n^(9/4), and nobody has such a proof yet. So we test the route with the same statement at
the exponent 3, where the school method gives a complete proof.

## Files

- `Submission/OverheadStatement.lean`: the verifier's trusted statement
  (`challenges/matrix-multiplication/OverheadStatement.lean`), byte for byte. Its first part is OpenAI's file
  `lean/ComparatorChallenges/MatrixMultiplication.lean` from https://github.com/openai/math at commit
  `fd4aeeb2ee4fc729c18d98444fed42fd0529eeeb` (Apache License 2.0, see `LICENSE`), with three `sorry` placeholders that no proof here uses.
- `Submission/School.lean`: our proof that for every n a correct circuit multiplies two n by n matrices with at most 2 n^3 operations.
- `Submission.lean`: `Race.bound` for one bound.

## Branches

| Branch | Bound | What the run must show |
|---|---|---|
| `main` | `n^3` | passed |
| `log-star` | `n^3 2^(0.1 log*)` | passed |
| `loglog-power` | `n^3 loglog^2` | passed |
| `log-power` | `n^3 log^1.5` | passed |
| `shape` | `n^3 2^(20 log^2/3 loglog^-1/3)` | passed |
| `zero-plus` | `n^3 2^(0+ log/log*)` | passed |
| `log-power` | `n^3 log^1.4` | refused: `Race.bound` states another bound |
| `control-sorry` | `n^3 log^1.5` | refused: `Race.bound` uses `sorryAx` |
| `m2-free-products` | `n^3` | refused: the statement copy makes a multiplication free |

Our files are under the Apache License 2.0 too.
