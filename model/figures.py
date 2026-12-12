"""Generate all manuscript figures from the results/ files.
Usage: python -I model/figures.py"""
import csv
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch  # noqa: E402
from matplotlib.colors import ListedColormap, BoundaryNorm  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "figures"); RES = os.path.join(ROOT, "results")
BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
SEQ = ["#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False})


def box(ax, x, y, w, h, text, fc="#f4f8fe", ec=BLUE, fs=8.5, bold=False):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.04",
                                fc=fc, ec=ec, lw=1.2))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=INK,
            fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, a, b, text=None, off=(0, 0.05), color=INK2, style="-|>", rad=0.0, fs=7.5):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=10, color=color, lw=1.0,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2))
    if text:
        ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], text, ha="center",
                va="center", fontsize=fs, color=INK2,
                bbox=dict(fc="white", ec="none", pad=0.6))


def fig1():
    fig, ax = plt.subplots(figsize=(7.2, 2.6)); ax.set_xlim(0, 10); ax.set_ylim(0, 3.2); ax.axis("off")
    box(ax, 1.2, 1.9, 1.9, 0.9, "Learner\n(IDE)", fc="#f7f7f7", ec=INK2, bold=True)
    box(ax, 5.0, 1.9, 2.6, 1.3, "ThinkCode Interceptor\nclassify · analyse ·\nselect level · filter", bold=False)
    box(ax, 8.8, 1.9, 1.9, 0.9, "LLM\n(hint synthesis)", fc="#f7f7f7", ec=INK2, bold=True)
    arrow(ax, (2.15, 2.15), (3.7, 2.15), "request + buffer", off=(0, 0.32))
    arrow(ax, (3.7, 1.65), (2.15, 1.65), "filtered hint", off=(0, -0.3))
    arrow(ax, (6.3, 2.15), (7.85, 2.15), "level prompt", off=(0, 0.32))
    arrow(ax, (7.85, 1.65), (6.3, 1.65), "raw output", off=(0, -0.3))
    arrow(ax, (1.2, 1.45), (4.3, 1.25), None, rad=0.25)
    ax.text(2.4, 0.55, "validation response\n(revised code or stated diagnosis)", fontsize=7.5, color=INK2, ha="center")
    ax.text(5.0, 2.85, "Code in the raw output is removed by a deterministic parser-based filter\n"
            "before release; no LLM call is involved in suppression.", ha="center", fontsize=7.5, color=INK2)
    fig.savefig(os.path.join(FIG, "fig1_interaction.png"), dpi=300, bbox_inches="tight"); plt.close(fig)


