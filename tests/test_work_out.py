"""Small made-up seasons with a known answer. No internet needed.   python -m unittest discover tests"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build
import work_out as w
from datetime import date, timedelta

TEAMS = ["AAA", "BBB", "CCC", "DDD"]


def row(gid, day, team, other, home, margin, phase="regular", city="Town", shift=0.0):
    points = (None, None) if margin is None else (100 + margin, 100)
    return {"game_id": gid, "season": 2025, "season_phase": phase, "tipoff_utc": f"{day}T23:00:00Z", "game_date_local": day, "team": team,
            "opponent": other, "is_home": home, "is_neutral_site": False, "venue_city": city, "score_for": points[0], "score_against": points[1],
            "margin": margin, "tz_offset_change_hours": shift}


def game(gid, day, home, away, margin, **k):
    return [row(gid, day, home, away, True, margin, city=home, **k), row(gid, day, away, home, False, None if margin is None else -margin, city=home, **k)]


class Games(unittest.TestCase):
    def test_rest_and_trips(self):
        r = game("1", "2025-11-01", "AAA", "BBB", 5) + game("2", "2025-11-02", "CCC", "BBB", 3) + game("3", "2025-11-04", "AAA", "BBB", 1)
        d = w.games(r).set_index("game_id")
        self.assertEqual((d.b2b_a["2"], d.b2b_h["2"]), (1, 0))
        self.assertEqual((d.t34_a["3"], d.rest_a["3"], d.rest_h["3"]), (1, 1, 2))
        self.assertEqual((d.travelled_a["2"], d.travelled_h["3"]), (1, 0))
        self.assertEqual(d.last_margin_a["2"], -5)

    def test_playoffs_and_future_games_are_out(self):
        r = game("1", "2025-11-01", "AAA", "BBB", 5) + game("2", "2026-05-02", "CCC", "BBB", 3, phase="playoffs") + game("3", "2025-11-04", "AAA", "BBB", None)
        self.assertEqual(list(w.games(r).game_id), ["1"])

    def test_elo(self):
        r = game("1", "2025-11-01", "AAA", "BBB", 5) + game("2", "2025-11-03", "AAA", "BBB", 5)
        up = 10 * (1 - 1 / (1 + 10 ** (-40 / 400)))
        self.assertEqual(w.elo(r)["1"], (1500, 1500))
        self.assertAlmostEqual(w.elo(r)["2"][0], 1500 + up)


class Cost(unittest.TestCase):
    def test_finds_the_cost_it_was_given(self):
        rng, rows, day, last = np.random.default_rng(1), [], date(2025, 10, 20), {}
        good = dict(zip(TEAMS, (4, 1, -1, -4)))
        for i in range(1500):
            h, a = rng.choice(TEAMS, 2, replace=False)
            day += timedelta(int(rng.integers(0, 2)))
            if last.get(h) == day or last.get(a) == day:
                day += timedelta(1)
            tired = (last.get(h) == day - timedelta(1)) * 1 - (last.get(a) == day - timedelta(1)) * 1
            last[h] = last[a] = day
            rows += game(str(i), day.isoformat(), h, a, float(round(2 + good[h] - good[a] - 5 * tired + rng.normal(0, 1), 3)))
        d = w.games(rows)
        d = d[d.n_h > 1].reset_index(drop=True)
        worth, left, sd = w.fit(w.situations(d), d)
        self.assertAlmostEqual(worth["b2b"][0], -5, delta=.3)
        self.assertLess(worth["b2b"][1], worth["b2b"][0])
        self.assertAlmostEqual(sd, 1, delta=.1)


class Words(unittest.TestCase):
    def test_words(self):
        self.assertEqual([build.halves(v) for v in (2.2, 2.47, 2.8)], ["two", "two and a half", "three"])
        self.assertEqual([build.share(v) for v in (.64, .52, .58)], ["two games out of three", "half the games", "58 games out of 100"])
        self.assertEqual([build.whole(62.5), build.word(9), build.word(21), build.day("2026-12-27")], [63, "nine", "21", "27 December 2026"])

    def test_path_of_a_small_model(self):
        steps = {"models": [{"start": 0.0, "trees": [[0, 1.0, 1, .1, [1, 5.0, 0, .2, .3]]]}], "games": {"x": [0, [2.0, None], 0.4, [.1, .1, .1, .1], []]}}
        self.assertEqual(w.path(steps, "x")[-1], round(float(w.chance(.4 + .3)) * 100, 2))


if __name__ == "__main__":
    unittest.main()
