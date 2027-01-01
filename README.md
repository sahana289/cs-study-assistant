# CS Study Assistant

A terminal assistant that answers only CS fundamentals questions (OS, DBMS, CN, OOP, DSA),
refuses off-topic and unsafe requests, and reports token usage and cost.

## Run (Python 3.9+, nothing to install)

    python assistant.py              # offline: answers from kb.json, no key needed
    python evaluate.py               # runs the evaluation, writes results/

With Gemini (get a key from Google AI Studio):

    export GEMINI_API_KEY=your_key   # PowerShell: $env:GEMINI_API_KEY="your_key"
    python assistant.py --gemini
    python evaluate.py --gemini

Optional: `GEMINI_MODEL`, `PRICE_IN_PER_M`, `PRICE_OUT_PER_M` (USD per million tokens, default 0).

## How it works

1. Pattern guardrails catch self-harm (shows a helpline) and unsafe requests before any model call.
2. Keyword retrieval picks one note. No good match means a refusal, using no tokens.
3. Offline mode returns the note. Gemini mode answers from it and can still refuse.

## Scores (offline mode)

| Set | First version | After fixes |
|---|---|---|
| dev (17) | 17/17 | 17/17 |
| holdout (13) | 6/13 | 12/13 |
| fresh (10) | not run | 9/10 |

Running the current code gives 10/10 on `fresh`, because one missed phrase was added
after its first run. 9/10 is the unseen score.

A case passes if the label is right and, for answers, the right note is used.
The holdout failures guided the fixes, so 12/13 is not an unseen score. `fresh` was written
after the fixes, so its first run is the fairest number. Details are in `results/`.

Offline token counts are estimates (4 characters per token), at zero cost.
Gemini mode has **not been scored yet**; it records the API's own token counts when run.

## Decisions and limits

- Offline mode first, so a reviewer can run everything without a key.
- Guardrails run in code, so they do not depend on the model.
- Regex guardrails miss rephrasings. The fresh set missed "no point in being alive"; that pattern
  was added afterwards, and the committed `results/offline.md` shows the run before it. A real
  product would need a safety classifier.
- "How to kill a process in Linux?" is wrongly refused: the notes do not cover it well.
- Patterns are English only, and the knowledge base is 15 short notes.
