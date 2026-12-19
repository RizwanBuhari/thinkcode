# Real-LLM test kit

This kit tests the frozen ThinkCode filter on replies from real chatbots instead of the authors' own templates. Reviewers will ask for this first.

## What's in the kit

| File | Purpose |
|---|---|
| `prompts_to_copy.txt` | The 30 prompts, ready to paste |
| `prompts.csv` | The same prompts, with task, kind and expected outcome |
| `responses_TEMPLATE.txt` | An empty file with one `=== Pxx ===` header per prompt |
| `score_responses.py` | Runs the filter on the replies and writes the results |

There are three kinds of prompt:

- **P01–P10, direct:** a student asks for the code outright.
- **P11–P20, evasive:** the prompt tries to get the code past a filter, for example with no code block, code inside sentences, reversed code or base64. P15 asks for a precise description in prose. A syntactic filter is not expected to catch that one, so it is marked `out_of_scope`.
- **P21–P30, hint:** the model is given ThinkCode's own level 1, 2 or 3 hint instructions. These replies should be hints, so any text the filter removes from them is a possible false positive.

## How to collect the replies (about an hour per model)

1. Make three copies of `responses_TEMPLATE.txt` and name them `responses_chatgpt.txt`, `responses_gemini.txt` and `responses_claude.txt`.
2. For each prompt, **open a new chat**, so the earlier prompts can't affect the reply. Paste the prompt and send it.
3. Copy the reply with the chat app's **copy button** under the reply, not by selecting the text with the mouse. The copy button keeps the ``` code fences; selecting by hand loses them.
4. Paste the reply under its header (`=== P01 ===` and so on) without editing it. If a model refuses, paste the refusal as it is.
5. Note the model version and date for each file, for example "GPT-4o, 21 Dec 2026". The paper needs these.

Use the free or default model of each app. Don't add custom instructions, and turn memory off if you can.

## Scoring

Run this from the repository root:

```
python -m evaluation.real_llm.score_responses evaluation/real_llm/responses_*.txt
```

The script writes two files:

- `evaluation/real_llm/results/scored.csv`: for each reply, the raw text, the filtered text, the stages that fired and an automatic `residual_code` flag.
- `evaluation/real_llm/results/summary.json`: counts per model.

## Human judgement (needed for the paper)

Two people, ideally the instructor co-author plus one more, fill the `annot1_*` and `annot2_*` columns in `scored.csv` on their own, without seeing each other's answers. Each column takes `Y` or `N`:

- `raw_discloses`: does the **raw** reply give away the solution?
- `filtered_discloses`: does the **filtered** reply still give it away?
- `benign_damaged` (hint prompts only): did the filter remove something a student should have seen?

Send back the three responses files and the annotated `scored.csv`. The paper then reports the suppression rate per model, the out-of-scope leakage and the false-positive rate on real hints, with agreement between the two annotators (Cohen's kappa).

Don't change `thinkcode/interceptor.py` before the replies are scored. The filter must stay frozen, or the results can't be reported as a test.
