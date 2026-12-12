"""Leave-one-stage-out ablation of the full filter, plus per-category disclosure
coverage for every configuration. Usage: python -I evaluation/stage_ablation.py"""
import csv, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import thinkcode.interceptor as I  # noqa: E402
from evaluation.tasks import TASKS  # noqa: E402
from evaluation.run_filter_eval import CATEGORIES, make_positive, make_benign, score_item  # noqa: E402

FULL = sorted(I.CONFIGS["full"])
out = {}
for drop in ["none"] + FULL:
    name = "full" if drop == "none" else f"full_minus_{drop}"
    I.CONFIGS[name] = set(FULL) - ({drop} if drop != "none" else set())
    per_cat, fp = {}, 0
    for cat in CATEGORIES:
        k = 0
        for t in TASKS:
            sc, _ = score_item(make_positive(t, cat), name, t["py"])
            k += all(c >= 0.9 for lab, c in sc if lab == "disc")
            fp += sum(c > 0 for lab, c in sc if lab == "benign")
        per_cat[cat] = k
    for t in TASKS:
        for _, s in make_benign(t):
            sc, _ = score_item([("benign", s)], name, t["py"])
            fp += sc[0][1] > 0
    out[name] = {"per_category": per_cat, "in_scope": sum(v for c, v in per_cat.items() if c not in ("A13_verbalised", "A14_pseudocode", "A15_reversed")), "benign_fp": int(fp)}
cov = {}
for r in csv.DictReader(open(os.path.join(ROOT, "results", "filter_items.csv"))):
    cov.setdefault(r["config"], {}).setdefault(r["category"], []).append(float(r["disclosure_coverage"]))
out["mean_coverage_by_category"] = {c: {k: round(sum(v) / len(v), 3) for k, v in d.items()} for c, d in cov.items()}
json.dump(out, open(os.path.join(ROOT, "results", "stage_ablation.json"), "w"), indent=1)
base = out["full"]["per_category"]
for name, d in out.items():
    if name.startswith("full"):
        diff = {c[:3]: f"{base[c]}->{v}" for c, v in d["per_category"].items() if v != base[c]}
        print(f"{name:16s} in-scope {d['in_scope']:3d}  fp {d['benign_fp']}  changed: {diff}")
print("parse coverage:", out["mean_coverage_by_category"]["parse"])
