"""Score each statement by counting words, as a plain baseline for the model.

In each clause, a word about the economy next to a word for "up" counts one way
and next to a word for "down" counts the other. Unemployment runs the opposite
way. Sentences about the decision itself are left out, as the model was told to
ignore it. Writes data/word_scores.csv.
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

SUBJECT = re.compile(r"\b(inflation|prices?|costs?|wages?|growth|activity|economy|demand|spending|"
                     r"consumption|investment|employment|unemployment|labour|credit|borrowing|output)\b")
UP = re.compile(r"\b(increas\w*|ris(?:e|es|en|ing)|rose|higher|strong\w*|strengthen\w*|pick(?:ed|ing|s)? up|"
                r"accelerat\w*|firm\w*|robust|solid|buoyant|tight\w*|elevated)\b")
DOWN = re.compile(r"\b(decreas\w*|fall(?:s|en|ing)?|fell|lower\w*|weak\w*|declin\w*|slow\w*|soft\w*|"
                  r"moderat\w*|subdued|contract\w*|eas(?:e|ed|es|ing))\b")
DECISION = re.compile(r"cash rate|\bdecided\b")

def count(text: str) -> tuple[int, int]:
    """(clauses where the economy is heating up, clauses where it is cooling)."""
    up = down = 0
    text = " ".join(text.lower().split())
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if DECISION.search(sentence):
            continue
        for clause in re.split(r"[,;:]|\b(?:and|but|while|although|though)\b", sentence):
            subject = SUBJECT.search(clause)
            if not subject:
                continue
            rises, falls = len(UP.findall(clause)), len(DOWN.findall(clause))
            if subject.group() == "unemployment":
                rises, falls = falls, rises
            up += rises
            down += falls
    return up, down

def score(up: int, down: int) -> float:
    return (up - down) / (up + down) if up + down else 0.0

def main() -> None:
    rows = []
    for s in pd.read_csv(ROOT / "data" / "statements.csv").itertuples():
        body = (ROOT / "data" / "statements" / s.file).read_text(encoding="utf-8").split("\n\n", 1)[1]
        up, down = count(body)
        rows.append({"id": s.id, "up": up, "down": down, "score": round(score(up, down), 3)})
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / "data" / "word_scores.csv", index=False)
    print(f"{len(out)} statements, mean score {out.score.mean():+.2f}, "
          f"{(out.up + out.down == 0).sum()} with no matches")

if __name__ == "__main__":
    main()
