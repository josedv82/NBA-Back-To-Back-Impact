"""Makes the page. Run it from this folder:

    pip install -r requirements.txt
    python build.py                 makes _site/
    python build.py --no-pictures   the same without the 30 share pictures (no Chrome needed)

1. get_data.py gets the games from the airball API and the forecasts from the model's own files.
2. work_out.py works out the numbers.
3. This file checks them, puts them in the page and saves it in _site/.

If a check fails it stops, and the page that is online stays as it is. The words of the story were
written for what the data said. If the data ever says something else, somebody has to rewrite that line.
"""
import base64
import json
import math
import os
import re
import shutil
import sys
from datetime import date, datetime, timezone

import get_data
import work_out

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.environ.get("SITE_URL", "https://josedv82.github.io/NBA-Back-To-Back-Impact/")
OUT = os.path.join(HERE, "_site")
NUMBERS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
MONTHS = "January February March April May June July August September October November December".split()

read = lambda f, mode="r": open(os.path.join(HERE, "page", f), mode).read()
whole = lambda v: int(math.floor(v + .5))           # 62.5 is 63, as in the app
word = lambda n: NUMBERS[n] if n < len(NUMBERS) else str(n)
big = lambda s: s[:1].upper() + s[1:]
many = lambda n: f"{n:,}"


def day(iso, year=True):
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]}" + (f" {d.year}" if year else "")


