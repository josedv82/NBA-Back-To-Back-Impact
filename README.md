<div align="center">

<a href="https://josedv82.github.io/NBA-Back-To-Back-Impact/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/banner-dark.png" />
    <img src="images/banner-light.png" width="100%" alt="What is the impact of a Back-to-Back in the next game in the NBA? Next to it, a deflated basketball made of dots. Each dot is a game, and the blue ones are back-to-backs." />
  </picture>
</a>

# What does a back-to-back cost an NBA team?

This is my attempt to answer this question and at the same time communicate the findings in a simple way, merging data analysis and storytelling.

<a href="https://josedv82.github.io/NBA-Back-To-Back-Impact/"><img src="images/read-it-here.png" width="190" alt="Read it here" /></a>

[![Publish](https://github.com/josedv82/NBA-Back-To-Back-Impact/actions/workflows/publish.yml/badge.svg)](https://github.com/josedv82/NBA-Back-To-Back-Impact/actions/workflows/publish.yml)
![Games](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fjosedv82%2FNBA-Back-To-Back-Impact%2Fmain%2Fmade.json&query=%24.games&label=games&color=cc6b33)
![Back-to-backs](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fjosedv82%2FNBA-Back-To-Back-Impact%2Fmain%2Fmade.json&query=%24.back_to_backs&label=back-to-backs&color=1f5f9e)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-69635b)](LICENSE)

</div>

<br />

<a href="https://josedv82.github.io/NBA-Back-To-Back-Impact/"><img src="images/screens.PNG" width="100%" alt="Four screens of the story: the cover, nine seasons of back-to-backs, the cost season by season, and the forecast for the game" /></a>

> [!NOTE]
> Data is automatically refreshed 3 times a day.

## 📊 Where the data comes from

| What | Where it comes from |
|:---|:---|
| **Games, rest, trips and time zones** | [airball API](https://github.com/josedv82/airball_api), `/v1/schedule` |
| **Forecasts and how often they're right** | [NBA_Schedule_XGBoost_Classifier](https://github.com/josedv82/NBA_Schedule_XGBoost_Classifier), the model's saved files |

## 🛠️ To run it on your environment

```sh
pip install -r requirements.txt
python -m unittest discover tests
python build.py                  # makes _site/, needs Chrome for the 30 share pictures
python build.py --no-pictures    # without them
```

| File | What it does |
|:---|:---|
| [`get_data.py`](get_data.py) | Asks the API and the model's site. Keeps the last good answer |
| [`work_out.py`](work_out.py) | Rest, trips, the regression and every number that changes |
| [`build.py`](build.py) | Checks the numbers, writes the findings and saves the page |
| [`team_pages.py`](team_pages.py) | The 30 team links and their logos |
| [`page/`](page) | The page front end |

> [!IMPORTANT]
> `build.py` also checks that the sentences are still true. The app is continuously updating, so if evidence ever changes significantly, it stops, tells you what changed and what should be rewritten.

## 📄 Licence

[MIT](LICENSE). The fonts, Source Serif 4 and Inter, have the SIL Open Font License.
