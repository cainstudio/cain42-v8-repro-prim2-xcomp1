# CAIN-42 V8 reproduction kit — PRIM-2 and XCOMP-1

**Status: AGI NOT ESTABLISHED · RSI EXPERIMENTAL · LEVEL E NOT ESTABLISHED**
**This is a reproduction kit, not an external replication. External replications: 0.**

A self-contained, dependency-free (Python standard library) reproduction of the frozen
confirmatory means of two V8 studies:

- **PRIM-2** — a second primitive class (global-context gating) is synthesized.
  Source commit `2df402983`; prereg SHA `2dec7ab743bdd0e2…`.
- **XCOMP-1** — the two invented primitive classes (length-gated sign flip + global-context
  gating) compose. Source commit `0483fe381`; prereg SHA `6b6e53e4bd31bcb4…`.

## Run

```bash
python3 reproduce.py
```

Expected final line: **`REPRODUCED`** (exit 0). Runtime: ~30–60 s on one core. No network,
no packages, no CAIN state.

The script re-implements the task generators, the synthesis spaces, the fitting rule and the
scoring rule from the sealed studies, uses the **frozen confirm seeds** in `expected.json`,
and compares every reproduced arm mean with the published value (tolerance 1e-4, the
precision at which the frozen JSON stores means).

## What it reproduces

| study | family | arm | expected |
|---|---|---|---|
| PRIM-2 | A count-max | synthesized / random / exact-key | 1.000 / 0.180 / 1.000 |
| PRIM-2 | B count-min | synthesized / random / exact-key | 1.000 / 0.125 / 1.000 |
| PRIM-2 | C idx-sum-max | synthesized / random / exact-key | 1.000 / 0.023 / 1.000 |
| XCOMP-1 | X1 count-flip | composed / gate-only / global-only / random / match | 1.000 / 0.000 / 0.000 / 0.055 / 1.000 |
| XCOMP-1 | X2 idx-sum-flip | composed / gate-only / global-only / random / match | 1.000 / 0.000 / 0.000 / 0.008 / 1.000 |

## What it does **not** reproduce

- **The engine baseline** (`ALL10` at 1×/8×/64× budget). That is a separate, much larger code
  path in the CAIN repository. The engine gap is verified in the sealed studies and in the
  64k-budget falsification (`CAIN42_RSI_PRIM2_BUDGET_FALSIFICATION_2026-12-13`): solve 0.000
  at 8k–64k with ops saturating at ~1.2k.
- It does not re-run the original harness, the preregistration stamping, or the sealed
  manifests. It reproduces the scientific core: the synthesis/fit/scoring arithmetic on the
  frozen tasks and seeds.

## Independent replication

To submit an independent result, provide the exact commit, your Python/OS, the full stdout,
and the exit code. A result is counted as an external replication only after an unaffiliated
person executes it and the maintainers verify the report. Stars, downloads and invitations
do not count.

## Provenance

- PRIM-2 evidence: `CAIN42_RSI_PRIM2_GLOBAL_CONTEXT_2026-12-13/` (384 raw rows, verifier PASS).
- XCOMP-1 evidence: `CAIN42_RSI_XCOMP1_TWO_PRIMITIVES_2026-12-13/` (256 raw rows, verifier PASS).
- Frozen seeds and expected means: `expected.json` (generated from the sealed results).