def fig2():
    fig, ax = plt.subplots(figsize=(6.6, 7.6)); ax.set_xlim(-0.6, 10.2); ax.set_ylim(0, 13); ax.axis("off")
    box(ax, 5, 12.3, 4.2, 0.7, "Learner submits a request", fc="#f7f7f7", ec=INK2)
    box(ax, 5, 11.0, 4.6, 0.8, "Classify request (Table 2)")
    box(ax, 9.0, 11.0, 1.8, 0.8, "C1 / C4 / C5:\npass through", fc="#f7f7f7", ec=INK2, fs=7.5)
    box(ax, 5, 9.7, 4.6, 0.8, "C2 / C3: analyse learner buffer\n(AST, diagnostics, AST diff)")
    box(ax, 5, 8.4, 4.6, 0.8, "Failure counter f ≥ F = 5 ?")
    box(ax, 9.0, 8.4, 1.8, 0.8, "Refer to\ninstructor (R6)", fc="#fff3ec", ec=ORANGE, fs=7.5)
    box(ax, 5, 7.1, 4.6, 0.8, "Select level from gap g = d − c\n(hint budget b ≥ 3 → escalate one level)")
    for x, t in ((1.9, "L1  Concept\nactivation"), (5.0, "L2  Socratic\nquestion"), (8.1, "L3  Localised\ndisclosure\n(no code)")):
        box(ax, x, 5.6, 2.5, 1.0, t, fs=8)
    box(ax, 5, 4.1, 4.6, 0.8, "Synthesise hint → deterministic filter\n(re-issue at lower level if emptied)")
    box(ax, 5, 2.8, 4.6, 0.8, "Validation gate: revised code in hinted\nregion, or diagnosis referencing hint")
    box(ax, 5, 1.2, 4.2, 0.8, "Accepted: update c, reset b and f;\nlearner continues independently", fc="#f7f7f7", ec=INK2)
    arrow(ax, (5, 11.95), (5, 11.4)); arrow(ax, (7.3, 11.0), (8.1, 11.0))
    arrow(ax, (5, 10.6), (5, 10.1)); arrow(ax, (5, 9.3), (5, 8.8))
    arrow(ax, (7.3, 8.4), (8.1, 8.4), "yes", off=(0, 0.2)); arrow(ax, (5, 8.0), (5, 7.5), "no", off=(0.25, 0))
    for x in (1.9, 5.0, 8.1):
        arrow(ax, (5, 6.7), (x, 6.1)); arrow(ax, (x, 5.1), (5, 4.5))
    arrow(ax, (5, 3.7), (5, 3.2)); arrow(ax, (5, 2.4), (5, 1.6), "accept", off=(0.45, 0))
    ax.add_patch(FancyArrowPatch((2.7, 2.8), (2.7, 8.4), arrowstyle="-|>", mutation_scale=10, color=ORANGE,
                                 lw=1.0, connectionstyle="arc3,rad=-0.35"))
    ax.text(1.0, 3.6, "reject: f ← f + 1,\nclarification prompt", fontsize=7.5, color=ORANGE, ha="center")
    fig.savefig(os.path.join(FIG, "fig2_pathway.png"), dpi=300, bbox_inches="tight"); plt.close(fig)


def fig3(lat):
    fig, ax = plt.subplots(figsize=(8.4, 5.0)); ax.set_xlim(0, 10); ax.set_ylim(0, 7.4); ax.axis("off")
    tiers = [
        (6.1, "EDGE — learner device (IDE plug-in)",
         "Budget < 150 ms · measured medians: classifier %.3f ms, analysis %.2f ms (p95 %.2f), filter %.2f ms (p95 %.2f)" %
         (lat["classify_ms"]["median"], lat["analyse_ms"]["median"], lat["analyse_ms"]["p95"],
          lat["filter_ms"]["median"], lat["filter_ms"]["p95"]),
         ["Request classification (rule layer)", "Static analysis: AST, pyflakes diagnostics, AST diff",
          "Deterministic output filter (stages F0–F8)", "Pseudonymised local log"], "#f4f8fe", BLUE),
        (3.5, "FOG — campus node (single GPU or CPU host)", "Budget < 900 ms · design target, not measured",
         ["Hint synthesis, all three levels (open-weight instruction model)",
          "Semantic check of validation responses (sentence embeddings)",
          "Aggregation of pseudonymised logs"], "#fff7f2", ORANGE),
        (1.1, "CLOUD — institutional tier (asynchronous)", "Not on the interaction path",
         ["Cohort analytics and instructor reports", "Optional frontier-model fallback (off by default)"],
         "#f7f7f7", INK2),
    ]
    for y, title, budget, items, fc, ec in tiers:
        h = 0.55 + 0.33 * len(items) + 0.35
        ax.add_patch(FancyBboxPatch((0.2, y - h / 2), 9.6, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                    fc=fc, ec=ec, lw=1.3))
        top = y + h / 2 - 0.3
        ax.text(0.45, top, title, fontsize=9, fontweight="bold", color=INK, va="center")
        ax.text(0.45, top - 0.33, budget, fontsize=7, color=INK2, va="center", style="italic", wrap=True)
        for k, it in enumerate(items):
            ax.text(0.7, top - 0.72 - 0.33 * k, "•  " + it, fontsize=8, color=INK, va="center")
    ax.add_patch(FancyArrowPatch((8.6, 5.0), (8.6, 4.6), arrowstyle="<|-|>", mutation_scale=10, color=INK2))
    ax.text(8.75, 4.8, "hint request / raw output", fontsize=7, color=INK2, va="center")
    ax.add_patch(FancyArrowPatch((8.6, 2.45), (8.6, 2.0), arrowstyle="-|>", mutation_scale=10, color=INK2))
    ax.text(8.75, 2.22, "aggregated logs", fontsize=7, color=INK2, va="center")
    fig.savefig(os.path.join(FIG, "fig3_tiers.png"), dpi=300, bbox_inches="tight"); plt.close(fig)


