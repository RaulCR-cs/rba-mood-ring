# RBA mood ring

[![tests](https://github.com/RaulCR-cs/rba-mood-ring/actions/workflows/tests.yml/badge.svg)](https://github.com/RaulCR-cs/rba-mood-ring/actions/workflows/tests.yml)

![Banner](assets/banner.png)

Side note: I made the banner above in Blender, from this project's own numbers. No AI images.

Every time the Reserve Bank of Australia announces a rate decision, it puts out a statement. I scored the tone of all 247 of them, from January 1990 to December 2026, with a language model running on my laptop. Then I checked whether that tone moves the Australian dollar and bond yields.

![The RBA cash rate since 1990, and the tone of every rate statement](assets/mood_ring.png)

## What I found

The tone tracks the rate cycle closely, but it's only a rough guide to the next decision. Of the 46 statements scored +2 (rises ahead), 22 were followed by a rise at the next meeting and 24 by a hold. The cut side is weaker: of the 37 scored -2, 5 were followed by a cut and 32 by a hold.

It depends on the period. Before 2008 the RBA mostly put out a statement only when it moved rates, and a hold usually came next, so just 3 of 16 "rises ahead" statements led straight to a rise. Since 2008 it's 19 of 30. Once you know what the RBA did that day, the tone still adds a little over the whole period (p = 0.004), but since 2008 I can't tell its effect from chance (p = 0.19).

On hold days, markets move against the cycle. Across the 148 statements where the RBA left rates alone, a more hawkish tone went with a weaker dollar and lower 2 year yields. That link comes from the rate cycle, and the split below is by which way rates were last moving:

![Average market move on days the RBA held rates](assets/holds.png)

After a run of rises, a hold took the dollar down 0.35% and 2 year yields down 4.3 basis points on average (39 holds). After a run of cuts it went the other way: the dollar up 0.31% and yields up 1.7 basis points (109 holds, 107 with bond data). With the last move in the model, the tone's effect drops to about zero (p = 0.76 for the dollar, 0.70 for yields).

My read: in a run of rises, traders half expect another one, so a hold lands as a small dovish surprise. I can't confirm that without data on what markets expected before each meeting.

## How it works

1. `scripts/get_statements.py` downloads every rate decision statement from rba.gov.au.
2. `scripts/get_market.py` downloads the cash rate history, the daily Australian dollar since 1983 and daily bond yields since 1995, all from the RBA.
3. `scripts/build_events.py` lines each statement up with that day's decision and the market move from the trading day before.
4. `scripts/score.py` sends each statement to Qwen 3.8 27B in LM Studio. It scores what the wording says about the next move, from -2 (cuts ahead) to +2 (rises ahead). It's told to ignore the decision itself, since every statement opens with it.
5. `scripts/analyse.py` runs the regressions (robust standard errors) and writes `results/results.json`.
6. `scripts/charts.py` draws the two charts.

The model is squeezed to 2 bits so it fits on an 8 GB laptop GPU (RTX 4060). It took about 11 seconds a statement and cost nothing to run.

## Checking the model

- Each score comes with a short reason quoting the statement. `scripts/check_quotes.py` looks for every quote in the text, splitting phrases with "..." at the dots: 480 of the 512 pieces appear word for word. Of the other 32, 13 only drop small words like "the". The other 19 are paraphrases, such as 'weak momentum' for "momentum in economic activity is weak".
- None of the 54 statements announcing a cut got a "rises ahead" score, and none of the 45 announcing a rise got a "cuts ahead" score.

## Limits

- Market moves are daily. Intraday prices would isolate the statement better.
- There's no data here on what markets expected before each meeting, so the surprise explanation is my reading of the pattern and hasn't been tested.
- Before 2008 the RBA mostly only spoke when it moved rates, so the early years have few statements.
- The scores are one model's reading. Three 2024 statements (6 August, 24 September and 5 November) got +2 even though the Board said it wasn't ruling anything in or out.
- Two days dominate the dollar data: 7 October 2008 and 19 March 2020, both down about 7.4%. Both were cuts, so they aren't in the hold day results, and the all-statement results keep the same sign without them (`results/results.json`).

## Run it yourself

```
pip install -r requirements.txt
python scripts/get_statements.py
python scripts/get_market.py
python scripts/build_events.py
python scripts/score.py
python scripts/analyse.py
python scripts/check_quotes.py
python scripts/charts.py
```

The statement texts aren't in the repo, so the first script downloads them. It waits a second between pages, so it takes a few minutes. Scoring needs LM Studio with the model downloaded. The scores are already in `data/scores.jsonl`, so you can skip straight to `analyse.py`.

The tests check the saved data and rerun the analysis against the numbers above:

```
python -m unittest discover -s tests -t . -v
```

## Project layout

```
scripts/get_statements.py   download every rate decision statement from rba.gov.au
scripts/get_market.py       download the cash rate, the Australian dollar and bond yields
scripts/build_events.py     line each statement up with its decision and the market move
scripts/score.py            score each statement with Qwen in LM Studio
scripts/analyse.py          the regressions, written to results/results.json
scripts/next_decision.py    finds the decision that came after each statement
scripts/check_quotes.py     check Qwen's quotes against the statements, into results/quote_check.json
scripts/charts.py           draw the two charts into assets/
prompts/score.txt           the instructions Qwen gets with each statement
data/                       the market data, the matched events and the scores
results/results.json        the regression results
results/quote_check.json    the quote check, with every miss listed
assets/                     the two charts
tests/                      checks on the data and results, run on every push
```

## Next steps

- Add market pricing from before each meeting (cash rate futures) so the surprise idea can be tested properly.
- Use prices from just before and after the 2:30 pm release instead of daily closes.
- Score each statement a second time, or with a second model, to see how stable the scores are.

Data: Reserve Bank of Australia. Code: MIT licence.
