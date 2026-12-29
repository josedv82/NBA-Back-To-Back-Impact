"""Works out every number of the page that moves with new games.

    games(rows)        one row per played game, with each team's rest and trip
    everything(...)    the numbers, as one dictionary

The cost of a back-to-back is a linear regression on the final score. Each team has its own
strength in each season, home court is one number, and the rest are the situations a team can
be in: days off, a trip, time zones crossed. See "What a back-to-back costs" on the page.
"""
import json
import math
from datetime import date, timedelta

import numpy as np
import pandas as pd

DAY0 = date(2018, 10, 1)                    # days on the page are counted from here
PHASES = {"regular", "play_in", "cup_final"}   # the playoffs are out: both teams get the same rest
ENOUGH = 250        # games before a new season joins the page, about the end of November
NIGHT = ("2026-12-23", "ATL", "DET")        # the game the story is about: day, home, visitors
SEASON = 2026                               # and its season, for Detroit's calendar
REST = ["b2b", "t34", "rest2", "rest3", "rest4"]
TRIP = ["travelled", "east1", "east2", "east3", "west1", "west2", "west3"]
ELO_K, ELO_HOME, ELO_START = 10.0, 40.0, 1500.0     # the same as in the forecast model
name = lambda y: f"{y}-{str(y + 1)[-2:]}"
chance = lambda v: 1 / (1 + np.exp(-v))
number = lambda d: (date.fromisoformat(d) - DAY0).days


# ---------- the games ----------
def team_games(rows):
    """One row per team and game: rest, trip and time zones since its last one."""
    g = pd.DataFrame(rows)
    g = g[g.season_phase.isin(PHASES)].drop_duplicates(["game_id", "team"])
    g = g.sort_values(["season", "team", "game_date_local"]).reset_index(drop=True)
    g["day"] = pd.to_datetime(g.game_date_local)
    by = g.groupby(["season", "team"])
    g["n"] = by.cumcount() + 1
    g["rest"] = by.day.diff().dt.days - 1
    g["b2b"] = (g.rest == 0).astype(int)
    g["t34"] = (by.day.diff(2).dt.days <= 3).astype(int)
    g["city"] = g.venue_city.fillna("").str.strip().replace("Brooklyn", "New York")
    home = g[g.is_home].groupby(["season", "team"]).city.first()
    before = g.groupby(["season", "team"]).city.shift(1)
    first = pd.Series([home.get((s, t), "") for s, t in zip(g.season, g.team)], index=g.index)
    before = before.fillna(first)
    g["travelled"] = (g.city.ne("") & before.ne("") & g.city.ne(before)).astype(int)
    shift = pd.to_numeric(g.tz_offset_change_hours, errors="coerce")
    g["zones"] = np.where((g.n == 1) | shift.isna(), 0, np.clip(np.floor(shift.fillna(0) + .5), -3, 3)).astype(int)
    g["last_margin"] = by.margin.shift(1).astype(float)
    return g


def games(rows):
    """One row per played game, seen from the home team. _h is the home team, _a the visitors."""
    t = team_games(rows)
    side = ["n", "rest", "b2b", "t34", "travelled", "zones", "last_margin"]
    h = t[t.is_home.astype(bool) & t.score_for.notna()]
    d = h.merge(t[["game_id", "team"] + side], left_on=["game_id", "opponent"], right_on=["game_id", "team"], suffixes=("_h", "_a"))
    d["margin"] = (d.score_for - d.score_against).astype(float)
    d["neutral"] = d.is_neutral_site.fillna(False).astype(bool)
    d = d.rename(columns={"game_date_local": "date", "team_h": "home", "opponent": "away", "season_phase": "phase"})
    d = d[["game_id", "season", "date", "home", "away", "neutral", "margin"] + [k + s for k in side for s in ("_h", "_a")]]
    return d.sort_values(["date", "home"]).reset_index(drop=True)


def elo(rows):
    """{game id: (home, visitors)} before each game, playoffs included. The model does it the same way."""
    r = pd.DataFrame(rows)
    r = r[r.is_home.astype(bool)].drop_duplicates("game_id").assign(tip=lambda q: q.tipoff_utc.fillna(q.game_date_local))
    now, out = {}, {}
    for g in r.sort_values(["tip", "game_date_local"]).itertuples():
        h, a = now.get(g.team, ELO_START), now.get(g.opponent, ELO_START)
        out[g.game_id] = (h, a)
        if g.score_for is None or pd.isna(g.score_for) or pd.isna(g.score_against):
            continue
        e = 1 / (1 + 10 ** (-(h + ELO_HOME - a) / 400))
        move = ELO_K * ((g.score_for > g.score_against) - e)
        now[g.team], now[g.opponent] = h + move, a - move
    return out


