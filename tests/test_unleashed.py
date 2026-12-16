"""UNLEASHED must coexist with the unmodified, input-limited opponent."""

import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "research/04-testing"))
from package_ai import build
from audit_inputs import audit_direct
import score_unleashed


class UnleashedTests(unittest.TestCase):
    def test_followups_count_actors_only_for_accepted_orders_under_one_second(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            logs = path / "logs"
            logs.mkdir()
            orders = [(100, [1, 2], True), (200, [1], False), (1100, [1, 2], True),
                      (1600, [2, 3], True), (480001, [3], True)]
            (logs / "tragedy.1.log").write_text("".join(
                "TRGEST " + json.dumps(dict(t=t, actors=ids, result=ok, kind="move")) + "\n"
                for t, ids, ok in orders))
            (logs / "observer.0.log").write_text(
                'BENCH_OIL {"t":480002,"players":[{"slot":1,"completedOil":5}]}\n')
            player = dict(slot=1, script="tragedy.js")
            frame = {"playerData": [dict(index=1, droids=3, droidsBuilt=1, droidsLost=0)]}
            result = score_unleashed.opening(path, player, frame)
            self.assertEqual((result["orders"], result["actor_orders"], result["quick_followups"]),
                             (3, 6, 1))

    def test_direct_scores_keep_unique_swapped_pairs_and_reverse_script_slots(self):
        packages = {name: score_unleashed.runner.checksum(ROOT / "dist" / name)
                    for name in score_unleashed.PACKAGES.values()}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            matches = [{"game": i, "profile": str(i)} for i in range(1, 7)]
            data = dict(engine_sha256="test", packages=packages, matches=matches, games_requested=6)
            (path / "summary.json").write_text(json.dumps(data))

            def row(folder, _):
                n = int(folder.name)
                return {"map": "Gamma", "left": "UNLEASHED" if n <= 4 else "TRAGEDY",
                        "leg": 1 if n % 2 else 2, "seed": 123, "unleashed_score": 1 if n <= 4 else 0.5}

            with patch.object(score_unleashed, "verify", side_effect=row):
                result = score_unleashed.score([path])
                self.assertEqual(result["excluded_pairs_with_duplicate_seed_and_fixture"], 1)
                self.assertEqual(result["unleashed"]["games"], 4)
                self.assertEqual(result["unleashed"]["points"], 3.0)
                matches.pop()
                (path / "summary.json").write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError, "Incomplete"):
                    score_unleashed.score([path])

    def test_isolated_and_reproducible(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "copy.wz"
            build(path, unleashed=True)
            self.assertEqual(path.read_bytes(), (ROOT / "dist/TRAGEDY-Unleashed.wz").read_bytes())
            with ZipFile(path) as variant, ZipFile(ROOT / "dist/TRAGEDY.wz") as normal:
                prefix = "multiplay/skirmish/tragedy_unleashed"
                self.assertIsNone(variant.testzip())
                desc = json.loads(variant.read(prefix + ".json"))["AI"]
                self.assertEqual(desc["name"], "TRAGEDY: UNLEASHED")
                self.assertEqual(desc["js"], "tragedy_unleashed.js")
                shared = set(variant.namelist()) & set(normal.namelist())
                self.assertFalse(any(f.startswith("multiplay/") for f in shared))
                self.assertTrue(all(variant.read(f) == normal.read(f) for f in shared))
                includes = re.findall(r'include\("/([^"]+)"\)', variant.read(prefix + ".js").decode())
                self.assertEqual(includes[-1], prefix + "/unleashed.js")
                self.assertEqual(set(includes), {n for n in variant.namelist() if n.startswith(prefix + "/")})
                for name in includes[:-1]:
                    self.assertEqual(variant.read(name), normal.read(name.replace("tragedy_unleashed", "tragedy")))
            for invalid in (dict(audit=True), dict(baseline=True), dict(style="late")):
                with self.assertRaises(ValueError):
                    build(path, unleashed=True, **invalid)

    def test_direct_audit_handles_batches_and_rejects_bad_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            log = Path(temp) / "orders.log"

            def order(t, actor, ok=True):
                return "TRDIRECT " + json.dumps(dict(player=2, t=t, actors=[actor], result=ok)) + "\n"

            good = order(1, 3) + order(1, 4) + order(2, 4) + order(2, 3, False)
            log.write_text(good)
            self.assertEqual(audit_direct(log, 2), dict(commands=3, peak_tick=2, rejected=1))
            with self.assertRaises(ValueError):
                audit_direct(log, 1)
            for bad in ("", good + order(2, 4), good + order(1, 5), good + "TRGEST {}",
                        good + "TRORDERERROR {}", order(2, 3, False)):
                log.write_text(bad)
                with self.assertRaises(ValueError):
                    audit_direct(log, 2)
