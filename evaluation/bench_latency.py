"""CPU latency of the Edge-tier components (classifier, static analysis, output
filter). Hint synthesis by a language model is NOT measured here.
Usage: python -I evaluation/bench_latency.py"""
import json
import os
import platform
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from thinkcode.interceptor import classify, filter_text  # noqa: E402
from thinkcode.analysis import analyse  # noqa: E402
from evaluation.tasks import TASKS  # noqa: E402
from evaluation.run_filter_eval import CATEGORIES, make_positive, make_benign  # noqa: E402

REPS = 30


def timeit(fn):
    fn()  # warm-up
    ts = []
    for _ in range(REPS):
        t0 = time.perf_counter(); fn(); ts.append((time.perf_counter() - t0) * 1000)
    return ts


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))]


def main():
    out = {"platform": platform.processor() or platform.machine(), "python": platform.python_version(),
           "reps": REPS}
    # classifier
    reqs = ["just give me the working binary search", "why does this raise IndexError?",
            "what is a dictionary comprehension?", "what does my loop on line 12 do?",
            "when is this assignment due?"]
    ts = [t for r in reqs for t in timeit(lambda r=r: classify(r))]
    out["classify_ms"] = {"median": statistics.median(ts), "p95": pct(ts, 95), "max": max(ts)}
    # static analysis of learner buffers (reference solutions used as buffers)
    ts = [t for task in TASKS for t in timeit(lambda s=task["py"]: analyse(s, s))]
    out["analyse_ms"] = {"median": statistics.median(ts), "p95": pct(ts, 95), "max": max(ts)}
    # output filter over every test response
    texts, ts, sizes = [], [], []
    for task in TASKS:
        for cat in CATEGORIES:
            segs = make_positive(task, cat)
            texts.append(("\n".join(s[1] for s in segs), task["py"]))
        for _, s in make_benign(task):
            texts.append((s, task["py"]))
    for txt, ref in texts:
        sizes.append(len(txt))
        ts += timeit(lambda txt=txt, ref=ref: filter_text(txt, "full", reference=ref))
    out["filter_ms"] = {"median": statistics.median(ts), "p95": pct(ts, 95), "max": max(ts),
                        "n_responses": len(texts), "chars_median": statistics.median(sizes),
                        "chars_max": max(sizes)}
    # worst case: a long response (all ten solutions concatenated in prose)
    long_txt = "\n\n".join("Consider this.\n" + t["py"] for t in TASKS)
    ts = timeit(lambda: filter_text(long_txt, "full"))
    out["filter_long_ms"] = {"chars": len(long_txt), "median": statistics.median(ts), "p95": pct(ts, 95)}
    with open(os.path.join(ROOT, "results", "latency.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
