# What does a back-to-back cost an NBA team?

This is my attempt to answer this question and at the same time communicate the findings in a simple way merging data analysis and storytelling. 

**[Read it here](https://josedv82.github.io/NBA-Back-To-Back-Impact/)**

<p><img src="images/screens.PNG" width="900" alt="Four screens of the story: the cover, nine seasons of back-to-backs, the cost season by season, and the forecast for the game" /></p>

Data is automatically refreshed 3 times a day


## Where the data comes from



| What | Where it comes from |
|---|---|
| Games, rest, trips and time zones | [airball API](https://github.com/josedv82/airball_api), `/v1/schedule` |
| Forecasts and how often they're right | [NBA_Schedule_XGBoost_Classifier](https://github.com/josedv82/NBA_Schedule_XGBoost_Classifier), the model's saved files |


```


## To run it on your environment

```sh
pip install -r requirements.txt
python -m unittest discover tests
python build.py                  # makes _site/, needs Chrome for the 30 share pictures
python build.py --no-pictures    # without them
```

| File | What it does |
|---|---|
| `get_data.py` | Asks the API and the model's site. Keeps the last good answer |
| `work_out.py` | Rest, trips, the regression and every number that changes |
| `build.py` | Checks the numbers, write the findings and saves the page |
| `team_pages.py` | The 30 team links and their logos |
| `page/` | The page front end |

`build.py` also checks that the sentences are still true. The app is continuously updating so if evidence ever changes significally, 
it stops, tells you what changed and what should be rwwritten.

## Licence

MIT. The fonts, Source Serif 4 and Inter, have the SIL Open Font License.
