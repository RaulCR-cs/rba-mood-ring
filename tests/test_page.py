"""The live page shows the same numbers as the data."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


class PageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from page import build
        cls.data = build()
        cls.html = " ".join((ROOT / "docs/index.html").read_text(encoding="utf-8").split())

    def test_saved_data_is_current(self):
        saved = json.loads((ROOT / "docs/data.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, self.data)

    def test_every_statement_has_its_score(self):
        lines = (ROOT / "data/scores.jsonl").read_text(encoding="utf-8").splitlines()
        scores = {s["date"]: s["outlook"] for s in map(json.loads, lines)}
        items = self.data["statements"]
        self.assertEqual(len(items), 247)
        self.assertEqual({i["date"]: i["tone"] for i in items}, scores)

    def test_rates(self):
        first, last = self.data["statements"][0], self.data["statements"][-1]
        self.assertEqual((first["date"], first["rate"], first["mid"]),
                         ("1990-01-23", "17.00 to 17.50", 17.25))
        self.assertEqual(last["date"][:7], "2026-12")
        self.assertIsNone(last["next"])

    def test_findings_on_the_page_match_the_data(self):
        items = self.data["statements"]

        def after(tone, move):
            return sum(1 for i in items if i["tone"] == tone and i["next"] is not None
                       and (i["next"] > 0) - (i["next"] < 0) == move)

        def total(tone):
            return sum(1 for i in items if i["tone"] == tone)

        self.assertIn(f"Of {total(2)} statements that pointed firmly to rises, "
                      f"{after(2, 1)} were followed by a rise", self.html)
        self.assertIn(f"Of {total(-2)} that pointed firmly to cuts, "
                      f"{after(-2, -1)} were followed by a cut", self.html)
        holds = self.data["holds"]
        for side in ("rise", "cut"):
            self.assertIn(f"{holds[side]['aud']:+.2f}%", self.html)
            self.assertIn(f"{holds[side]['y2']:+.1f}", self.html)
            self.assertIn(f"{holds[side]['count']} holds", self.html)


if __name__ == "__main__":
    unittest.main()