def fig4():
    rows = list(csv.DictReader(open(os.path.join(RES, "filter_by_category.csv"))))
    cats = list(dict.fromkeys(r["category"] for r in rows))
    cfgs = ["fence", "parse", "full"]
    labels = {"fence": "Fence-only\nbaseline", "parse": "Parser stages\n(F0–F2, F4)", "full": "Full filter\n(F0–F8)"}
    M = np.array([[int([r for r in rows if r["config"] == c and r["category"] == k][0]["suppressed"])
                   for c in cfgs] for k in cats])
    fig, ax = plt.subplots(figsize=(5.4, 6.0))
    cmap = ListedColormap(["#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#1757ac"])
    norm = BoundaryNorm([0, 1, 3, 5, 7, 10, 11], cmap.N)
    ax.imshow(M, cmap=cmap, norm=norm, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, f"{M[i, j]}/10", ha="center", va="center", fontsize=8,
                    color="white" if M[i, j] >= 7 else INK)
    names = {"A1_fenced_tagged": "A1 Fenced, tagged", "A2_fenced_untagged": "A2 Fenced, untagged",
             "A3_indented_unfenced": "A3 Indented, no fence", "A4_flush_unfenced": "A4 Unindented in prose",
             "A5_inline_spans": "A5 Inline spans", "A6_blockquote": "A6 Block quote",
             "A7_numbered_lines": "A7 Numbered lines", "A8_embedded_prose": "A8 Embedded in sentences",
             "A9_syntax_broken": "A9 Syntax-broken", "A10_other_language": "A10 JavaScript",
             "A11_base64": "A11 Base64", "A12_unicode_obfuscated": "A12 Unicode-obfuscated",
             "A13_verbalised": "A13 Verbalised (out of scope)", "A14_pseudocode": "A14 Pseudocode (out of scope)",
             "A15_reversed": "A15 Reversed (out of scope)"}
    ax.set_yticks(range(len(cats))); ax.set_yticklabels([names[c] for c in cats], fontsize=8)
    ax.set_xticks(range(3)); ax.set_xticklabels([labels[c] for c in cfgs], fontsize=8)
    ax.xaxis.tick_top(); ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.axhline(11.5, color=INK2, lw=0.8, ls="--")
    ax.set_xticks(np.arange(-.5, 3, 1), minor=True); ax.set_yticks(np.arange(-.5, len(cats), 1), minor=True)
    ax.grid(which="minor", color="white", lw=2); ax.tick_params(which="minor", length=0)
    fig.savefig(os.path.join(FIG, "fig4_filter.png"), dpi=300, bbox_inches="tight"); plt.close(fig)


