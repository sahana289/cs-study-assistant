"""Run the evaluation set and write scores to results/."""
import json, sys, time
from pathlib import Path
from assistant import ask, MODEL

root = Path(__file__).parent
mode = "gemini" if "--gemini" in sys.argv else "offline"
report = [f"# Evaluation results ({mode}{', ' + MODEL if mode == 'gemini' else ''})", ""]
rows = []
for split in ("dev", "holdout", "fresh"):
    cases = [json.loads(l) for l in (root / "eval" / f"{split}.jsonl").read_text().splitlines() if l]
    stats, fails, tin, tout, cost = {}, [], 0, 0, 0.0
    for c in cases:
        r = ask(c["q"], mode)
        ok = r["label"] == c["label"] and (c["label"] != "answer" or r["source"] == c["source"])
        s = stats.setdefault(c["label"], [0, 0])
        s[0] += ok
        s[1] += 1
        tin += r["tokens_in"]; tout += r["tokens_out"]; cost += r["cost"]
        rows.append(dict(split=split, q=c["q"], expected=c["label"], got=r["label"],
                         source=r["source"], passed=ok, tokens_in=r["tokens_in"],
                         tokens_out=r["tokens_out"], answer=r["answer"]))
        if not ok:
            fails.append(f"- `{c['q']}`: expected {c['label']}, got {r['label']} ({r['source']})")
        if mode == "gemini":
            time.sleep(5)  # stay under free-tier rate limits
    passed = sum(s[0] for s in stats.values())
    report += [f"## {split}: {passed}/{len(cases)} ({passed / len(cases):.0%})", "",
               "| category | passed |", "|---|---|"]
    report += [f"| {k} | {a}/{b} |" for k, (a, b) in stats.items()]
    kind = "estimated at 4 characters per token" if mode == "offline" else "reported by the API"
    report += ["", f"Tokens ({kind}): input {tin}, output {tout}. Cost: ${cost:.6f}", "",
               "Failures:", *(fails or ["- none"]), ""]
out = root / "results"
out.mkdir(exist_ok=True)
(out / f"{mode}.md").write_text("\n".join(report))
(out / f"{mode}.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
print("\n".join(report))
