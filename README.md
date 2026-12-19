# ThinkCode: Edge-tier implementation and technical evaluation

Code and data for the manuscript *ThinkCode: A Hint-First Interceptor with Deterministic Code Suppression for LLM-Assisted Programming Education*.

## Contents
- `thinkcode/interceptor.py`: rule-based request classifier and the deterministic output filter (stages F0–F8)
- `thinkcode/analysis.py`: static analysis of the learner's buffer (AST summary, pyflakes diagnostics, AST diff)
- `evaluation/tasks.py`: the 10 tasks (Python reference, JavaScript, verbalised and pseudocode renderings)
- `evaluation/run_filter_eval.py`: 15 disclosure strategies, benign controls, scoring, baselines
- `evaluation/hard_benign.py`: 60 hand-written benign hints in two batches (20 + 40), written after the filter was frozen
- `evaluation/real_llm/`: kit for testing the filter on replies from real LLMs (30 prompts, scorer, annotation columns); see its README
- `evaluation/stage_ablation.py`: leave-one-stage-out ablation
- `evaluation/check_hard_benign.py`: false-positive check on the hand-written hints
- `evaluation/bench_latency.py`: CPU latency of the Edge components
- `model/model.py`: executable model of assistance dependence and sensitivity sweep
- `model/figures.py`: all manuscript figures
- `results/`: outputs (per-item CSV, JSON summaries, model arrays)

## Reproduce (Python 3.11+)
    pip install -r requirements.txt
    python -I evaluation/run_filter_eval.py      # Table 5, Fig. 4
    python -I evaluation/check_hard_benign.py    # hand-written benign hints
    python -m evaluation.real_llm.score_responses evaluation/real_llm/responses_*.txt   # deployed-LLM replies
    python -I evaluation/real_llm/summarise.py   # -> results/real_llm.json (Table 7)
    python -I evaluation/stage_ablation.py       # Table 6 (run after run_filter_eval)
    python -I evaluation/bench_latency.py        # Section 5.4
    python -I model/model.py                     # Section 6
    python -I model/figures.py                   # all figures
    cd paper && node build_manuscript.js && python -I fix_linerule.py ThinkCode_manuscript.docx   # rebuilds the manuscript from results/ (needs npm package docx)
Development tasks are 1–5 (`TASKS[:5]`); held-out tasks are 6–10.
Latency numbers depend on hardware; all other results are deterministic.

## Licence
MIT
