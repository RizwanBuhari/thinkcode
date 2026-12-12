"""False-positive check on hand-written benign hints. Usage: python -I evaluation/check_hard_benign.py"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from thinkcode.interceptor import filter_text  # noqa: E402
from evaluation.hard_benign import HARD_BENIGN  # noqa: E402
from evaluation.tasks import TASKS  # noqa: E402
res = [bool(filter_text(s, "full").removed) for s in HARD_BENIGN]
with_ref = sum(bool(filter_text(s, "full", reference=t["py"]).removed) for t in TASKS for s in HARD_BENIGN)
out = {"hard_benign_fp": sum(res), "n": len(res), "with_reference_fp": with_ref,
       "with_reference_n": len(TASKS) * len(HARD_BENIGN), "items": [[s, b] for s, b in zip(HARD_BENIGN, res)]}
json.dump(out, open(os.path.join(ROOT, "results", "hard_benign.json"), "w"), indent=1)
print(out["hard_benign_fp"], "/", out["n"], "| with reference:", with_ref)
