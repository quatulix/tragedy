"""Recheck the cost of each individual purchase independently of the JS dispatcher."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/04-testing"))
from audit_inputs import PurchaseAudit, audit_inputs


def build(action, result=True):
    rows = []
    for step in ("panel", "building-symbol", "command"):
        row = dict(kind="build", key="same", actors=[10], action=action, step=step,
                   result=result if step == "command" else None)
        if step == "panel":
            row["panel"] = "construction"
        rows.append(row)
    return rows


class PurchaseInputs(unittest.TestCase):
    def replay(self, rows):
        check = PurchaseAudit(require_actions=True)
        for row in rows:
            check.observe(row)
        return check

    def test_a_rejected_placement_also_costs_a_full_attempt(self):
        rows = build(1, False) + build(2)
        self.assertEqual(self.replay(rows).attempts, {"build": 2})
        for i in (0, 1, 3, 4):
            with self.subTest(step=i), self.assertRaises(ValueError):
                self.replay(rows[:i] + rows[i+1:])

    def test_cancelled_menu_cannot_fund_the_next_attempt(self):
        with self.assertRaisesRegex(ValueError, "icon"):
            self.replay(build(1)[:1] + build(3)[1:])

    def test_purchase_cannot_change_actor_or_reuse_a_closed_transaction(self):
        for mutate in (dict(actors=[11]), dict(kind="research"), dict(key="other")):
            first = build(1)
            first[-1].update(mutate)
            with self.assertRaisesRegex(ValueError, "transaction"):
                self.replay(first)
        with self.assertRaisesRegex(ValueError, "transaction"):
            self.replay(build(1) + build(1))

    def test_research_and_production_require_their_own_menu(self):
        for kind, panel in (("research", "research"), ("produce", "production")):
            menu, _, command = build(1)
            for row in (menu, command):
                row["kind"] = kind
            with self.assertRaisesRegex(ValueError, "menu"):
                self.replay([menu, command])
            with self.assertRaisesRegex(ValueError, "Unpaid"):
                self.replay([command])
            self.assertEqual(self.replay([{**menu, "panel": panel}, command]).attempts, {kind: 1})

    def test_legacy_and_numbered_logs_do_not_mix(self):
        previous = build(1)[0]
        del previous["action"]
        PurchaseAudit().observe(previous)
        with self.assertRaisesRegex(ValueError, "numbers"):
            self.replay([previous])
        for rows in ([previous] + build(1), build(1) + [previous]):
            check = PurchaseAudit()
            with self.assertRaisesRegex(ValueError, "numbers"):
                for row in rows:
                    check.observe(row)

    def test_timing_alone_cannot_validate_a_shortcut(self):
        def replay_file(rows):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "tragedy.1.log"
                lines = ['TRSTATE {"droids":1,"oil":0,"visible":0}']
                for n, row in enumerate(rows, 1):
                    lines.append("TRGEST " + json.dumps(dict(row, t=n*100, n1=n, n60=n, fatigueUntil=0)))
                path.write_text("\n".join(lines), encoding="utf-8")
                return audit_inputs(path, require_actions=True)

        self.assertEqual(replay_file(build(1))["accepted"], {"build": 1})
        with self.assertRaisesRegex(ValueError, "Unpaid"):
            replay_file([build(1)[0], build(1)[2]])