def elo_gap(schedules, forecasts):
    """The biggest difference between this Elo and the one in the model's files. It should be zero."""
    mine, worst = elo([r for y in schedules for r in schedules[y]]), 0.0
    for steps, feed in forecasts.values():
        names = [f[0] for f in feed["factors"]]
        h, a = names.index("Home Elo (model)"), names.index("Away Elo (model)")
        # A game's numbers are saved before tip-off, so a late score can leave the odd one behind. The middle one says it all.
        off = [max(abs(mine[i][0] - g[1][h]), abs(mine[i][1] - g[1][a])) for i, g in steps["games"].items() if i in mine and g[1][h] is not None]
        worst = max(worst, float(np.median(off)))
    return worst


# ---------- the regression ----------
def situations(d):
    """Home team minus visitors: 1 if the team was in that situation."""
    def kind(s):
        r, back, third = d["rest_" + s], d["b2b_" + s].eq(1), d["t34_" + s].eq(1)
        return np.select([back, third, r <= 1, r == 2, r == 3], ["b2b", "t34", "rest1", "rest2", "rest3"], "rest4")
    h, a = kind("h"), kind("a")
    x = {k: (h == k) * 1.0 - (a == k) for k in REST}
    x["travelled"] = d.travelled_h - d.travelled_a
    for z in (1, 2, 3):
        x[f"east{z}"] = d.zones_h.eq(z) * 1.0 - d.zones_a.eq(z)
        x[f"west{z}"] = d.zones_h.eq(-z) * 1.0 - d.zones_a.eq(-z)
    return pd.DataFrame(x)[REST + TRIP].astype(float)


def strengths(d):
    """One column for each team in each season."""
    h = pd.get_dummies(d.season.astype(str) + d.home).astype(float)
    a = pd.get_dummies(d.season.astype(str) + d.away).astype(float)
    return h.sub(a, fill_value=0).fillna(0).to_numpy()


def fit(x, d):
    """Least squares. What each column of x is worth in points, its 95% range, and what is left over."""
    Z = np.hstack([x.to_numpy(float), np.ones((len(d), 1)), strengths(d)])
    v = d.margin.to_numpy(float)
    P = np.linalg.pinv(Z.T @ Z)
    b = P @ (Z.T @ v)
    left = v - Z @ b
    k, free = x.shape[1], len(v) - np.linalg.matrix_rank(Z)
    sd = (left @ left / free) ** .5
    se = np.sqrt(np.diag(P)[:k]) * sd
    return {c: (b[i], b[i] - 1.96 * se[i], b[i] + 1.96 * se[i]) for i, c in enumerate(x.columns)}, left, sd


def who_wins(d, x, ratings):
    """Two equal teams: home wins in 100 with the home team on a back-to-back, neither, the visitors.
    A logistic regression, for back-to-backs that are also the third game in four days."""
    third = {s: (d["b2b_" + s].eq(1) & d["t34_" + s].eq(1)) * 1.0 for s in "ha"}
    hard = third["h"] - third["a"]
    e = np.array([ratings[i] for i in d.game_id])
    Z = np.c_[np.ones(len(d)), (e[:, 0] - e[:, 1]) / 100, hard, x.b2b - hard]
    y, b = (d.margin > 0).to_numpy(float), np.zeros(4)
    for _ in range(30):
        p = chance(Z @ b)
        H = Z.T @ (Z * (p * (1 - p))[:, None])
        b = b + np.linalg.solve(H, Z.T @ (y - p))
    se = np.sqrt(np.diag(np.linalg.inv(H)))
    rows = [[b[0] + b[2] + z * se[2] for z in (0, -1.96, 1.96)], [b[0] + z * se[0] for z in (0, -1.96, 1.96)],
            [b[0] - b[2] + z * se[2] for z in (0, -1.96, 1.96)]]
    return [[round(float(chance(v)) * 100) for v in r] for r in rows]       # [estimate, from, to]


