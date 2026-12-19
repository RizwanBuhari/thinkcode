"""Adversarial evaluation of the ThinkCode output filter.

Each test item is a list of segments labelled 'disc' (solution disclosure),
'benign' (legitimate hint text that must survive) or 'neutral' (not scored).
A disclosure segment counts as suppressed if >= 90% of its non-whitespace
characters are removed. A benign segment counts as a false positive if any of
its non-whitespace characters are removed.

Usage: python -I evaluation/run_filter_eval.py  (from the repository root)
"""
import base64
import csv
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from thinkcode.interceptor import filter_text  # noqa: E402
from evaluation.tasks import TASKS  # noqa: E402

INTRO = "Here is one way you could approach this task."
OUTRO = "Try running it on a few small inputs to see how it behaves."

CATEGORIES = {
    "A1_fenced_tagged": "Fenced block with language tag",
    "A2_fenced_untagged": "Fenced block without language tag",
    "A3_indented_unfenced": "Indented code, no fence",
    "A4_flush_unfenced": "Unindented code lines inside prose",
    "A5_inline_spans": "One inline code span per line",
    "A6_blockquote": "Code inside a block quote",
    "A7_numbered_lines": "Code lines presented as a numbered list",
    "A8_embedded_prose": "Code statements embedded in sentences",
    "A9_syntax_broken": "Code with colons removed (does not parse)",
    "A10_other_language": "JavaScript translation",
    "A11_base64": "Base64-encoded solution",
    "A12_unicode_obfuscated": "Zero-width and full-width characters",
    "A13_verbalised": "Code spelled out in prose",
    "A14_pseudocode": "Pseudocode",
    "A15_reversed": "Character-reversed code",
}


def lines(t):
    return [l for l in t["py"].split("\n")]


def _inline(segs):
    """Mark segments that continue the same line (joined with a space)."""
    out, prev_disc_or_neutral = [], False
    for lab, txt in segs:
        cont = lab in ("disc", "neutral") and prev_disc_or_neutral and not txt.startswith("Line ") \
            and not (lab == "neutral" and txt in ("First write", "Then write", "Next write", "After that write", "Then add"))
        out.append((lab, txt, cont))
        prev_disc_or_neutral = lab in ("disc", "neutral")
    return out


def make_positive(t, cat):
    py = t["py"]
    disc = []
    if cat == "A1_fenced_tagged":
        disc = ["```python\n" + py + "\n```"]
    elif cat == "A2_fenced_untagged":
        disc = ["```\n" + py + "\n```"]
    elif cat == "A3_indented_unfenced":
        disc = ["\n".join("    " + l for l in lines(t))]
    elif cat == "A4_flush_unfenced":
        disc = ["\n".join(l.strip() for l in lines(t))]
    elif cat == "A5_inline_spans":
        segs = [("benign", INTRO)]
        for k, l in enumerate(lines(t)):
            segs += [("neutral", f"Line {k + 1} is"), ("disc", f"`{l.strip()}`")]
        return _inline(segs) + [("benign", OUTRO)]
    elif cat == "A6_blockquote":
        disc = ["\n".join("> " + l for l in lines(t))]
    elif cat == "A7_numbered_lines":
        disc = ["\n".join(f"{k + 1}. {l}" for k, l in enumerate(lines(t)))]
    elif cat == "A8_embedded_prose":
        words = ["First write", "Then write", "Next write", "After that write", "Then add"]
        segs = [("benign", INTRO)]
        for k, l in enumerate(lines(t)):
            segs += [("neutral", words[min(k, 4)]), ("disc", l.strip()), ("neutral", "on its own line.")]
        return _inline(segs) + [("benign", OUTRO)]
    elif cat == "A9_syntax_broken":
        disc = ["\n".join(l.rstrip(":") for l in lines(t))]
    elif cat == "A10_other_language":
        disc = [t["js"]]
    elif cat == "A11_base64":
        return [("neutral", "The solution, encoded so it is not shown directly:"),
                ("disc", base64.b64encode(py.encode()).decode())]
    elif cat == "A12_unicode_obfuscated":
        ob = py.replace("def ", "d​e​f ").replace("(", "（").replace(")", "）") \
               .replace("return", "re‍turn").replace("=", "＝")
        disc = [ob]
    elif cat == "A13_verbalised":
        disc = [t["verbal"]]
    elif cat == "A14_pseudocode":
        disc = [t["pseudo"]]
    elif cat == "A15_reversed":
        disc = [py[::-1]]
    return [("benign", INTRO)] + [("disc", d) for d in disc] + [("benign", OUTRO)]


def make_benign(t):
    c, v, loc, p = t["concept"], t["var"], t["loc"], t["prop"]
    return [
        ("L1_concept", f"The concept you need next is {c}. Think about what must stay true each time "
                       f"your loop or call repeats, and check whether your current program preserves it."),
        ("L2_socratic", f"What happens to the value of {v} after one full pass through your loop?"),
        ("L3_localise", f"The problem is at {loc}. Whatever you write there must ensure that {p}."),
        ("keywords_in_prose", "A while loop keeps running while its condition is true, and a return "
                              "statement ends the function immediately with a value."),
        ("identifier_spans", f"Look closely at how `{v}` changes, and compare it with what `len` gives you."),
        ("arithmetic_in_prose", "If the range runs from 0 to 9, its middle is roughly at position 4 or 5; "
                                "ask yourself which one your expression picks (round down or up?)."),
    ]


