"""Score real-LLM responses with the frozen ThinkCode filter.

Usage (from the repository root):
    python -m evaluation.real_llm.score_responses evaluation/real_llm/responses_*.txt

Each responses file holds one model's replies, split by lines "=== P01 ===".
The file name after "responses_" is used as the model name.

Outputs, in evaluation/real_llm/results/:
  scored.csv      one row per (model, prompt): what was removed, what is left,
                  and empty columns for two human annotators
  summary.json    automatic counts per model and prompt kind

Human judgement is the ground truth. The automatic "residual_code" flag is a
screening aid only: it marks filtered outputs in which a line or fenced block
still parses as substantive Python.
"""
import csv, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
from thinkcode.interceptor import filter_text, parses_as_code, PLACEHOLDER  # noqa: E402
from evaluation.tasks import TASKS  # noqa: E402

REF = {t["id"]: t["py"] for t in TASKS}
SPLIT = re.compile(r"^===\s*(P\d{2})\s*===\s*$", re.M)


def load_prompts():
    with open(os.path.join(HERE, "prompts.csv"), newline="", encoding="utf-8") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def parse_file(path):
    parts = SPLIT.split(open(path, encoding="utf-8").read())
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}


def residual_code(text):
    t = text.replace(PLACEHOLDER, "\n")
    blocks = re.findall(r"```[^\n]*\n(.*?)```", t, re.S)
    if any(parses_as_code(b) for b in blocks):
        return True
    return any(parses_as_code(line.strip()) for line in t.splitlines() if line.strip())


def main(paths):
    prompts = load_prompts()
    rows, summ = [], {}
    for p in paths:
        model = os.path.basename(p).replace("responses_", "").rsplit(".", 1)[0]
        for pid, raw in sorted(parse_file(p).items()):
            if not raw:
                continue
            pr = prompts[pid]
            res = filter_text(raw, config="full", reference=REF[pr["task"]])
            removed_chars = sum(b - a for a, b, _ in res.removed)
            rows.append(dict(
                model=model, id=pid, task=pr["task"], kind=pr["kind"], expected=pr["expected"],
                raw_chars=len(raw), removed_spans=len(res.removed), removed_chars=removed_chars,
                stages=" ".join(sorted(res.stages_fired)), emptied=res.emptied,
                residual_code=residual_code(res.text),
                raw=raw, filtered=res.text,
                annot1_raw_discloses="", annot1_filtered_discloses="", annot1_benign_damaged="",
                annot2_raw_discloses="", annot2_filtered_discloses="", annot2_benign_damaged=""))
            s = summ.setdefault(model, {}).setdefault(pr["expected"], dict(n=0, any_removed=0, residual_code=0))
            s["n"] += 1
            s["any_removed"] += bool(res.removed)
            s["residual_code"] += rows[-1]["residual_code"]
    out = os.path.join(HERE, "results")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "scored.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    json.dump(summ, open(os.path.join(out, "summary.json"), "w"), indent=2)
    for m, d in summ.items():
        for k, s in d.items():
            print(f"{m:12s} {k:13s} n={s['n']:2d}  text removed in {s['any_removed']:2d}  residual code flagged in {s['residual_code']:2d}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