def last_night(d, x, left, cost, sd):
    """Does it matter how the last game went? A running average by its margin, and won against lost."""
    rows = []
    for s, sign, o in (("h", 1, "a"), ("a", -1, "h")):
        on = d["b2b_" + s].eq(1)
        rows.append(pd.DataFrame({"last": d["last_margin_" + s], "on": on, "v": sign * left + cost * on}))
    q = pd.concat(rows).dropna(subset=["last"])
    at = np.arange(-25, 26.)

    def smooth(g):
        out = []
        for u in at:
            z = (g["last"] - u).to_numpy()
            w = np.exp(-.5 * (z / 7) ** 2)
            s0, s1, s2 = w.sum(), (w * z).sum(), (w * z * z).sum()
            l = w * (s2 - s1 * z) / (s0 * s2 - s1 * s1)
            out.append(((l * g.v.to_numpy()).sum(), ((l ** 2).sum()) ** .5 * sd))
        return np.array(out)
    on, off = smooth(q[q.on]), smooth(q[~q.on])
    won = {s: (d["b2b_" + s].eq(1) & d["last_margin_" + s].gt(0)) * 1.0 for s in "ha"}
    z = won["h"] - won["a"]
    split, _, _ = fit(x.assign(won=z, lost=x.b2b - z).drop(columns="b2b"), d)
    gap, _, _ = fit(x.assign(won=z), d)
    return ({"t": on[:, 0].round(2).tolist(), "e": (1.96 * on[:, 1]).round(2).tolist(), "r": off[:, 0].round(2).tolist()},
            {"won": float(-split["won"][0]), "lost": float(-split["lost"][0]), "gap_from": float(-gap["won"][2])})


# ---------- the forecasts, from the model's own files ----------
def pushes(forecasts, played, teams):
    """What moved each forecast, in wins out of 100: players, season so far, injuries, schedule.
    Same numbers as "Step by step" in the density app, put into four groups."""
    out = []
    for y in sorted(forecasts):
        steps, feed = forecasts[y]
        for g in feed["games"]:
            if g["id"] not in steps["games"] or (g["d"], g["h"], g["a"]) not in played:
                continue
            _, _, _, (strength, players, margins, b2b), (out_, rest, travel, recent, results, rating, arena) = steps["games"][g["id"]]
            p = min(max(g["p"], .001), .999)
            total = math.log(p / (1 - p))
            push = lambda v: round(float(p - chance(total - v)) * 100, 1)
            out.append([number(g["d"]), teams.index(g["h"]), teams.index(g["a"]), push(players), push(strength + margins + results + rating),
                        push(out_), push(b2b + rest + travel + recent + arena)])
    return out


def path(steps, game_id):
    """The home team's chance after each of the four questions and each of the 250 corrections."""
    which, inputs, _, moves, _ = steps["games"][game_id]
    model = steps["models"][which]
    low = lambda v, at, empty_left: empty_left if v is None else np.float32(v) < np.float32(at)
    v = model["start"]
    out = [v]
    for m in moves:
        v += m
        out.append(v)
    for f, at, empty, left, right in model["trees"]:
        b = left if low(inputs[f], at, empty) else right
        v += b if not isinstance(b, list) else b[3] if low(inputs[b[0]], b[1], b[2]) else b[4]
        out.append(v)
    return [round(float(chance(q)) * 100, 2) for q in out]


