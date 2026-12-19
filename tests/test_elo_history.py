"""Verify benchmark identity, eligibility and league history reconstruction."""

import json
from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import elo_history as history
from elo_reference import WINDOWS

REF = json.loads(history.REFERENCE.read_bytes())
LEGACY = json.loads(WINDOWS.read_bytes())
BUILD = LEGACY["tragedy_sha256"]


def observations(run):
    return [dict(run=run, map="Gamma", opponent=opponent, score=(seat - 1),
                 number=seat, seat=seat, log=f"{run}/{opponent}/{seat}",
                 time=f"2026-12-11T08:36:0{seat}+01:00")
            for opponent in ("Cobra", "Nexus") for seat in (1, 2)]


class HistoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "history.json"

    def test_partial_needs_two_opponents_with_swapped_starts(self):
        rows = observations("a")
        for missing in (rows[:2], rows[:3], [*rows[:3], dict(rows[3], number=4)],
                        [*rows[:3], dict(rows[3], map="Bloat")]):
            self.assertIsNone(history.estimate(REF, "short", BUILD, missing))
        pt = history.estimate(REF, "test", BUILD, [*rows, dict(rows[0], number=3)])
        self.assertEqual((pt["games"], pt["points"]), (4, 2))
        self.assertEqual(set(pt["ratings"]), set(REF["settings"]["bots"]))
        self.assertAlmostEqual(sum(pt["ratings"].values()), 12000)
        with self.assertRaises(ValueError):
            history.estimate(REF, "duplicate", BUILD, rows + rows[:1])

    def test_partial_uses_no_other_tragedy_games(self):
        pt = history.estimate(REF, "test", BUILD, observations("a"))
        stock = [g for g in REF["games"] if "TRAGEDY" not in (g["left"], g["right"])]
        self.assertEqual(len(stock), 1680)
        self.assertEqual(pt, history.estimate(dict(REF, games=stock + [LEGACY["games"][0]]),
                                             "test", BUILD, observations("a")))

    def test_repeat_runs_survive_but_rescoring_does_not_duplicate(self):
        first = history.estimate(REF, "first", BUILD, observations("a"))
        second = history.estimate(REF, "second", BUILD, observations("b"))
        second["timestamp"] = "2026-12-11T18:09:01+01:00"
        history.update([second, first], self.path)
        before = self.path.read_bytes()
        history.update([dict(first, label="renamed"), second], self.path)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(json.loads(before)["benchmarks"], [first, second])
        self.assertTrue(self.path.with_suffix(".svg").is_file())
        mixed = observations("a")[:2] + observations("c")[2:]
        with self.assertRaises(ValueError):
            history.update([history.estimate(REF, "overlap", BUILD, mixed)], self.path)
        self.assertEqual(self.path.read_bytes(), before)

    def test_full_league_has_exact_standings_and_one_stable_identity(self):
        pt = history.league_point(LEGACY, "2026-12-12T21:13:03+01:00")
        self.assertEqual(pt["ratings"].keys(), LEGACY["ratings"].keys())
        for bot, row in LEGACY["ratings"].items():
            self.assertAlmostEqual(pt["ratings"][bot], row["elo"], delta=1e-8)
        self.assertEqual(pt["games"], 28)
        copy = history.league_point(dict(LEGACY, games=LEGACY["games"][::-1]), "2026-12-13T21:13:03+01:00")
        self.assertEqual(pt["id"], copy["id"])

    def test_published_partial_points_can_be_refitted_from_the_archived_pairs(self):
        data = json.loads(history.HISTORY.read_bytes())
        stock = [(g["left"], g["right"], g["score"]) for g in REF["games"]
                 if "TRAGEDY" not in (g["left"], g["right"])]
        seen = set()
        for pt in data["benchmarks"]:
            if pt["kind"] != "estimate":
                continue
            matches = []
            for pair in pt["evidence"]:
                self.assertEqual(len(pair["scores"]), 2)
                self.assertEqual(len(pair["logs"]), 2)
                for score, checksum in zip(pair["scores"], pair["logs"]):
                    self.assertNotIn(checksum, seen)
                    seen.add(checksum)
                    matches.append(("TRAGEDY", pair["opponent"], score))
            self.assertEqual(pt["games"], len(matches))
            self.assertGreaterEqual(len({opponent for _, opponent, _ in matches}), 2)
            table = history.ratings(data["settings"]["bots"], stock + matches)
            for name, result in table.items():
                self.assertAlmostEqual(result["elo"], pt["ratings"][name])


if __name__ == "__main__":
    unittest.main()
