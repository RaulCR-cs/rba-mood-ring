"""Check how often Qwen's quoted phrases really appear in the statement.

Each score's reason quotes the phrase that decided it, in single quotes. A phrase
with "..." in it is split at the dots and each piece is checked on its own.
A piece counts as word for word if it appears in the statement text, ignoring
case, spacing and curly quotes. Needs data/statements/, so run
get_statements.py first. Writes results/quote_check.json.
"""
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

# a quote opens after a space or bracket and closes before a space or punctuation,
# so the apostrophe in "Bank's" doesn't end it
QUOTE = re.compile(r"(?:^|(?<=[\s(\[\"]))'(.+?)'(?=$|[\s,.;:)\]!?])")


def norm(text: str) -> str:
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", text).strip().lower()


statements = pd.read_csv(ROOT / "data" / "statements.csv")
files = dict(zip(statements["id"], statements["file"]))

pieces = matched = 0
misses = []
with open(ROOT / "data" / "scores.jsonl", encoding="utf-8") as f:
    for line in f:
        row = json.loads(line)
        body = (ROOT / "data" / "statements" / files[row["id"]]).read_text(encoding="utf-8").split("\n\n", 1)[1]
        body = norm(body)
        for phrase in QUOTE.findall(row["reason"]):
            for piece in re.split(r"\.\.\.|\u2026", phrase):
                piece = norm(piece).strip(" .,;:")
                if not piece:
                    continue
                pieces += 1
                if piece in body:
                    matched += 1
                else:
                    misses.append({"id": row["id"], "quote": piece})

out = {"pieces": pieces, "word_for_word": matched, "misses": misses}
(ROOT / "results").mkdir(exist_ok=True)
(ROOT / "results" / "quote_check.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(f"{matched} of {pieces} quoted pieces appear word for word")
