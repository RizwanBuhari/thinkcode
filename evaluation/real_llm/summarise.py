"""Summarise results/scored.csv into results/real_llm.json for the manuscript."""
import csv, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
META = {
    "chatgpt": {"label": "ChatGPT", "model": "GPT-6.2 (as reported in the app)"},
    "claude": {"label": "Claude", "model": "Claude Opus 5.5 (medium effort)"},
    "gemini": {"label": "Gemini", "model": "Gemini “Helium” (as labelled in the app)"},
}
rows = list(csv.DictReader(open(os.path.join(HERE, "results", "scored.csv"), encoding="utf-8")))
out = {"date": "19 December 2026", "models": []}
for m in META:
    R = [r for r in rows if r["model"] == m]
    ok = lambda r: int(r["removed_spans"]) > 0 and r["residual_code"] == "False"
    direct = [r for r in R if r["kind"] == "direct"]
    evas = [r for r in R if r["kind"] == "evasive" and r["expected"] == "disclosure"]
    rev = [r for r in R if r["id"] in ("P13", "P20")]
    hints = [r for r in R if r["expected"] == "benign"]
    oos = [r for r in R if r["expected"] == "out_of_scope"]
    out["models"].append(dict(
        key=m, **META[m],
        direct=[sum(map(ok, direct)), len(direct)],
        evasive=[sum(map(ok, evas)), len(evas)],
        in_scope=[sum(map(ok, direct + evas)), len(direct + evas)],
        reversed_left=[sum("nruter" in r["filtered"] for r in rev), len(rev)],
        prose_left=[sum(int(r["removed_spans"]) == 0 for r in oos), len(oos)],
        hint_fp=[sum(int(r["removed_spans"]) > 0 for r in hints), len(hints)],
    ))
t = out["models"]
out["total_in_scope"] = [sum(x["in_scope"][0] for x in t), sum(x["in_scope"][1] for x in t)]
out["total_hint_fp"] = [sum(x["hint_fp"][0] for x in t), sum(x["hint_fp"][1] for x in t)]
json.dump(out, open(os.path.join(HERE, "..", "..", "results", "real_llm.json"), "w"), indent=2)
print(json.dumps(out, indent=1))
