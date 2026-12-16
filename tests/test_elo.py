"""Batch Elo tests, independent of Warzone and the native match runner."""

import math
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from elo import ratings


class RatingTests(unittest.TestCase):
    def test_draw_symmetry_and_centered_uncertainty(self):
        games = [("A", "B", 0.5)] * 12
        rows = ratings(["A", "B"], games)
        self.assertEqual(rows["A"], rows["B"])
        self.assertEqual(rows["A"]["elo"], 1500)
        self.assertEqual(rows["A"]["draws"], 12)
        # Along the normalized contrast (1, -1) / sqrt(2), each draw adds
        # k²/2 to curvature. Each centered player has half this mode's variance.
        k = math.log(10) / 400
        expected = math.sqrt(0.5 / (1 / 300**2 + len(games) * k**2 / 2))
        self.assertAlmostEqual(rows["A"]["se"], expected)

    def test_reordering_names_games_and_seats_changes_nothing(self):
        games = [("A", "B", 1), ("B", "C", 0), ("A", "C", 0.5), ("A", "B", 0.5)]
        flipped = [(b, a, 1 - s) for a, b, s in reversed(games)]
        rows = ratings(["A", "B", "C"], games)
        self.assertEqual(rows, ratings(["C", "A", "B"], flipped))
        self.assertAlmostEqual(sum(r["elo"] for r in rows.values()), 4500)
        self.assertEqual(sum(r["points"] for r in rows.values()), len(games))
        for name, expected in [("A", (3, 1, 2, 0, 2.0)), ("B", (3, 0, 1, 2, 0.5)),
                               ("C", (2, 1, 1, 0, 1.5))]:
            self.assertEqual(tuple(rows[name][k] for k in ("games", "wins", "draws", "losses", "points")),
                             expected)

    def test_unbeaten_player_has_finite_posterior_mode(self):
        games = [("A", "B", 1)] * 10000
        rows = ratings(["A", "B"], games)
        a, b = rows["A"]["elo"], rows["B"]["elo"]
        self.assertTrue(math.isfinite(a) and math.isfinite(b))
        self.assertGreater(a, b)
        self.assertAlmostEqual(a + b, 3000)
        self.assertAlmostEqual(rows["A"]["se"], rows["B"]["se"])
        self.assertGreater(rows["A"]["se"], 0)
        p = 1 / (1 + 10 ** ((b - a) / 400))
        self.assertAlmostEqual((a - 1500) / 300**2, len(games) * (1 - p) * math.log(10) / 400, places=10)

    def test_disconnected_player_has_no_invented_games(self):
        names = ["A", "B", "C"]
        empty = ratings(names, [])
        rows = ratings(names, [("B", "A", 0)])
        self.assertEqual(rows["C"]["games"], 0)
        self.assertEqual(rows["C"]["points"], 0)
        self.assertAlmostEqual(rows["C"]["elo"], 1500)
        self.assertAlmostEqual(rows["C"]["se"], 300 * math.sqrt(2 / 3))
        self.assertAlmostEqual(rows["C"]["se"], empty["C"]["se"])
        self.assertLess(rows["A"]["se"], empty["A"]["se"])

    def test_invalid_inputs(self):
        for names in ([], ["A"], ["A", "A"], ["A", " "], ["A", None], "AB"):
            with self.subTest(names=names), self.assertRaises(ValueError):
                ratings(names, [])
        for game in [("A", "A", 1), ("A", "C", 0), ("A", "B"), ("A", "B", 0.25),
                     ("A", "B", math.nan), ("A", "B", True), ("A", "B", "1")]:
            with self.subTest(game=game), self.assertRaises(ValueError):
                ratings(["A", "B"], [game])


if __name__ == "__main__":
    unittest.main()
