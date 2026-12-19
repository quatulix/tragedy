"""Fixture, cache and reporting checks. These tests do not start an engine."""

from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import run_elo as league


def drawn(key):
    a = {"position": key[3], "outcome": "contender"}
    b = {"position": 3-key[3], "outcome": "contender"}
    if key[1] == "TRAGEDY":
        a["audit"] = {"peak_second": 10, "peak_minute": 300}
    return league.record(key, {"players": [a, b], "status": "game_timeout", "sim_seconds": 1800})


class LeagueTests(unittest.TestCase):
    def setUp(self):
        self.bots = league.roster()
        self.fixtures = dict(league.schedule(self.bots))

    def test_scheduling_changes_only_the_submission_order(self):
        original = list(enumerate(self.fixtures.items(), 1))
        self.assertEqual(league.launch_order(self.fixtures), original)
        records = [drawn(key) for key in self.fixtures]
        records[2]["seconds"] = 20
        records[-1]["seconds"] = 2000
        prior = {"games": records}
        ordered = league.launch_order(self.fixtures, prior)
        self.assertEqual(ordered[0], original[-1])
        self.assertEqual(ordered[-1], original[2])
        self.assertEqual(sorted(ordered), original)
        for row in records:
            row["score"] = 0
        self.assertEqual(league.launch_order(self.fixtures, prior), ordered)
        for bad in [records[:-1], records + records[:1]]:
            with self.assertRaises(ValueError):
                league.launch_order(self.fixtures, {"games": bad})

    def test_round_robin_has_both_starts_and_equal_income(self):
        self.assertEqual(len(self.bots), 8)
        self.assertEqual(len(self.fixtures), 112)
        starts = Counter()
        for (level, a, b, leg), s in self.fixtures.items():
            self.assertEqual(s["challenge"]["map"], level)
            self.assertNotEqual(a, b)
            self.assertEqual(s["scripts"]["extra"], "observer.js")
            for slot, bot, seat in ((1, a, leg), (2, b, 3-leg)):
                spec = s[f"player_{slot}"]
                self.assertEqual(spec["difficulty"], "Medium")
                self.assertEqual(spec["position"], slot)  # runner.play swaps only the second game
                self.assertEqual(league.runner.bot_script(spec["ai"]), self.bots[bot])
                starts[level, bot, seat] += 1
        self.assertEqual(len(starts), 32)
        self.assertEqual(set(starts.values()), {7})

    def test_nested_bonecrusher_uses_its_exact_registered_name(self):
        name = "bonecrusher/bonecrusher.js"
        self.assertEqual(self.bots["BoneCrusher!"], name)
        for prefix in ("", "multiplay/skirmish/"):
            self.assertEqual(league.runner.scenario_ai(prefix + name), name)
            self.assertEqual(league.runner.scenario_ai(prefix + "Cobra.js"), "multiplay/skirmish/Cobra.js")

    def test_cache_never_imports_tragedy_and_rejects_bad_schedules(self):
        settings = {"bots": self.bots, "difficulty": "Medium"}
        old = {"settings": settings, "games": [drawn(k) for k in self.fixtures]}
        cached = league.reuse_stock(old, settings, self.fixtures)
        self.assertEqual(len(cached), 84)
        self.assertTrue(all("TRAGEDY" not in k[1:3] for k in cached))
        with self.assertRaises(ValueError):
            league.reuse_stock(old, dict(settings, difficulty="Hard"), self.fixtures)
        for bad in (old["games"][:-1], old["games"] + [old["games"][-1]]):
            with self.assertRaises(ValueError):
                league.reuse_stock(dict(old, games=bad), settings, self.fixtures)

    def test_end_labels_positions_and_input_limits_are_checked(self):
        key = next(iter(self.fixtures))
        row = drawn(key)
        league.check_game(key, row)
        a, b = row["players"]
        a["outcome"], b["outcome"] = "winner", "loser"
        with self.assertRaises(ValueError):
            league.check_game(key, row)
        row["score"] = 1  # native winner at the game limit
        league.check_game(key, row)
        b["position"] = a["position"]
        with self.assertRaises(ValueError):
            league.check_game(key, row)
        b["position"] = 2
        a["audit"]["peak_minute"] = 301
        with self.assertRaises(ValueError):
            league.check_game(key, row)

    @patch("builtins.print")
    @patch.object(league, "record_league")
    def test_isolated_league_runs_and_resumes_without_recording(self, history, _print):
        def invoke(*args):
            with patch.object(sys, "argv", ["run_elo.py", "--legacy", "--no-history", *map(str, args)]):
                league.main()

        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            engine, package = path / "engine", path / "candidate.wz"
            engine.write_bytes(b"engine")
            package.write_bytes(b"candidate")
            (path / "observer.js").write_bytes(b"observer")
            cached = {key: drawn(key) for key in self.fixtures}
            run = league.run_games

            def use_fixture(batch, _engine, fixtures, *_args, subject_only):
                self.assertFalse(subject_only)
                run(batch, None, fixtures, cached, 1, 600)

            with patch.object(league.runner, "HERE", path), patch.object(league, "run_games", use_fixture):
                invoke("--engine", engine, "--package", package)
                batch, = (path / "runs").iterdir()
                original = (batch / "ratings.json").read_bytes()
                invoke("--engine", engine, "--resume", batch)
                self.assertEqual((batch / "ratings.json").read_bytes(), original)
                history.assert_not_called()

    def test_complete_league_and_export_need_no_new_games(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            mod = path / "TRAGEDY.wz"
            mod.write_bytes(b"fixture")
            meta = {"settings": {"version": "4.7.0", "bots": self.bots, "difficulty": "Medium",
                                 "maps": [{"map": "Gamma"}, {"map": "Monocot"}]},
                    "tragedy_sha256": league.runner.checksum(mod)}
            league.runner.write_json(path / "league.json", meta)
            with self.assertRaises(ValueError):
                league.finish(path, None)
            self.assertFalse((path / "ratings.json").exists())
            cached = {key: drawn(key) for key in self.fixtures}
            with patch.object(league.runner, "play") as play, patch("builtins.print"):
                league.run_games(path, None, self.fixtures, cached, 1, 600)
                league.run_games(path, None, self.fixtures, {}, 1, 600)
                play.assert_not_called()
                league.finish(path, None)
            data = json.loads((path / "ratings.json").read_bytes())
            self.assertTrue(all(r["games"] == 28 and r["elo"] == 1500 for r in data["ratings"].values()))
            self.assertEqual(set(data["ratings_by_map"]), {"Gamma", "Monocot"})
            for ratings in data["ratings_by_map"].values():
                self.assertEqual({row["games"] for row in ratings.values()}, {14})
            svg = ElementTree.parse(path / "ratings.svg")
            bars = svg.findall(".//{*}rect[@rx]")
            self.assertEqual(len(bars), 8)
            self.assertEqual(len({b.get("width") for b in bars}), 1)

            argv = ["run_elo.py", "--legacy", "--score", str(path), "--output", str(path / "isolated.json")]
            with patch.object(league, "record_league") as history, patch("builtins.print"):
                with patch.object(sys, "argv", [*argv, "--no-history"]):
                    league.main()
                history.assert_not_called()
                for suffix in ("json", "svg"):
                    self.assertEqual((path / f"isolated.{suffix}").read_bytes(),
                                     (path / f"ratings.{suffix}").read_bytes())
                with patch.object(sys, "argv", argv):
                    league.main()
                history.assert_not_called()  # Legacy results never enter the standard series.


if __name__ == "__main__":
    unittest.main()
