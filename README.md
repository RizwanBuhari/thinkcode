# ThinkCode: Edge-tier implementation and technical evaluation

Code and data for the manuscript *ThinkCode: A Hint-First Interceptor with Deterministic Code Suppression for LLM-Assisted Programming Education*.

## Overview
AI tutors often give students finished code when a hint would teach them more. ThinkCode sits between the student and the language model. It classifies each request, asks the model for a hint, and removes solution code from the reply before the student sees it. The output filter uses fixed rules and calls no language model, so the same input always gives the same result.

![ThinkCode interaction flow](figures/fig1_interaction.png)

**Built with:** Python, `ast`, pyflakes, NumPy, Matplotlib

## Results
| Test | Result |
|---|---|
| Replies from three commercial chatbots that disclosed code, within the filter's scope | code removed in 57 of 57 |
| Hint replies from the same chatbots | 0 of 30 altered |
| Template-based disclosure attempts, within scope | 110 of 120 suppressed |
| Hand-written benign hints | 2 of 60 altered |

**Limits:** the filter works on syntax. It does not catch solutions described in words or pseudocode, and it misses code embedded in ordinary sentences in the template tests (0 of 10). It also lets through reversed code in the template tests.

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

## Authors
Muhammad Rizwan, Mustafa Irfan and Soniya Priyatharsini (Manipal Academy of Higher Education, Dubai) and Renjith Radhakrishnan (Tamara, UAE). See [CITATION.cff](CITATION.cff) to cite this software.

## Licence
MIT
