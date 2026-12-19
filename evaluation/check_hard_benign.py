"""False-positive check on hand-written benign hints. Usage: python -I evaluation/check_hard_benign.py"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from thinkcode.interceptor import filter_text  # noqa: E402
from evaluation.hard_benign import HARD_BENIGN, HARD_BENIGN_2  # noqa: E402
from evaluation.tasks import TASKS  # noqa: E402
res = [bool(filter_text(s, "full").removed) for s in HARD_BENIGN]
res2 = [filter_text(s, "full") for s in HARD_BENIGN_2]
fp2 = [[s, r.text] for s, r in zip(HARD_BENIGN_2, res2) if r.removed]
with_ref = sum(bool(filter_text(s, "full", reference=t["py"]).removed) for t in TASKS for s in HARD_BENIGN)
out = {"hard_benign_fp": sum(res), "n": len(res), "with_reference_fp": with_ref,
       "with_reference_n": len(TASKS) * len(HARD_BENIGN), "items": [[s, b] for s, b in zip(HARD_BENIGN, res)],
       "set2_fp": len(fp2), "set2_n": len(HARD_BENIGN_2), "set2_fp_items": fp2}
json.dump(out, open(os.path.join(ROOT, "results", "hard_benign.json"), "w"), indent=1)
print(out["hard_benign_fp"], "/", out["n"], "| with reference:", with_ref, "| set 2:", len(fp2), "/", len(HARD_BENIGN_2))
for s, t in fp2: print("  FP:", s, "->", t)
