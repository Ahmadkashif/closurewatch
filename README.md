# closurewatch

Private colleges in the US close or merge every year, and students, staff and lenders often find out late. This tool gives each private non-profit college a chance of closing or merging within three years, from free public figures, and shows what drives it.

![The demo page: sliders for a made-up college and the chance the model gives it](demo/screenshot.png)

## Quick start

```sh
uv run closurewatch demo                                 # offline: recorded results and a what-if page in demo/index.html
uv run closurewatch rank --data SCORECARD.zip --top 25   # rank the colleges open now
uv run closurewatch rank --data SCORECARD.zip --state OH
```

`rank` needs the "All Data Files" zip (562 MB) from https://collegescorecard.ed.gov/data/. No college records are in this repo.

## How it works

1. Read one file per year since 2000 and join campuses that share a federal college number.
2. Turn each college's record into 20 figures: size, enrolment trend, students who return, tuition income, teaching spend, faculty pay, endowment and more.
3. A college has left when its number and its name both stop appearing.
4. A logistic model learns which figures came before an exit. The weights are in a readable JSON file.

Boosted trees were tried too. They did worse on the tuning years.

## Measured results

Tested on figures from 2014, 2017, 2020: 3,818 college records, 118 of which closed or merged within the next three files. Each test trained only on outcomes already published at that date. Settings were tuned on 2009 to 2011.

| Ranking by | Closures and mergers in the top 10% | AUC | Average precision |
|---|---|---|---|
| **closurewatch** | 40 of 118 | 0.802 | 0.108 |
| Small and shrinking | 43 of 118 | 0.761 | 0.092 |
| Fastest shrinking | 36 of 118 | 0.667 | 0.088 |
| Smallest first | 25 of 118 | 0.741 | 0.083 |

- **For a short list, a simple rule is as good.** Adding up a college's place by size and its place by three-year enrolment change found 43, against 40 for the model.
- **The model orders the whole list better.** The AUC gain over that rule has a 95% interval of 0.007 to 0.079. The average precision gain does not clear zero (-0.006 to 0.050).
- **The chances run a little low.** The highest fifth was given 7.4% on average and 8.4% left. The next fifth was given 1.7% and 4.8% left.
- Brier score 0.0297, against 0.0301 for giving every college the same chance.
- Among colleges with at least 250 undergraduates (77 exits), AUC is 0.838 against 0.786. Both find 33 in the top 10%.
- The newest file already marks 9 scored colleges as closed. A model given only 2023 figures had 4 of them in its top 10%.

The shipped model is fitted on 2003 to 2020: 22,679 records and 201 colleges that left.

## Limits

- Most exits are missed. Two in three were outside the top 10%.
- "Left" means the college vanished from the yearly files. That is usually a closure or a merger. It can also mean the college left federal student aid.
- Figures are about two years old when they are published, so a sudden crisis will not show.
- Exits are rare, so the test counts are small and the scores are uncertain.
- The Scorecard files hold later corrections. A real forecast would have used the figures as first published.
- Many high scores go to very small religious or specialist colleges. Some have been tiny and stable for years.
- A high chance is a reason to look closer. It is not a verdict on a college, and this is not financial or legal advice.

## Repeat the training

```sh
uv run --extra train closurewatch train --data SCORECARD.zip    # about 20 seconds
SCORECARD_ZIP=SCORECARD.zip uv run pytest                       # also repeats the published test
```

## Data

US Department of Education, College Scorecard. See [DATA_LICENSES.md](DATA_LICENSES.md). Code: MIT.