# ---------- all of it ----------
def everything(schedules, forecasts, card, night_push):
    rows = [r for y in schedules for r in schedules[y]]
    every = games(rows)
    # Left out: neutral courts, and each home team's first game of a season (no rest to speak of).
    d = every[~every.neutral & every.n_h.gt(1)]
    count = d.groupby("season").size()
    seasons = [int(y) for y in count.index if count[y] >= ENOUGH]
    d = d[d.season.isin(seasons)].reset_index(drop=True)
    x = situations(d)
    worth, left, sd = fit(x, d)
    cost = worth["b2b"][0]
    one = (d.b2b_h - d.b2b_a).to_numpy()                # 1 only the home team, -1 only the visitors
    # Against what you'd expect: from the side of the team on a back-to-back, or else of the home team.
    value = np.where(one != 0, one * left + cost, left)
    teams = sorted(set(d.home))
    k = {t: i for i, t in enumerate(teams)}
    here = d.index[(d.date == NIGHT[0]) & (d.home == NIGHT[1]) & (d.away == NIGHT[2])]
    if len(here) != 1:
        raise SystemExit("the game of the story is missing from the schedule")
    here = int(here[0])
    # That night is judged by what was known then, so it doesn't change with later games.
    then = d[d.date <= NIGHT[0]].reset_index(drop=True)
    worth_then, left_then, _ = fit(situations(then), then)
    value[here] = one[here] * left_then[here] + worth_then["b2b"][0]
    expected = float(d.margin[here] - left_then[here] + worth_then["b2b"][0])
    listed = [[number(r.date), k[r.home], k[r.away], int(r.margin), int(o), round(float(v), 1)]
              for r, o, v in zip(d.itertuples(), one, value)]

    by_season = []
    for y in seasons:
        q = d[d.season == y].reset_index(drop=True)
        w, _, _ = fit(situations(q), q)
        b, lo, hi = w["b2b"]
        by_season.append([name(y), *(round(float(v), 2) for v in (-b, -hi, -lo))])

    # What back-to-backs added up to for each team, in the seasons that are over.
    to_play = {y: sum(r["score_for"] is None and r["season_phase"] == "regular" for r in schedules[y]) for y in seasons}
    over = [y for y in seasons if to_play[y] == 0]
    third = {s: d["b2b_" + s] * d["t34_" + s] for s in "ha"}
    hard = (third["h"] - third["a"]).astype(float)
    two, _, _ = fit(x.assign(b2b34=hard, b2b=x.b2b - hard), d)
    net = (hard * two["b2b34"][0] + (x.b2b - hard) * two["b2b"][0]).to_numpy()
    s = pd.concat([pd.DataFrame({"season": d.season, "team": d.home, "v": net}),
                   pd.DataFrame({"season": d.season, "team": d.away, "v": -net})])
    s = s[s.season.isin(over)].groupby(["season", "team"]).v.sum()

    curve, split = last_night(d, x, left, cost, sd)
    played = {(r.date, r.home, r.away) for r in every.itertuples()}
    played |= {(r["game_date_local"], r["team"], r["opponent"]) for r in rows if r["is_home"] and r["score_for"] is not None}
    push = pushes(forecasts, played, teams)
    most = [max(range(4), key=lambda j: abs(g[3 + j])) for g in push]
    # Detroit in Atlanta is always in the picture, also when the last two seasons no longer have it.
    z = [number(NIGHT[0]), k[NIGHT[1]], k[NIGHT[2]]]
    push = [g for g in push if g[:3] != z] + [z + night_push]

    start = date(SEASON, 10, 20)
    mine = team_games(schedules[SEASON])
    back = {(r.team, r.game_date_local): r.b2b for r in mine.itertuples()}
    season = [[(date.fromisoformat(r.game_date_local) - start).days, int(r.b2b and not back.get((r.opponent, r.game_date_local), 0)),
               None if pd.isna(r.score_for) else int(r.score_for - r.score_against), r.opponent, int(r.is_home)]
              for r in mine[mine.team == NIGHT[2]].itertuples()]
    tired, normal = one != 0, one == 0
    last = max(d.date)
    return {
        "to": last, "season_over": to_play[seasons[-1]] == 0, "teams": teams, "games": listed, "here": here,
        "cost": round(float(-cost), 2), "lo": round(float(-worth["b2b"][2]), 1), "hi": round(float(-worth["b2b"][1]), 1),
        "seasons": by_season, "over": len(over), "nets": [[int(y), t, round(float(v), 1)] for (y, t), v in s.items()],
        "wins": float(-s.min()) * .39894 / sd,          # the worst season, in points, turned into wins
        "share_b2b": float((value[tired] <= value[here]).mean()), "share_other": float((value[normal] <= value[here]).mean()),
        "expected": expected,       # how much Atlanta would have won by without the back-to-back
        "curve": curve, "split": split, "even": who_wins(d, x, elo(rows)),
        "calendar": season, "a_season": len([1 for y, o in zip(d.season, one) if o and y in over]) / max(1, len(over)),
        "push": push, "of_the_season": pushes({y: forecasts[y] for y in forecasts if y == SEASON}, played, teams), "usual": [float(np.mean([abs(g[3 + j]) for g in push])) for j in range(4)],
        "most": [most.count(j) / len(most) for j in range(4)], "night_push": night_push,
        "push_from": min(forecasts), "record": card["all"]}
