"""Check which of Qwen's quoted phrases really appear in the statement.

Each score's reason quotes the phrase that decided it, in single quotes. A phrase
with "..." in it is split at the dots and each piece is checked on its own.
A piece counts as word for word if it appears in the statement text, ignoring
case, spacing and curly quotes. Anything else is saved as a paraphrase, so it
isn't read as the Bank's own words. The model's answers are left as they are.
Needs data/statements/, so run get_statements.py first. Checks both scoring
runs and writes results/quote_check.json.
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


SMALL = {"a", "an", "the", "of", "that", "to"}


def trim(text: str) -> str:
    return " ".join(w for w in text.split() if w not in SMALL)


def check(reason: str, body: str):
    """How many pieces a reason quotes, and which of them aren't in the text."""
    body = norm(body)
    pieces, paraphrases = 0, []
    for phrase in QUOTE.findall(reason):
        for piece in re.split(r"\.\.\.|\u2026", phrase):
            piece = norm(piece).strip(" .,;:")
            if not piece:
                continue
            pieces += 1
            if piece not in body:
                paraphrases.append({"quote": piece, "only_small_words": trim(piece) in trim(body)})
    return pieces, paraphrases


def main():
    statements = pd.read_csv(ROOT / "data" / "statements.csv")
    files = dict(zip(statements["id"], statements["file"]))
    out = {}
    for run, name in [("first", "scores"), ("second", "scores_again")]:
        total, found = 0, []
        with open(ROOT / "data" / f"{name}.jsonl", encoding="utf-8") as f:
            for line in f:
                row = json.loads(line)
                body = (ROOT / "data" / "statements" / files[row["id"]]).read_text(encoding="utf-8").split("\n\n", 1)[1]
                pieces, paraphrases = check(row["reason"], body)
                total += pieces
                found += [{"id": row["id"], **p} for p in paraphrases]
        out[run] = {"pieces": total, "word_for_word": total - len(found), "paraphrases": found}
        print(f"{run} run: {total - len(found)} of {total} quoted pieces appear word for word")
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "quote_check.json").write_text(json.dumps(out, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