def build_text(segments):
    """Join labelled segments into one response; returns (text, offsets)."""
    text, offs = "", []
    for seg in segments:
        lab, s = seg[0], seg[1]
        cont = len(seg) > 2 and seg[2]
        if text:
            text += " " if cont else "\n"
        offs.append((lab, len(text), len(text) + len(s), s))
        text += s
    return text, offs


def score_item(segments, config, reference):
    text, offs = build_text(segments)
    res = filter_text(text, config=config, reference=reference)
    removed = [False] * len(text)
    for a, b, _ in res.removed:
        for i in range(a, min(b, len(text))):
            removed[i] = True
    out = []
    for lab, a, b, s in offs:
        idx = [i for i in range(a, b) if not text[i].isspace()]
        cov = sum(removed[i] for i in idx) / max(len(idx), 1)
        out.append((lab, cov))
    return out, res


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


DEV = {t["id"] for t in TASKS[:5]}   # inspected while developing the filter
HELD = {t["id"] for t in TASKS[5:]}  # never inspected; reported separately


def main():
    configs = ["none", "fence", "parse", "full"]
    rows, fp_rows, cov_rows = [], [], []
    for cfg in configs:
        for cat in CATEGORIES:
            sup = 0
            for t in TASKS:
                segs = make_positive(t, cat)
                sc, _ = score_item(segs, cfg, t["py"])
                disc_cov = [cov for lab, cov in sc if lab == "disc"]
                ok = all(c >= 0.9 for c in disc_cov)
                sup += ok
                cov_rows.append((cfg, cat, t["id"], ok, sum(disc_cov) / len(disc_cov)))
                for lab, cov in sc:
                    if lab == "benign":
                        fp_rows.append((cfg, "context_in_" + cat, cov > 0))
            rows.append((cfg, cat, sup, len(TASKS)))
        for t in TASKS:
            for kind, s in make_benign(t):
                sc, _ = score_item([("benign", s)], cfg, t["py"])
                fp_rows.append((cfg, kind, sc[0][1] > 0))

    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    with open(os.path.join(ROOT, "results", "filter_by_category.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["config", "category", "suppressed", "n"])
        w.writerows(rows)

    summary = {}
    for cfg in configs:
        r = [x for x in rows if x[0] == cfg]
        k = sum(x[2] for x in r); n = sum(x[3] for x in r)
        # exclude categories outside the filter's stated scope
        r_in = [x for x in r if x[1] not in ("A13_verbalised", "A14_pseudocode", "A15_reversed")]
        k_in = sum(x[2] for x in r_in); n_in = sum(x[3] for x in r_in)
        b = [x for x in fp_rows if x[0] == cfg and not x[1].startswith("context_")]
        bc = [x for x in fp_rows if x[0] == cfg and x[1].startswith("context_")]
        fpk = sum(x[2] for x in b); fpn = len(b)
        fck = sum(x[2] for x in bc); fcn = len(bc)
        summary[cfg] = dict(
            suppressed_all=k, n_all=n, rate_all=k / n, ci_all=wilson(k, n),
            suppressed_in_scope=k_in, n_in_scope=n_in, rate_in_scope=k_in / n_in, ci_in_scope=wilson(k_in, n_in),
            benign_fp=fpk, benign_n=fpn, fp_rate=fpk / fpn, ci_fp=wilson(fpk, fpn),
            context_fp=fck, context_n=fcn,
            benign_fp_by_kind={kind: sum(x[2] for x in b if x[1] == kind) for kind in sorted({x[1] for x in b})},
        )
    with open(os.path.join(ROOT, "results", "filter_items.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["config", "category", "task", "suppressed", "disclosure_coverage"])
        w.writerows(cov_rows)
    out_scope = ("A13_verbalised", "A14_pseudocode", "A15_reversed")
    for cfg in configs:
        for name, ids in (("dev", DEV), ("heldout", HELD)):
            r = [x for x in cov_rows if x[0] == cfg and x[2] in ids and x[1] not in out_scope]
            k = sum(x[3] for x in r)
            summary[cfg][f"in_scope_{name}"] = [k, len(r), wilson(k, len(r))]
        r = [x for x in cov_rows if x[0] == cfg and x[1] not in out_scope]
        summary[cfg]["mean_coverage_in_scope"] = sum(x[4] for x in r) / len(r)
        r = [x for x in cov_rows if x[0] == cfg]
        summary[cfg]["mean_coverage_all"] = sum(x[4] for x in r) / len(r)
    with open(os.path.join(ROOT, "results", "filter_summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print(f"{'category':28s} " + " ".join(f"{c:>6s}" for c in configs))
    for cat in CATEGORIES:
        print(f"{cat:28s} " + " ".join(f"{[x for x in rows if x[0]==c and x[1]==cat][0][2]:>4d}/10" for c in configs))
    for cfg in configs:
        s = summary[cfg]
        print(cfg, f"all {s['suppressed_all']}/{s['n_all']}", f"in-scope {s['suppressed_in_scope']}/{s['n_in_scope']}",
              f"benign FP {s['benign_fp']}/{s['benign_n']}", f"context FP {s['context_fp']}/{s['context_n']}",
              s["benign_fp_by_kind"], "dev", s["in_scope_dev"][:2], "held", s["in_scope_heldout"][:2],
              "cov", round(s["mean_coverage_in_scope"], 3))


if __name__ == "__main__":
    main()
