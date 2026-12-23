"""Score every RBA statement with the local Qwen model in LM Studio.

Reads data/statements.csv, sends each statement with prompts/score.txt, and
appends one JSON line per statement to data/scores.jsonl. Statements already
scored are skipped, so it can be stopped and restarted at any time.

    python scripts/score.py            score everything not yet scored
    python scripts/score.py 5          score at most 5 (for a quick test)

--prompt and --out score them again with other instructions, into another file.
"""
import argparse
import csv
import json
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
URL = "http://127.0.0.1:1234/v1/chat/completions"
MODEL = "qwen3.8-27b"
LMS = Path.home() / ".lmstudio" / "bin" / "lms.exe"
MAX_CHARS = 16_000  # about 4k tokens of English, half the 8k context
SCHEMA = {
    "type": "object",
    "properties": {
        "outlook": {"type": "integer", "minimum": -2, "maximum": 2},
        "inflation_worry": {"type": "integer", "minimum": 0, "maximum": 3},
        "growth_worry": {"type": "integer", "minimum": 0, "maximum": 3},
        "reason": {"type": "string"},
    },
    "required": ["outlook", "inflation_worry", "growth_worry", "reason"],
}


def ensure_model() -> None:
    subprocess.run([str(LMS), "server", "start"], capture_output=True, timeout=60)
    if MODEL not in subprocess.run([str(LMS), "ps"], capture_output=True, text=True, timeout=60).stdout:
        # It unloads itself 15 minutes after the last statement, so the GPU is free again.
        subprocess.run([str(LMS), "load", MODEL, "--gpu", "max", "-c", "8192", "--ttl", "900", "-y"],
                       capture_output=True, timeout=300)


def score(prompt: str, text: str) -> dict:
    body = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt + "\n" + text[:MAX_CHARS]}],
        "max_tokens": 200,
        "temperature": 0,
        "reasoning_effort": "none",
        "response_format": {"type": "json_schema", "json_schema": {"name": "score", "schema": SCHEMA}},
    }
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        reply = json.load(r)
    return json.loads(reply["choices"][0]["message"]["content"])


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("limit", type=int, nargs="?")
    p.add_argument("--prompt", type=Path, default=ROOT / "prompts" / "score.txt")
    p.add_argument("--out", type=Path, default=ROOT / "data" / "scores.jsonl")
    return p.parse_args(argv)


def main() -> None:
    args = parse_args()
    limit, out = args.limit, args.out
    prompt = args.prompt.read_text(encoding="utf-8")
    done = set()
    if out.exists():
        done = {json.loads(l)["id"] for l in out.read_text(encoding="utf-8").splitlines() if l.strip()}
    rows = [r for r in csv.DictReader(open(ROOT / "data" / "statements.csv", encoding="utf-8"))
            if r["id"] not in done]
    rows = rows[:limit] if limit else rows
    print(f"{len(done)} already scored, {len(rows)} to go", flush=True)
    ensure_model()
    for i, r in enumerate(rows, 1):
        text = (ROOT / "data" / "statements" / r["file"]).read_text(encoding="utf-8").split("\n\n", 1)[1]
        t = time.time()
        try:
            s = score(prompt, text)
        except Exception as e:  # one bad reply shouldn't stop an overnight run
            print(f"{r['date']} failed: {e}", flush=True)
            continue
        s = {"id": r["id"], "date": r["date"], **s, "seconds": round(time.time() - t, 1)}
        with open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps(s) + "\n")
        print(f"[{i}/{len(rows)}] {r['date']} outlook {s['outlook']:+d}  {s['reason']}", flush=True)


if __name__ == "__main__":
    main()