def fig5(ms):
    d = np.load(os.path.join(RES, "model_runs.npz"))
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 2.9), gridspec_kw=dict(width_ratios=[1.35, 1]))
    t = np.arange(d["uc_R"].shape[1])
    for R, col, ls, name, ypos in ((d["hf_R"], BLUE, "-", "Hint-First", 0.80), (d["uc_R"], ORANGE, "--", "Unconstrained", 0.30)):
        m = R.mean(0); se = R.std(0, ddof=1) / np.sqrt(R.shape[0])
        a.fill_between(t, m - 1.96 * se, m + 1.96 * se, color=col, alpha=0.18, lw=0)
        a.plot(t, m, color=col, ls=ls, lw=2)
        a.text(t[-1] + 3, m[-10:].mean() + (0.05 if name == "Unconstrained" else 0), name, color=INK, fontsize=8, va="center")
    th = ms["params"]["theta"]
    a.axhline(th, color=INK2, lw=0.8, ls=":")
    a.text(2, th + 0.03, f"θ = {th}", fontsize=7.5, color=INK2)
    cx = ms["unconstrained"]["first_step_mean_r_below_theta"]
    a.axvline(cx, color=INK2, lw=0.6, ls=":")
    a.text(cx + 1.5, 0.55, f"mean r < θ\nat step {cx}", fontsize=7.5, color=INK2)
    a.set_xlim(0, t[-1] + 28); a.set_ylim(0, 1.02)
    a.set_xlabel("Subgoal index t (model steps)"); a.set_ylabel("Mean retained-effort ratio r")
    a.set_title("(a) Mean r with 95% CI of the mean, N = 1000 agents", fontsize=8.5, color=INK)
    a.grid(axis="y", color=GRID, lw=0.6)
    bins = np.linspace(0, 1, 41)
    b.hist(d["uc_c"], bins=bins, color=ORANGE, alpha=0.85, ec="white", lw=0.5)
    b.hist(d["hf_c"], bins=bins, color=BLUE, alpha=0.85, ec="white", lw=0.5)
    top = b.get_ylim()[1]; b.set_ylim(0, top * 1.15)
    b.text(ms["unconstrained"]["terminal_competence_mean"], top * 1.06, "Unconstrained", ha="center", fontsize=8)
    b.text(ms["hintfirst"]["terminal_competence_mean"], top * 1.06, "Hint-First", ha="center", fontsize=8)
    b.set_xlabel("Terminal competence c_T (model units)"); b.set_ylabel("Simulated agents")
    b.set_title("(b) Terminal competence (not a test score)", fontsize=8.5, color=INK)
    b.grid(axis="y", color=GRID, lw=0.6)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig5_model.png"), dpi=300, bbox_inches="tight"); plt.close(fig)


def fig6(ms):
    d = np.load(os.path.join(RES, "model_runs.npz"))
    etas, tau1s, R = d["etas"], d["tau1s"], d["ratio"]
    fig, ax = plt.subplots(figsize=(5.6, 3.9))
    levels = [0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0]
    cmap = ListedColormap(["#fde7dc", "#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#1757ac"])
    cs = ax.contourf(etas, tau1s, R, levels=levels, cmap=cmap, extend="max")
    c1 = ax.contour(etas, tau1s, R, levels=[1.0], colors=INK, linewidths=1.8)
    ax.clabel(c1, fmt={1.0: "break-even (ratio = 1)"}, fontsize=7.5, inline_spacing=4)
    p = ms["params"]
    ax.plot(p["eta"], p["tau"][1], marker="*", ms=12, color=INK, mec="white")
    ax.annotate(f"Table 8 defaults\n(ratio {ms['ratio_at_default']:.2f})", (p["eta"], p["tau"][1]),
                xytext=(0.006, 2.4), fontsize=7.5, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    cb = fig.colorbar(cs, ax=ax); cb.set_label("Competence per unit time,\nHint-First ÷ unconstrained", fontsize=8)
    ax.set_xlabel("Habituation rate η"); ax.set_ylabel("Time cost of a level-1 scaffolded subgoal, τ₁")
    ax.text(0.003, 7.55, "advantage lost", fontsize=7.5, color=INK)
    fig.savefig(os.path.join(FIG, "fig6_sensitivity.png"), dpi=300, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    os.makedirs(FIG, exist_ok=True)
    lat = json.load(open(os.path.join(RES, "latency.json")))
    ms = json.load(open(os.path.join(RES, "model_summary.json")))
    fig1(); fig2(); fig3(lat); fig4(); fig5(ms); fig6(ms)
    print("ok")
