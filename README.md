# What does a back-to-back cost an NBA team?

A scrolling story about one night: Detroit lost by 27 in Atlanta, the day after another
game. Was it tired legs?

**[Read it here](https://josedv82.github.io/NBA-Back-To-Back-Impact/)**

<p><img src="images/screens.PNG" width="900" alt="Four screens of the story: the cover, nine seasons of back-to-backs, the cost season by season, and the forecast for the game" /></p>

A back-to-back costs a team about two and a half points. The page shows where that number
comes from, how sure I am of it, and what it looks like for your team.

Each team has its own link, with its own picture when you share it:
[/det/](https://josedv82.github.io/NBA-Back-To-Back-Impact/det/),
[/nyk/](https://josedv82.github.io/NBA-Back-To-Back-Impact/nyk/),
[/lal/](https://josedv82.github.io/NBA-Back-To-Back-Impact/lal/) and so on.

## It updates by itself

GitHub Actions makes the page again three times a day, with the same data and the same model
as [NBA Schedule Density](https://josedv82.github.io/NBA-Game-Density-App/web/):

| What | Where it comes from |
|---|---|
| Games, rest, trips and time zones | [airball API](https://github.com/josedv82/airball_api), `/v1/schedule` |
| Forecasts and how often they're right | [NBA_Schedule_XGBoost_Classifier](https://github.com/josedv82/NBA_Schedule_XGBoost_Classifier), the model's saved files |

The page has no model of its own. The latest numbers are in
[`made.json`](https://josedv82.github.io/NBA-Back-To-Back-Impact/made.json):

```python
import requests

m = requests.get("https://josedv82.github.io/NBA-Back-To-Back-Impact/made.json").json()
print(m["to"], m["games"], m["cost"], m["range"])
for season, s in m["seasons"].items():
    print(season, s["cost"], "from", s["from"], "to", s["to"])
```

```
2026-12-27 9779 2.47 [1.9, 3.0]
2018-19 2.13 from 0.53 to 3.72
2019-20 2.7 from 0.95 to 4.44
2020-21 1.25 from -0.42 to 2.92
2021-22 2.32 from 0.7 to 3.94
2022-23 2.47 from 0.89 to 4.05
2023-24 3.0 from 1.31 to 4.69
2024-25 3.18 from 1.53 to 4.83
2025-26 2.65 from 0.93 to 4.36
2026-27 3.43 from 0.31 to 6.55
```

Points lost on a back-to-back against a team that had the night off, with the 95% range.

## What doesn't move

The night of the story never changes. The injury screens, the shot numbers and the long science
section come from a study that stops on 23 December 2026, and the page says so.

## Run it

```sh
pip install -r requirements.txt
python -m unittest discover tests
python build.py                  # makes _site/, needs Chrome for the 30 share pictures
python build.py --no-pictures    # without them
```

| File | What it does |
|---|---|
| `get_data.py` | Asks the API and the model's site. Keeps the last good answer |
| `work_out.py` | Rest, trips, the regression and every number that moves |
| `build.py` | Checks the numbers, writes them into the sentences and saves the page |
| `team_pages.py` | The 30 team links and their pictures |
| `page/` | The story, its drawings, the science section and the fonts |

`build.py` also checks that the sentences are still true. If the data ever says something else,
it stops, tells you which line to rewrite, and leaves the page that is online alone.

## Licence

MIT. The fonts, Source Serif 4 and Inter, have the SIL Open Font License.
