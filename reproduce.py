#!/usr/bin/env python3
"""Self-contained reproduction of the frozen PRIM-2 and XCOMP-1 confirmatory results.

NO CAIN IMPORTS. Standard library only. It re-implements the task generators, the
synthesis spaces, the fitting rule and the scoring rule from the sealed studies, uses the
FROZEN confirm seeds, and compares the reproduced arm means with `expected.json`.

It reproduces:
  PRIM-2   : synthesized-program solve rate, random-program solve rate, exact-key rate
  XCOMP-1  : composed solve rate, gate-only, global-only, random, behavioural-match rate

It does NOT re-run the engine baseline (the engine's candidate space is a separate, much
larger code path; the engine gap is verified in the sealed studies and in the 64k-budget
falsification). This is stated in README.md.

Usage:  python3 reproduce.py            # print reproduced vs expected
        python3 reproduce.py --verify   # exit 0 iff every reproduced mean matches
"""
from __future__ import annotations

import json
import pathlib
import random
import statistics as st
import sys

HERE = pathlib.Path(__file__).resolve().parent


# ------------------------------------------------------------------ shared programs
def eq01(xs, k): return [1 if v == k else 0 for v in xs]
def ge01(xs, k): return [1 if v >= k else 0 for v in xs]
def le01(xs, k): return [1 if v <= k else 0 for v in xs]
def idx_eq(xs, k): return [i for i, v in enumerate(xs) if v == k]


AGGS = {"max": max, "min": min}
MASKS = {"eq01": eq01, "ge01": ge01, "le01": le01, "idx_eq": idx_eq}
REDS = {"sum": lambda v: sum(v), "count": lambda v: sum(1 for z in v if z), "max": lambda v: max(v) if v else 0}
PROGRAMS = {(m, a, r): (lambda xs, _m=m, _a=a, _r=r: REDS[_r](MASKS[_m](xs, AGGS[_a](xs))))
            for m in MASKS for a in AGGS for r in REDS}

PRIM2_FAMS = {
    "A_count_max": ("eq01", "max", "sum"),
    "B_count_min": ("eq01", "min", "sum"),
    "C_idx_sum_max": ("idx_eq", "max", "sum"),
}


# ------------------------------------------------------------------ PRIM-2 generator
def build_prim2(fam, seed, vid):
    rng = random.Random(f"prim2|{fam}|{seed}|{vid}")
    key = PRIM2_FAMS[fam]
    fn = PROGRAMS[key]
    lo, hi = [(4, 9), (6, 14), (8, 18), (5, 11), (7, 16), (9, 20), (4, 8), (10, 18)][vid]

    def gen(n):
        out = []
        for _ in range(n):
            L = rng.randint(lo, hi)
            xs = []
            for _j in range(L):
                r = rng.random()
                if xs and r < 0.30:
                    xs.append(xs[-1])
                elif r < 0.45:
                    xs.append(rng.choice([-5, 0, 5]))
                else:
                    xs.append(rng.randint(-9, 9))
            out.append(xs)
        return out
    tr, te, hi_in = gen(8), gen(8), gen(10)
    adv = [[3, 3, 3], [1, 2, 3, 4, 5], [-2, -2, 7], [0] * 6, [5, 5, 1, 5], [-3, 2, -3, 2, -3]]
    return {"task_id": f"prim2:{fam}:{vid}", "train": [(x, fn(x)) for x in tr],
            "adv": [(x, fn(x)) for x in adv], "test": [(x, fn(x)) for x in te],
            "hidden_eval": [(x, fn(x)) for x in hi_in]}


def fit_programs(task):
    checks = task["train"] + task["adv"] + task["test"]
    for key, fn in PROGRAMS.items():
        if all(fn(x) == y for x, y in checks):
            return key
    return None


def score_program(task, key):
    if key is None:
        return False
    return all(PROGRAMS[key](x) == y for x, y in task["hidden_eval"])


# ------------------------------------------------------------------ XCOMP-1 generator
def make_pre():
    out = [("id", lambda xs: list(xs))]
    for T in (10, 12):
        for k in (2, -2):
            out.append((f"scale_{T}_{k}", lambda xs, _T=T, _k=k: [(_k * v if len(xs) >= _T else v) for v in xs]))
        out.append((f"neg_{T}", lambda xs, _T=T: [(-v if len(xs) >= _T else v) for v in xs]))
        for c in (3, -3):
            out.append((f"shift_{T}_{c}", lambda xs, _T=T, _c=c: [(v + _c if len(xs) >= _T else v) for v in xs]))
    return out


PRE = make_pre()
XCOMP_FAMS = {"X1_count_flip": ("neg_10", ("eq01", "max", "sum")),
              "X2_idxsum_flip": ("neg_12", ("idx_eq", "max", "sum"))}


