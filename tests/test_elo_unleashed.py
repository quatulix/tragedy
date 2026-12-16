"""Verify the separate UNLEASHED league without launching Warzone."""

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


class UnleashedLeagueTests(unittest.TestCase):
    def setUp(self):
        self.bots = league.roster(unleashed=True)
        self.fixtures = dict(league.schedule(self.bots))
        self.reference = json.loads((ROOT / "validation/elo-2026-12-12.json").read_bytes())

    def test_only_stock_pairs_transfer_from_the_standard_league(self):
        settings = dict(self.reference["settings"], bots=self.bots)
        games = league.reuse_stock(self.reference, settings, self.fixtures)
        self.assertEqual(len(games), 84)
        self.assertTrue(all({"TRAGEDY", "UNLEASHED"}.isdisjoint(key[1:3]) for key in games))
        for override in (dict(engine_sha256="changed"), dict(observer_sha256="changed"),
                         dict(difficulty="Hard"), dict(bots=dict(league.roster(), Nexus="bad.js"))):
            bad = dict(self.reference, settings=dict(self.reference["settings"], **override))
            with self.subTest(override=override), self.assertRaises(ValueError):
                league.reuse_stock(bad, settings, self.fixtures)

    def test_direct_command_evidence_is_mandatory(self):
        key = next(iter(self.fixtures))
        player = {"position": 1, "outcome": "winner"}
        other = {"position": 2, "outcome": "loser"}
        match = {"players": [player, other], "status": "finished", "sim_seconds": 200}
        for evidence in ({}, {"audit": {"peak_second": 10, "peak_minute": 300}},
                         {"direct": {"commands": 0}}):
            match["players"][0] = dict(player, **evidence)
            with self.subTest(evidence=evidence), self.assertRaises(ValueError):
                league.check_game(key, league.record(key, match))

    @patch("builtins.print")
    @patch.object(league, "record_league")
    @patch.object(league.runner, "play")
    def test_new_resume_and_rescore_preserve_variant_and_leave_history_alone(self, play, history, _print):
        def duel(leg, folder, engine, scenario, packages, *args):
            self.assertEqual(scenario["player_1"]["ai"], "multiplay/skirmish/tragedy_unleashed.js")
            self.assertEqual(packages, [folder.parent / "TRAGEDY-Unleashed.wz"])
            return {"status": "finished", "sim_seconds": 240, "players": [
                {"position": leg, "outcome": "winner", "direct": {"commands": 500}},
                {"position": 3-leg, "outcome": "loser"}]}

        def invoke(*args):
            with patch.object(sys, "argv", ["run_elo.py", *map(str, args)]):
                league.main()

        play.side_effect = duel
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            engine = path / "test-engine"
            engine.write_bytes(b"engine")
            (path / "observer.js").write_bytes(b"observer")
            (path / "dist").mkdir()
            package = path / "dist/TRAGEDY-Unleashed.wz"
            package.write_bytes(b"test archive")
            self.reference["settings"].update(engine_sha256=league.runner.checksum(engine),
                                              observer_sha256=league.runner.checksum(path / "observer.js"))
            league.runner.write_json(path / "reference.json", self.reference)
            with patch.object(league, "ROOT", path), patch.object(league.runner, "HERE", path):
                invoke("--engine", engine, "--unleashed", "--reuse-stock", path / "reference.json")
                batch, = (path / "runs").iterdir()
                self.assertEqual(play.call_count, 28)
                self.assertEqual((batch / package.name).read_bytes(), package.read_bytes())
                original = (batch / "ratings.json").read_bytes()
                data = json.loads(original)
                self.assertEqual(data["settings"]["bots"], self.bots)
                self.assertEqual(data["ratings"]["UNLEASHED"]["wins"], 28)
                self.assertNotIn("TRAGEDY", data["ratings"])
                self.assertEqual(len(data["games"]), 112)
                svg = ElementTree.parse(batch / "ratings.svg")
                labels = [x.text for x in svg.findall(".//{*}text")]
                self.assertIn("UNLEASHED", labels)
                self.assertTrue(any(x.startswith("UNLEASHED   /   SHA-256") for x in labels))
                (batch / "001/score.json").unlink()
                invoke("--engine", engine, "--resume", batch)
                self.assertEqual(play.call_count, 29)
                invoke("--score", batch, "--output", path / "rescored.json")
                self.assertEqual((path / "rescored.json").read_bytes(), original)
                with patch.object(league, "HISTORY", path / "history.json"), self.assertRaises(ValueError):
                    invoke("--score", batch, "--output", path / "history.json")
                (batch / package.name).write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "frozen archive"):
                    invoke("--score", batch)
            history.assert_not_called()


if __name__ == "__main__":
    unittest.main()
