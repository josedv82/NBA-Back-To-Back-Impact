"""Gets the data. Nothing here is worked out by this page.

Games      airball API          /v1/schedule?season=<start year>, one row per team and game
Forecasts  NBA_Schedule_XGBoost_Classifier, the files it saves for the density app:
             steps-<season>.json        the trained model and what moved each forecast
             win-chance-<season>.json   the forecasts
             model-card.json            how often the model is right

Answers are kept in .cache/. A season that is over is asked for again once a month.
If the API or the model's site doesn't answer, the last good copy is used.
"""
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

API = os.environ.get("API_BASE", "https://airball-api.onrender.com")
MODEL = os.environ.get("MODEL_BASE", "https://josedv82.github.io/NBA_Schedule_XGBoost_Classifier/app")
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")
FIRST = 2018
PAUSE = float(os.environ.get("PAUSE", 20))      # seconds. The API may need a minute to wake up.


class Missing(Exception):
    """The file is not there. Normal for a season the model does not have yet."""


def current_season(now=None):
    now = now or datetime.now(timezone.utc)
    return now.year if now.month >= 10 else now.year - 1


def ask(url, tries=6):
    for i in range(1, tries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "b2b-page"}), timeout=180) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise Missing(url)
            why = e
        except Exception as e:
            why = e
        print(f"  {url}: {why}", flush=True)
        if i < tries:
            time.sleep(PAUSE * i)
    raise RuntimeError(f"no answer from {url}")


def keep(name, url, days=0, good=lambda x: True):
    """The answer from url, or the last good one. days: how old a saved copy may be."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    saved = os.path.exists(path)
    if not (saved and days and time.time() - os.path.getmtime(path) < days * 86400):
        try:
            answer = ask(url)
            if not good(answer):
                raise RuntimeError(f"{url} looks incomplete")
            with open(path + ".new", "w") as fh:
                json.dump(answer, fh)
            os.replace(path + ".new", path)
            return answer
        except RuntimeError as e:
            if not saved:
                raise
            print(f"  kept the last copy of {name}: {e}", flush=True)
    with open(path) as fh:
        return json.load(fh)


def schedules():
    """{season: rows}, from 2018-19 to this season."""
    now = current_season()
    out = {}
    for y in range(FIRST, now + 1):
        try:
            a = keep(f"schedule-{y}.json", f"{API}/v1/schedule?season={y}", 30 if y < now else 0,
                     lambda x: len(x["data"]["games"]) >= 2000)
        except (Missing, RuntimeError):
            if y < now:
                raise
            continue                    # early October: the new season is not in the API yet
        out[y] = a["data"]["games"]
        print(f"schedule {y}: {len(out[y])} rows", flush=True)
    return out


def forecasts():
    """{season: (steps, win_chance)} for the seasons the model has published, newest first, and the model card."""
    out, y = {}, current_season()
    while len(out) < 2 and y >= FIRST:
        try:
            days = 30 if y < current_season() else 0
            out[y] = (keep(f"steps-{y}.json", f"{MODEL}/steps-{y}.json", days),
                      keep(f"win-chance-{y}.json", f"{MODEL}/win-chance-{y}.json", days))
            print(f"forecasts {y}: {len(out[y][1]['games'])} games", flush=True)
        except Missing:
            pass
        y -= 1
    return out, keep("model-card.json", f"{MODEL}/model-card.json")