def build_xcomp(fam, seed, vid):
    rng = random.Random(f"xcomp|{fam}|{seed}|{vid}")
    pname, key = XCOMP_FAMS[fam]
    T = int(pname.split("_")[1])
    pool = [max(3, T - 4), T - 2, T - 1, T, T + 1, T + 4, T + 7]
    vmax = [9, 6, 12, 8, 20, 5, 15, 7][vid]
    prep = [0.3, 0.2, 0.35, 0.15, 0.25, 0.4, 0.1, 0.3][vid]

    def gen(n):
        out = []
        for _ in range(n):
            L = rng.choice(pool)
            xs = []
            for _j in range(L):
                r = rng.random()
                if xs and r < prep:
                    xs.append(xs[-1])
                elif r < 0.12:
                    xs.append(0)
                else:
                    xs.append(rng.randint(-vmax, vmax))
            out.append(xs)
        return out
    disc_short = [[5, 1, 5], [2, 7, 2, 7], [1, 5, 1]]
    disc_long = [[5, 1, 5] * 4 + [5], [1, 5, 1] * 4 + [1], [7, 2, 7, 2, 7]]
    tr = gen(8) + disc_short + disc_long + [[1] * (T - 2), [2] * (T + 2)]
    te = gen(8) + disc_short + disc_long + [[-1] * (T - 1), [3] * (T + 1)]
    hi = gen(10) + disc_short[:2] + disc_long[:2]
    adv = [[0] * 5, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], [3, -3] * 6,
           [2] * 11, [-1] * 10 + [5], [1, 1, 2, 2, 3, 3, 4, 4, 5, 5]]
    pfn = next(p for n, p in PRE if n == pname)
    gfn = PROGRAMS[key]
    fn = lambda x: gfn(pfn(x))
    return {"task_id": f"xcomp:{fam}:{vid}", "train": [(x, fn(x)) for x in tr],
            "adv": [(x, fn(x)) for x in adv], "test": [(x, fn(x)) for x in te],
            "hidden_eval": [(x, fn(x)) for x in hi]}


def fit_xcomp(task):
    checks = task["train"] + task["adv"] + task["test"]
    for pname, pfn in PRE:
        for key, gfn in PROGRAMS.items():
            if all(gfn(pfn(x)) == y for x, y in checks):
                return (pname, key)
    return (None, None)


def score_xcomp(task, pair):
    if pair[0] is None:
        return False
    pfn = next(p for n, p in PRE if n == pair[0])
    return all(PROGRAMS[pair[1]](pfn(x)) == y for x, y in task["hidden_eval"])


def behavioral_match(task, pair, true_pre, true_key):
    if pair[0] is None:
        return False
    pfn = next(p for n, p in PRE if n == pair[0])
    tp = next(p for n, p in PRE if n == true_pre)
    for x, _y in task["train"] + task["adv"] + task["test"] + task["hidden_eval"]:
        if PROGRAMS[pair[1]](pfn(x)) != PROGRAMS[true_key](tp(x)):
            return False
    return True


# ------------------------------------------------------------------ reproduction
def reproduce():
    exp = json.loads((HERE / "expected.json").read_text())
    out = {"PRIM-2": {}, "XCOMP-1": {}}
    for fam in PRIM2_FAMS:
        synth, rnd, match = [], [], []
        for seed in exp["PRIM-2"]["seeds"]:
            for vid in range(8):
                task = build_prim2(fam, seed, vid)
                key = fit_programs(task)
                synth.append(1.0 if score_program(task, key) else 0.0)
                rk = random.Random(f"prim2|rand|{fam}|{seed}|{vid}").choice(list(PROGRAMS))
                rnd.append(1.0 if score_program(task, rk) else 0.0)
                match.append(1.0 if key == PRIM2_FAMS[fam] else 0.0)
        out["PRIM-2"][fam] = {"synth": round(st.fmean(synth), 6),
                              "random": round(st.fmean(rnd), 6),
                              "match_true": round(st.fmean(match), 6)}
    for fam in XCOMP_FAMS:
        comp, gate, glob, rnd, match = [], [], [], [], []
        tp, tk = XCOMP_FAMS[fam]
        tg = PROGRAMS[tk]
        tpf = next(p for n, p in PRE if n == tp)
        for seed in exp["XCOMP-1"]["seeds"]:
            for vid in range(8):
                task = build_xcomp(fam, seed, vid)
                pair = fit_xcomp(task)
                comp.append(1.0 if score_xcomp(task, pair) else 0.0)
                gate.append(1.0 if all(sum(tpf(x)) == y for x, y in task["hidden_eval"]) else 0.0)
                glob.append(1.0 if all(tg(x) == y for x, y in task["hidden_eval"]) else 0.0)
                rp = random.Random(f"xcomp|rand|{fam}|{seed}|{vid}").choice(PRE)
                rk = random.Random(f"xcomp|r|{fam}|{seed}|{vid}").choice(list(PROGRAMS))
                rnd.append(1.0 if score_xcomp(task, (rp[0], rk)) else 0.0)
                match.append(1.0 if behavioral_match(task, pair, tp, tk) else 0.0)
        out["XCOMP-1"][fam] = {"composed": round(st.fmean(comp), 6),
                               "gate_only": round(st.fmean(gate), 6),
                               "global_only": round(st.fmean(glob), 6),
                               "random": round(st.fmean(rnd), 6),
                               "match_true": round(st.fmean(match), 6)}
    return exp, out


def main():
    exp, out = reproduce()
    ok = True
    for study in ("PRIM-2", "XCOMP-1"):
        for fam, arms in out.items() if False else out[study].items():
            for arm, val in arms.items():
                want = exp[study]["expected"][fam][arm]
                same = abs(val - want) <= 1e-4
                ok &= same
                print(f"{study:8s} {fam:16s} {arm:12s} reproduced={val:.6f} expected={want:.6f} "
                      f"{'OK' if same else 'MISMATCH'}")
    print("\nREPRODUCED" if ok else "\nREPRODUCTION MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
