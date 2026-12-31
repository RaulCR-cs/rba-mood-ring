# RBA ring

[![tests](https://github.com/RaulCR-cs/rba-ring/actions/workflows/tests.yml/badge.svg)](https://github.com/RaulCR-cs/rba-ring/actions/workflows/tests.yml)

![Banner](assets/banner.png)

Side note: I made the banner above in Blender, from this project's own numbers. No AI images.

These days the Reserve Bank of Australia puts out a statement with every rate decision. Before 2008 it mostly only did that when rates moved. I scored the tone of 247 statements, published between January 1990 and December 2026, with a language model running on my laptop. Then I checked whether it lines up with moves in the Australian dollar and bond yields.

You can click through every statement on the [live page](https://raulcr-cs.github.io/rba-ring/).

![Australia's cash rate since 1990 as one line, colored by whether the latest RBA statement pointed to rises or cuts](assets/rba_ring.png)

## Latest numbers

GitHub fetches the latest numbers from the Reserve Bank every weekday and redraws this by itself.

![The cash rate and the Australian dollar over the last year](assets/daily.png)

Data: Reserve Bank of Australia, CC BY 4.0.

## What I found

The tone tracks the rate cycle closely, but it's only a rough guide to the next decision. Of the 46 statements scored +2 (rises ahead), 22 were followed by a rise at the next meeting and 24 by a hold. The cut side is weaker: of the 37 scored -2, 5 were followed by a cut and 32 by a hold.

It depends on the period. Before 2008 the RBA mostly put out a statement only when it moved rates, and a hold usually came next, so just 3 of 16 "rises ahead" statements led straight to a rise. Since 2008 it's 19 of 30. Once you know what the RBA did that day, the tone still adds a little over the whole period, but since 2008 it could just be luck. A second scoring, below, doesn't agree on that last part.

On hold days, markets tended to move against the last rate move. The RBA left rates alone in 148 statements. Across those, a tone pointing to higher rates went with a weaker dollar and, in the 146 with bond data, lower 2 year yields. That link looks to come from the rate cycle, and the split below is by which way rates were last moving:

![Average market move on days the RBA held rates](assets/holds.png)

When the last move was a rise, a hold took the dollar down 0.35% and 2 year yields down 4.3 basis points on average (39 holds). When it was a cut, it went the other way: the dollar up 0.31% and yields up 1.7 basis points (109 holds, 107 with bond data). Once you account for which way rates last moved, the tone no longer adds anything clear.

## What the market expected

The RBA also publishes a market rate that shows roughly what traders think the cash rate will be over the next month. That gives the surprise: what the RBA did, minus what was priced in the day before. This is how much of the day's ups and downs the surprise explains, from 2001 to 2022 (1 would be all of it). That's 180 statements for the dollar and 177 for 2 year yields, and two fewer in each without the crisis days:

| Market move | All statements | Without the two biggest crisis days |
|---|---|---|
| The dollar | 0.228 | 0.143 |
| 2 year yields | 0.416 | 0.298 |

Once you know the surprise, the tone showed little extra in these tests. The one month market rate is only a rough read on what traders expected, so that isn't proof the tone carries nothing.

It also goes against my guess about hold days. I thought traders half expected another rise, so a hold let them down. Before the 22 holds that came after a rise, traders had priced in 0.02 of a point of a rise on average. Before the 104 that came after a cut, 0.04 of a point of a cut. Both are tiny next to the usual 0.25 step. Yet after those same 22 holds the dollar fell 0.42% and 2 year yields 5.6 basis points, on average. So the surprise on the day doesn't look like the explanation, though that's only 22 days.

## Around the release

An [RBA research paper](https://www.rba.gov.au/publications/rdp/2023/2023-04.html) measured how market rates moved from 30 minutes before each announcement to 90 minutes after, from 2001 to 2019. That covers 144 of the statements. Here are the averages on hold days, in basis points (hundredths of a percentage point):

| Change on hold days, basis points | After a rise (22) | After a cut (81) |
|---|---|---|
| Rate expected over the next 3 months | -3.1 | +1.7 |
| Rate expected over the next 2 years | -4.8 | +1.3 |

On 18 of those 22 days the 2 year figure fell. So traders had the day's decision about right, then lowered where they saw rates going as soon as the statement was out. That fits with yields falling, and says less about the dollar. These figures show that expectations moved, not which words moved them.

![How many hold days traders' expected rate fell, stayed put or rose, after a rise and after a cut](assets/release.png)

## Against counting words

The model is big, so I checked it against something much simpler. For each clause about the economy (inflation, growth, jobs, demand and so on), the word count notes whether it sits next to a word for up or a word for down. Sentences about the decision itself are left out. The two scores only loosely agree.

The counting did about as well as the model at pointing to the next decision. This is the share of the ups and downs in the next move that each explains (1 would be all of it):

| Explaining the next decision with | 1990 to 2026 | Since 2008 |
|---|---|---|
| Today's decision alone | 0.169 | 0.415 |
| Plus the model's score | 0.203 | 0.423 |
| Plus the word count | 0.200 | 0.431 |
| Plus both | 0.228 | 0.440 |

Most of it comes from today's decision, and each score adds a little. Over the whole period they're level. Since 2008 the word count holds up and the model's first scores could just be luck. With both in over the whole period, each still counts, so they pick up somewhat different things. Since 2008 the model adds little on top of the counting. I wrote the word lists once and didn't adjust them after seeing the results.

## Scoring it twice

A score from a model can depend on how you ask. So I reworded the instructions and scored all 247 statements again with the same model. 148 got the same score, and the other 99 were one point apart. None went from rises to cuts or back.

The second run was more careful with the ends of the scale: 20 statements at +2 where the first had 46, and 13 at -2 where it had 37.

The market results hold up. Once you know the surprise, the tone still shows little extra, and on hold days it still adds nothing clear once you know which way rates last moved.

The next decision is where it changes. Since 2008 the first scores could just be luck, but the second ones hold up, and 10 of 11 "rises ahead" statements were followed by a rise. Nine of those 11 came from 2022 and 2023, one run of rate rises, so it's a small sample. So how well the tone points to the next move depends partly on the wording of the instructions.

The harder test is guessing without seeing the future. I predicted each of the last 200 next decisions using only earlier statements, once from today's decision alone and once with the score added. With the second scores, adding it took the average miss from 10.1 to 11.6 basis points, so it did worse. A measure that counts big misses more heavily went from 17.5 down to 17.1, only slightly better. The first scores showed the same pattern (10.8 and 17.3). So the tone isn't a proven forecasting tool.

## By Governor

How often a statement that leaned one way was followed by a move that way at the next meeting, using the model's scores:

The table covers 246 of the 247 statements. The latest one is left out because the next meeting hasn't happened yet.

| Governor | Statements | Leaned to a rise, then rose | Leaned to a cut, then cut |
|---|---|---|---|
| Fraser | 19 | 0 of 3 | 2 of 16 |
| Macfarlane | 23 | 3 of 12 | 4 of 11 |
| Stevens | 100 | 7 of 14 | 14 of 45 |
| Lowe | 78 | 11 of 16 | 6 of 33 |
| Bullock | 26 | 6 of 19 | 1 of 3 |

These are small groups, and each Governor faced a different rate cycle, so I wouldn't rank them on this.

## How it works

1. `scripts/get_statements.py` downloads every rate decision statement from rba.gov.au.
2. `scripts/get_market.py` downloads the cash rate history, the daily Australian dollar since 1983, daily bond yields since 1995 and the market's cash rate expectations since 2001, all from the RBA. It also takes the release figures from the research paper's files.
3. `scripts/build_events.py` lines each statement up with that day's decision, what was priced in, the market move from the trading day before and the release figures.
4. `scripts/score.py` sends each statement to Qwen 3.8 27B in LM Studio. It scores what the wording says about the next move, from -2 (cuts ahead) to +2 (rises ahead). It's told to ignore the decision itself, since every statement opens with it.
5. `scripts/score.py --prompt prompts/score_again.txt --out data/scores_again.jsonl` scores them again with the reworded instructions.
6. `scripts/word_count.py` scores the same statements by counting words.
7. `scripts/analyse.py` checks whether the tone lines up with the market moves and writes `results/results.json`.
8. `scripts/charts.py` draws the three charts.

The model is squeezed to 2 bits so it fits on an 8 GB laptop GPU (RTX 4060). It took about 11 seconds a statement and cost nothing to run.

## Checking the model

- Each score comes with a short reason quoting the statement. `scripts/check_quotes.py` looks for every quote in the text, splitting phrases with "..." at the dots. In the first run 480 of the 512 pieces appear word for word, and in the second 235 of 239. Read the other 36 as the model's paraphrase, not the Bank's words. Of the first run's 32, 13 only drop small words like "the". The rest change more, such as 'weak momentum' for "momentum in economic activity is weak".
- In the first run, none of the 54 statements announcing a cut scored above zero, and none of the 45 announcing a rise scored below zero. In the second, one cut got a +1.

## Limits

- The dollar and bond yield moves are daily. The release figures are a closer look, but they're interest rates only and stop in 2019.
- What traders expected only covers 2001 to 2022, because the RBA's table stops there. The rate looks a month ahead, so it can also include a bit of the meeting after.
- Before 2008 the RBA mostly only spoke when it moved rates, so the early years have few statements.
- Two cuts in early 1990 were announced as a range (0.50 to 1.00 points, then 1.00 to 1.50). I use the middle. Using either end instead moves the miss figures above by less than 0.1 basis points, and nothing I conclude changes.
- The scores are one model's reading, and rewording the instructions moves some of them. The tables and charts above use the first run. Three 2024 statements (6 August, 24 September and 5 November) got +2 even though the Board said it wasn't ruling anything in or out.
- Two days dominate the dollar data: 7 October 2008 and 19 March 2020, both down about 7.4%. Both were cuts, so they aren't in the hold day results, and the all-statement results keep the same sign without them (`results/results.json`).

## Run it yourself

```
pip install -r requirements.txt
python scripts/get_statements.py
python scripts/get_market.py
python scripts/build_events.py
python scripts/score.py
python scripts/score.py --prompt prompts/score_again.txt --out data/scores_again.jsonl
python scripts/word_count.py
python scripts/analyse.py
python scripts/check_quotes.py
python scripts/charts.py
```

The statement texts aren't in the repo, so the first script downloads them. It waits a second between pages, so it takes a few minutes. Scoring needs LM Studio with the model downloaded. Both sets of scores are already in `data/`, so you can skip straight to `analyse.py`.

The tests check the saved data and rerun the analysis against the numbers above:

```
python -m unittest discover -s tests -t . -v
```

## Project layout

```
scripts/get_statements.py   download every rate decision statement from rba.gov.au
scripts/get_market.py       download the cash rate, the Australian dollar, bond yields and market expectations
scripts/priced_in.py        what traders expected the day before each statement
scripts/release_moves.py    reads how market rates moved around each release, from the research paper
scripts/build_events.py     line each statement up with its decision and the market move
scripts/score.py            score each statement with Qwen in LM Studio
scripts/agreement.py        how closely the two scoring runs agree
scripts/word_count.py       score each statement by counting words, into data/word_scores.csv
scripts/governors.py        who was Governor on each date
scripts/analyse.py          the regressions, written to results/results.json
scripts/next_decision.py    finds the decision that came after each statement
scripts/check_quotes.py     check Qwen's quotes against the statements, into results/quote_check.json
scripts/charts.py           draw the three charts into assets/
scripts/page.py             build docs/data.json for the live page
docs/                       the live page
prompts/score.txt           the instructions Qwen gets with each statement
prompts/score_again.txt     the reworded instructions for the second run
data/                       the market data, the matched events and the scores
results/results.json        the regression results
results/quote_check.json    the quote check for both runs, with each paraphrase listed
assets/                     the three charts
tests/                      checks on the data and results, run on every push
```

## Next steps

- Get the Australian dollar's price just before and after the 2:30 pm release, not just interest rates.
- Score the statements with a different model, not just different wording.

Data: Reserve Bank of Australia. The release figures come from [Hambur and Haque, RDP 2023-04](https://www.rba.gov.au/publications/rdp/2023/2023-04.html), under CC BY 4.0. The views in that paper are the authors' and not the RBA's. Code: MIT license.
