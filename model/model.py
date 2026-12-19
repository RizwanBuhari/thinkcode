"""Executable model of assistance dependence (Section 5 of the manuscript).
All parameters are assumptions, not estimates. Usage: python -I model/model.py"""
import json
import os

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PARAMS = dict(alpha=6.0, lam=0.014, mu=0.010, eta=0.035, q0=0.15, qmax=0.75,
              c0_beta=(2, 3), d_start=0.30, d_end=0.85, rho=(0.80, 0.60, 0.35),
              tau=(1.00, 1.45, 1.30, 1.15), tau_unconstrained_assisted=1.00,
              beta=(0.10, 0.25), theta=0.15, T=120, N=1000, seed=20260731)


def run(policy, p=PARAMS, rng=None, eta=None, tau1=None):
    """Simulate N agents for T subgoals. policy in {'unconstrained', 'hintfirst'}.
    tau1 rescales all scaffolded time costs so that the level-1 cost equals tau1
    (level-2 and level-3 costs keep their proportional excess over 1)."""
    rng = rng or np.random.default_rng(p["seed"])
    eta = p["eta"] if eta is None else eta
    tau = np.array(p["tau"], float)
    if tau1 is not None:
        tau[1:] = 1 + (tau[1:] - 1) * (tau1 - 1) / (p["tau"][1] - 1)
    N, T = p["N"], p["T"]
    c = rng.beta(*p["c0_beta"], size=N)
    c_init = c.copy()
    q = np.full(N, p["q0"])
    d = np.linspace(p["d_start"], p["d_end"], T)
    rho = np.array(p["rho"])
    R = np.zeros((N, T)); time_ = np.zeros(N)
    for t in range(T):
        ask = rng.random(N) < q
        p_succ = 1 / (1 + np.exp(-p["alpha"] * (c - d[t])))
        solved = (~ask) & (rng.random(N) < p_succ)
        assisted = ~solved
        r = np.where(solved, 1.0, 0.0)
        step_time = np.where(solved, tau[0], 0.0)
        if policy == "unconstrained":
            step_time = np.where(assisted, p["tau_unconstrained_assisted"], step_time)
            q = np.where(assisted, q + eta * (p["qmax"] - q), q)
        else:
            g = d[t] - c
            L = np.where(g <= p["beta"][0], 1, np.where(g <= p["beta"][1], 2, 3))
            r = np.where(assisted, rho[L - 1], r)
            step_time = np.where(assisted, tau[L], step_time)
            q = np.where(assisted, q + 0.5 * eta * (p["q0"] - q), q)
        c = np.clip(c + p["lam"] * r * (1 - c) - p["mu"] * (1 - r) * c, 0, 1)
        R[:, t] = r; time_ += step_time
    return dict(c_init=c_init, c_final=c, R=R, time=time_)


def crossing(mean_r, theta):
    idx = np.where(mean_r < theta)[0]
    return int(idx[0]) if len(idx) else None


def main():
    p = PARAMS
    uc = run("unconstrained", rng=np.random.default_rng(p["seed"]))
    hf = run("hintfirst", rng=np.random.default_rng(p["seed"]))
    out = {"params": p}
    for name, res in (("unconstrained", uc), ("hintfirst", hf)):
        mr = res["R"].mean(0)
        out[name] = dict(
            terminal_competence_mean=float(res["c_final"].mean()),
            terminal_competence_sd=float(res["c_final"].std(ddof=1)),
            initial_competence_mean=float(res["c_init"].mean()),
            total_time_mean=float(res["time"].mean()),
            mean_r_first10=float(mr[:10].mean()), mean_r_last10=float(mr[-10:].mean()),
            mean_r_min=float(mr.min()), mean_r_max=float(mr.max()),
            first_step_mean_r_below_theta=crossing(mr, p["theta"]))
    out["time_cost_increase_pct"] = 100 * (out["hintfirst"]["total_time_mean"] /
                                           out["unconstrained"]["total_time_mean"] - 1)

    # sensitivity sweep
    etas = np.linspace(0, 0.05, 21); tau1s = np.linspace(1.0, 8.0, 29)
    ratio = np.zeros((len(tau1s), len(etas)))
    ps = dict(p, N=400)
    for j, e in enumerate(etas):
        u = run("unconstrained", ps, np.random.default_rng(p["seed"]), eta=e)
        eff_u = u["c_final"].mean() / u["time"].mean()
        for i, t1 in enumerate(tau1s):
            h = run("hintfirst", ps, np.random.default_rng(p["seed"]), eta=e, tau1=t1)
            ratio[i, j] = (h["c_final"].mean() / h["time"].mean()) / eff_u
    be = {}
    for j, e in enumerate(etas):
        below = np.where(ratio[:, j] < 1)[0]
        if len(below) and below[0] > 0:
            i = below[0]; r0, r1 = ratio[i - 1, j], ratio[i, j]
            be[f"{e:.4f}"] = float(tau1s[i - 1] + (r0 - 1) / (r0 - r1) * (tau1s[i] - tau1s[i - 1]))
        else:
            be[f"{e:.4f}"] = None  # linear interpolation between grid points
    out["break_even_tau1_by_eta"] = be
    # ratio at the exact Table defaults (tau1 = 1.45, eta = 0.035) with N = 1000, from the main runs
    out["ratio_at_default"] = float((hf["c_final"].mean() / hf["time"].mean()) / (uc["c_final"].mean() / uc["time"].mean()))
    np.savez(os.path.join(ROOT, "results", "model_runs.npz"), uc_R=uc["R"], hf_R=hf["R"],
             uc_c=uc["c_final"], hf_c=hf["c_final"], etas=etas, tau1s=tau1s, ratio=ratio)
    with open(os.path.join(ROOT, "results", "model_summary.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps({k: v for k, v in out.items() if k != "params"}, indent=2))


if __name__ == "__main__":
    main()
