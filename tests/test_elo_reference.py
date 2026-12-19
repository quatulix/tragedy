"""Shared-reference integrity, migration, and production league smoke tests."""
from collections import Counter
import copy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import elo_history as history
import elo_reference as ref
import run_elo as runner


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pool = ref.load_reference()
        cls.old = ref.read(ref.LINUX / "remote211.json")

    def assert_standings(self, games, expected):
        actual = runner.standings(runner.roster(), games)
        self.assertEqual(actual.keys(), expected.keys())
        for bot, row in expected.items():
            self.assertEqual(actual[bot].keys(), row.keys())
            for name, value in row.items():
                if name in ("elo", "se"):
                    # The last binary digits of a fit can differ between platforms.
                    self.assertAlmostEqual(actual[bot][name], value, delta=1e-8)
                else:
                    self.assertEqual(actual[bot][name], value)

    def test_exact_balance_and_frozen_sources(self):
        games = self.pool["games"]
        self.assertEqual(len(games), 1680)
        self.assertEqual(len(set(g["source_sha256"] for g in games)), 1680)
        self.assertFalse(any("TRAGEDY" in (g["left"], g["right"]) for g in games))
        keys = Counter(runner.game_key(g) for g in games)
        self.assertEqual(len(keys), 84)
        self.assertEqual(set(keys.values()), {20})
        counts = Counter(k for g in games for k in (g["left"], g["right"]))
        self.assertEqual(set(counts.values()), {480})
        for i, source in enumerate([ref.WINDOWS, ref.LINUX/"reference.json", ref.LINUX/"independent_league.json"]):
            raw = [g for g in ref.read(source)["games"] if g["left"] != "TRAGEDY"]
            self.assertEqual([ref.digest(g) for g in raw],
                             [g["source_sha256"] for g in games[84*i:84*(i+1)]])

    def test_wrong_game_duplicate_log_and_missing_start_are_rejected(self):
        for change in (dict(left="TRAGEDY"), dict(leg=2), dict(status="error"),
                       dict(source_sha256=self.pool["games"][1]["source_sha256"])):
            data = copy.deepcopy(self.pool)
            data["games"][0].update(change)
            data.pop("sha256")
            data["sha256"] = ref.digest(data)
            with self.subTest(change=change), self.assertRaises(ValueError):
                ref.validate(data)
        with self.assertRaises(ValueError):
            ref.validate(dict(self.pool, games=self.pool["games"][:-1]))
        with self.assertRaises(ValueError):
            ref.validate(dict(self.pool, sha256="0"*64))

    def test_current_full_league_has_one_subject_and_twenty_stock_rounds(self):
        data = ref.read(ref.VALIDATION / "elo-current.json")
        self.assertEqual(data["reference_sha256"], self.pool["sha256"])
        games = ref.scoring_games(data)
        self.assertEqual(len(games), 1708)
        self.assert_standings(games, data["ratings"])
        for k, row in data["ratings"].items():
            self.assertEqual(row["games"], 28 if k == "TRAGEDY" else 484)
        for level, table in data["ratings_by_map"].items():
            self.assert_standings([g for g in games if g["map"] == level], table)
        with self.assertRaises(ValueError):
            ref.scoring_games(dict(data, reference_sha256="changed"))
        with self.assertRaises(ValueError):
            ref.scoring_games(dict(data, games=data["games"][:-1]))
        with self.assertRaises(ValueError):
            ref.scoring_games(dict(data, settings=dict(data["settings"], engine_sha256="other")))

    def test_rollover_is_independent_of_platform_for_identical_results(self):
        rows = ref.subject_games(self.old["games"])
        tables = []
        for engine in self.pool["engines"].values():
            settings = dict(self.pool["settings"], engine_sha256=engine)
            data = ref.published_league(settings, self.old["date"], self.old["tragedy_sha256"], rows, self.pool)
            tables.append(data["ratings"])
        self.assertEqual(tables[0], tables[1])

    def test_all_originals_once_and_only_once(self):
        history_data = ref.read(history.HISTORY)
        points = history_data["benchmarks"]
        self.assertEqual(history_data["reference_sha256"], self.pool["sha256"])
        original = (ref.read(ref.VALIDATION/"elo-history-windows.json")["benchmarks"]
                    + ref.read(ref.LINUX/"elo-history-linux.json")["benchmarks"])
        ids = {p["id"]: p for p in points}
        self.assertEqual(len(ids), len(points))
        self.assertEqual(len(original), 636)
        self.assertEqual(sum(p["games"] for p in original), 12128)
        for old in original:
            new = ids[old["id"]]
            self.assertEqual(new["original_elo"], old["ratings"]["TRAGEDY"])
            for key in ("evidence", "points", "games", "timestamp", "sha256", "kind"):
                self.assertEqual(new[key], old[key])
        svg = ET.parse(history.HISTORY.with_suffix(".svg"))
        self.assertEqual(len(svg.findall(".//*[@data-kind]")), 8*len(points))
        self.assertEqual(len(svg.findall(".//*[@data-trend]")), 1)
        labels = [t.text for t in svg.findall("{*}text")]
        for label in ("1", str(len(points))):
            self.assertIn(label, labels)

    def test_all_full_points_can_be_refitted_from_the_shared_reference_and_pairs(self):
        fixed = [(g["left"], g["right"], g["score"]) for g in self.pool["games"]]
        required = {(level, other) for level, left, other, leg in dict(runner.schedule(runner.roster()))
                    if left == "TRAGEDY"}
        points = ref.read(history.HISTORY)["benchmarks"]
        for p in points:
            if p["kind"] != "league":
                continue
            pairs = p["pairs"]
            self.assertEqual(len(pairs), 14)
            self.assertEqual({(g["map"], g["opponent"]) for g in pairs}, required)
            self.assertTrue(all(len(g["scores"]) == 2 for g in pairs))
            games = [("TRAGEDY", g["opponent"], score) for g in pairs for score in g["scores"]]
            result = history.ratings(runner.roster(), fixed + games)
            self.assertEqual(p["points"], result["TRAGEDY"]["points"])
            for name in result:
                self.assertAlmostEqual(result[name]["elo"], p["ratings"][name])

    def test_rescoring_an_archived_league_keeps_the_original_observation(self):
        original = ref.read(history.HISTORY)
        p = original["benchmarks"][49]
        self.assertEqual(p["kind"], "league")
        old = ref.read(ref.WINDOWS)
        run = ref.published_league(old["settings"], old["date"], old["tragedy_sha256"],
                                   ref.subject_games(old["games"]), self.pool)
        again = history.league_point(run, "2026-12-19T20:00:00+01:00")
        self.assertEqual(again["subject_digest"], p["subject_digest"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"history.json"
            history.update([p], path)
            history.update([again], path)
            self.assertEqual(ref.read(path)["benchmarks"], [p])
            with self.assertRaises(ValueError):
                history.update([dict(again, sha256="a"*64)], path)

    @patch("builtins.print")
    def test_default_play_resume_and_rescore(self, _print):
        def invoke(*args):
            with patch.object(sys, "argv", ["run_elo.py", *map(str, args)]):
                runner.main()

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            engine, package = root/"test.exe", root/"TRAGEDY.wz"
            engine.write_bytes(b"fixture")
            package.write_bytes(b"test package")
            (root/"observer.js").write_bytes(b"observer")
            checksum = runner.runner.checksum
            fake = {engine: self.old["settings"]["engine_sha256"],
                    root/"observer.js": self.old["settings"]["observer_sha256"]}

            def play(leg, folder, executable, scenario, packages, *args):
                self.assertEqual([p.name for p in packages], ["TRAGEDY.wz"])
                self.assertEqual(scenario["player_1"]["name"], "TRAGEDY")
                return dict(status="finished", sim_seconds=1234, players=[
                    dict(position=leg, outcome="winner", audit=dict(peak_second=9, peak_minute=251)),
                    dict(position=3-leg, outcome="loser")])

            path = root/"history.json"
            with patch.object(runner.runner, "checksum", side_effect=lambda p: fake.get(p) or checksum(p)), \
                 patch.object(runner.runner, "play", side_effect=play) as matches, \
                 patch.object(runner.runner, "HERE", root), \
                 patch.object(runner, "record_league", side_effect=lambda d,b: history.record_league(d,b,path)):
                invoke("--engine", engine, "--package", package)
                batch, = (root/"runs").iterdir()
                self.assertEqual(matches.call_count, 28)
                self.assertEqual(len(list(batch.glob("*/score.json"))), 28)
                result = ref.read(batch/"ratings-1680.json")
                self.assertEqual(result["ratings"]["TRAGEDY"]["wins"], 28)
                self.assertEqual(result["reference_sha256"], self.pool["sha256"])
                before = path.read_bytes()
                invoke("--engine", engine, "--resume", batch)
                invoke("--score", batch)
                self.assertEqual(matches.call_count, 28)
                self.assertEqual(before, path.read_bytes())
                (batch/"001"/"score.json").unlink()
                with self.assertRaises(ValueError):
                    invoke("--score", batch)
                invoke("--engine", engine, "--resume", batch, "--no-history")
                self.assertEqual(matches.call_count, 29)
                self.assertEqual(before, path.read_bytes())


if __name__ == "__main__":
    unittest.main()