def halves(v):
    """2.47 is "two and a half"."""
    n = whole(v * 2)
    return word(n // 2) + (" and a half" if n % 2 else "")


def share(v):
    """0.64 is "two games out of three"."""
    for at, text in ((1 / 2, "half the games"), (2 / 3, "two games out of three"), (3 / 4, "three games out of four")):
        if abs(v - at) < .04:
            return text
    return f"{whole(v * 100)} games out of 100"


def check(n, story, forecasts, last):
    """Everything that has to be true before the page goes online."""
    wrong = []

    def must(ok, text):
        if not ok:
            wrong.append(text)
    # the data
    games, years = len(n["games"]), len(n["seasons"])
    must(len(n["teams"]) == 30 and sorted(story["names"]) == n["teams"], "there should be 30 teams")
    must(games >= last.get("games", 0) - 5, f"there are fewer games than last time ({games} now, {last.get('games')} before)")
    must(n["to"] >= last.get("to", ""), f"the last game is older than last time ({n['to']})")
    must(abs(n["cost"] - last.get("cost", n["cost"])) < .3, f"the cost jumped from {last.get('cost')} to {n['cost']}")
    night = n["games"][n["here"]]
    must(night[3] == 27 and night[4] == -1, "Atlanta should beat Detroit by 27, with only Detroit on a back-to-back")
    # the model: the page tells the story of one forecast, so it has to be the forecast of the model's own files
    steps, feed = forecasts.get(work_out.SEASON, (None, None))
    if steps:                               # it leaves the model's site after five seasons
        g = next(g for g in feed["games"] if (g["d"], g["h"]) == work_out.NIGHT[:2])
        now = work_out.path(steps, g["id"])
        must(len(now) == len(story["steps"]["p"]) and max(abs(a - b) for a, b in zip(now, story["steps"]["p"])) < .05,
             "the model's forecast for Detroit in Atlanta is not the one in the story")
        z = [work_out.number(work_out.NIGHT[0]), *(n["teams"].index(t) for t in work_out.NIGHT[1:])]
        now = [q[3:] for q in n["of_the_season"] if q[:3] == z]
        must(now and max(abs(a - b) for a, b in zip(now[0], story["push"])) < .15,
             "what moved the forecast for Detroit in Atlanta is not what the story says")
    must(n["elo_gap"] < .01, f"the Elo here is not the model's Elo (off by {n['elo_gap']:.2f})")
    must(len(n["push"]) > 1000, "there are too few forecasts")
    # the words of the story
    home, stronger, right = n["right"]
    says = [
        ("It is about one basket", 1.75 <= n["cost"] < 3.25),
        ("It would take a lot of luck", n["lo"] > .5 and n["negative"] <= max(1, years // 5)),
        ("It costs more after a win, about twice as much", n["split"]["gap_from"] > 0 and 1.5 < n["split"]["won"] / n["split"]["lost"] < 3),
        ("Playing at home is wiped out by a back-to-back", 47 <= n["even"][0][0] <= 53),
        ("About half a win over a season", .3 < n["wins"] < .75),
        ("About 300 a season, nearly twice a night", 270 <= n["a_season"] <= 330),
        ("How good the available players are counts most", n["most"][0] == max(n["most"]) and n["most"][0] > .46),
        ("For Detroit in Atlanta it was the schedule, but only just",
         0 < abs(n["night_push"][3]) - max(abs(v) for v in n["night_push"][:3]) < 2.5),
        ("The model beats the stronger team, and that beats the home team", home < stronger < right)]
    for text, ok in says:
        must(ok, f'the story says "{text}", and the data doesn\'t any more. That line needs rewriting')
    if wrong:
        raise SystemExit("Stopped. The page online stays as it is.\n- " + "\n- ".join(wrong))


def texts(n):
    """The numbers inside the sentences: {{name}} in page.html and science.html."""
    one = sum(1 for g in n["games"] if g[4])
    years, minus = len(n["seasons"]), n["negative"]
    home, stronger, right = n["right"]
    p, games = n["record"]["right"], n["record"]["games"]
    off = 1.96 * (p * (1 - p) / games) ** .5
    low = min(v for _, _, v in n["nets"])
    night = -n["games"][n["here"]][5]
    f1 = lambda v: f"{v:.1f}"
    return {
        "site": SITE, "to": day(n["to"]), "games": many(len(n["games"])), "nine": word(years), "Nine": big(word(years)),
        "det": sum(1 for g in n["calendar"] if g[1]), "Two_and_a_half": big(halves(n["cost"])),
        "all_nine": f"all {word(years)}" if not minus else f"{word(years - minus)} of the {word(years)}",
        "cost": f1(n["cost"]), "lo": f1(n["lo"]), "hi": f1(n["hi"]), "night": whole(night), "rest": whole(night - n["cost"]),
        "expected": whole(n["expected"]), "in_b2b": whole(1 / n["share_b2b"]), "in_other": whole(1 / n["share_other"]),
        "pct_b2b": f1(n["share_b2b"] * 100), "pct_other": f1(n["share_other"] * 100),
        "won": f1(n["split"]["won"]), "lost": f1(n["split"]["lost"]), "home_wins": word(n["even"][1][0] - 50),
        "even": ", ".join(str(r[0]) for r in n["even"]),
        "even_ranges": "{} to {}, {} to {} and {} to {}".format(*(v for r in n["even"] for v in r[1:])),
        "pushes": many(len(n["push"])), "push_from": n["push_from"], "In_two_of_three": "In " + share(n["most"][0]),
        "usual": ", ".join(str(whole(v)) for v in n["usual"]),
        "first_players": whole(n["most"][0] * 100), "first_season": whole(n["most"][1] * 100), "first_out": whole(n["most"][2] * 100),
        "schedule_first": whole(n["most"][3] * 100),
        **{"np_" + k: f1(abs(v)) for k, v in zip(("players", "season", "out", "schedule"), n["night_push"])},
        "more_right": word(right - stronger), "right": right, "right_stronger": stronger, "right_home": home,
        "right_lo": whole((p - off) * 100), "right_hi": whole((p + off) * 100),
        "record_games": many(games), "record_label": n["record"]["label"],
        "eight": word(n["over"]), "unlucky": whole(-low), "a_season": whole(n["a_season"] / 10) * 10}


def page(n, story):
    """One file with everything inside: fonts, numbers and code."""
    t = texts(n)
    live = {k: n[k] for k in ("teams", "games", "nets", "calendar", "curve", "seasons", "push", "cost", "lo", "hi", "even", "right")}
    live["usual"] = [whole(v) for v in n["usual"]]
    live["upto"] = "" if n["season_over"] else day(n["to"], year=False)
    live["say"] = {"nine": t["nine"], "Nine": t["Nine"], "half": halves(n["cost"])}
    tight = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    b64 = lambda f: base64.b64encode(read(f, "rb")).decode()
    fill = lambda s: re.sub(r"\{\{(\w+)\}\}", lambda m: str(t[m[1]]), s)
    options = "".join(f'<option value="{k}"{" selected" if k == "DET" else ""}>{v}</option>'
                      for k, v in sorted(story["names"].items(), key=lambda q: q[1]))
    html = fill(read("page.html"))
    # "back-to-back" never breaks across two lines in the story
    i, j = html.index("<main>"), html.index("/*FOOT*/")
    stick = lambda s: re.sub("([Bb])ack-to-back", "\\1ack\u2060-\u2060to\u2060-\u2060back", s)
    html = html[:i] + re.sub(r">[^<]+", lambda m: stick(m[0]), html[i:j]) + html[j:]
    code = read("app.js")
    for s in ("had it worst: on a back-to-back", "were on a back-to-back", "worst back-to-back.", "The back-to-back was worth"):
        assert s in code, s
        code = code.replace(s, stick(s))
    for mark, text in (("/*FOOTCSS*/", read("science.css")), ("/*FOOT*/", fill(read("science.html"))), ("/*TEAMS*/", options),
                       ("/*SERIF*/", b64("serif.woff2")), ("/*INTER*/", b64("inter.woff2")),
                       ("/*LIVE*/", tight(live)), ("/*STORY*/", tight(story)), ("/*APP*/", code)):
        assert html.count(mark) == 1, mark
        html = html.replace(mark, text)
    left = re.findall(r"\{\{\w+\}\}", html)
    assert not left, left
    return html


def main():
    schedules = get_data.schedules()
    forecasts, card = get_data.forecasts()
    story = json.loads(read("story.json"))
    n = work_out.everything(schedules, forecasts, card, story["push"])
    n["right"] = [whole(card["all"][k] * 100) for k in ("home", "stronger", "right")]
    n["negative"] = sum(s[1] <= 0 for s in n["seasons"])
    n["elo_gap"] = work_out.elo_gap(schedules, forecasts)
    made = os.path.join(HERE, "made.json")
    last = json.load(open(made)) if os.path.exists(made) else {}
    check(n, story, forecasts, last)

    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page(n, story))
    # A phone upload can land as share.JPG; the site file is share.jpg either way.
    share = next(os.path.join(HERE, "page", name) for name in ("share.jpg", "share.JPG")
                 if os.path.exists(os.path.join(HERE, "page", name)))
    shutil.copy(share, os.path.join(OUT, "share.jpg"))
    import team_pages
    team_pages.write(n, story["names"], OUT, SITE, word, pictures="--no-pictures" not in sys.argv)
    with open(made, "w") as fh:
        json.dump({"made": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "to": n["to"], "games": len(n["games"]),
                   "back_to_backs": sum(1 for g in n["games"] if g[4]), "cost": n["cost"], "range": [n["lo"], n["hi"]],
                   "seasons": {y: {"cost": c, "from": lo, "to": hi} for y, c, lo, hi in n["seasons"]},
                   "forecasts": len(n["push"]), "model": forecasts[max(forecasts)][0]["made"]}, fh, indent=1)
        fh.write("\n")
    shutil.copy(made, OUT)
    print(open(made).read())


if __name__ == "__main__":
    main()
