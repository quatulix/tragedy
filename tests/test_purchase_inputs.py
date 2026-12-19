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

    def test_scout_needs_its_own_final_modifier(self):
        alt = dict(controls=2, action=1, key="location", kind="scout",
                   actors=[2], step="alt", result=None)
        click = dict(alt, step="command", result=True)
        self.assertEqual(self.replay([alt, click]).scouts, 1)
        self.assertEqual(self.replay([alt, dict(click, result=False)]).scouts, 1)
        for rows in ([click], [alt, dict(click, action=2)], [alt, alt, click],
                     [alt, dict(alt, step="camera"), click], [dict(alt, kind="move")]):
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, "Alt"):
                self.replay(rows)

    def test_partial_group_receipt_and_distinct_members(self):
        click = dict(controls=2, action=1, key="team", kind="move", actors=[1, 2, 3],
                     applied=[1, 3], step="command", result=False)
        self.assertEqual(self.replay([click]).partial, 1)
        self.assertEqual(self.replay([dict(click, applied=[])]).partial, 0)
        self.assertEqual(self.replay([dict(click, result=True, applied=[1, 2, 3])]).groups, 1)
        for result, applied in [(True, [1]), (False, [1, 2, 3]), (False, [3, 1]),
                                (False, [1, 1]), (False, [4]), (False, None)]:
            with self.subTest(applied=applied), self.assertRaisesRegex(ValueError, "group receipt"):
                self.replay([dict(click, result=result, applied=applied)])

    def test_no_downgrading_an_alt_audit(self):
        journal = build(1)
        for item in journal:
            item["controls"] = 2
        self.replay(journal)
        del journal[-1]["controls"]
        with self.assertRaisesRegex(ValueError, "control version"):
            self.replay(journal)
        with self.assertRaisesRegex(ValueError, "control version"):
            PurchaseAudit(require_alt=True).observe(journal[-1])

    def pages(self, kind, steps, action=1):
        panel = PurchaseAudit.panels[kind]
        return [dict(kind=kind, key="item", actors=[12], action=action, controls=3,
                     step=step, panel=panel if step in ("panel", "page") else None,
                     result=True if step == "command" else None) for step in steps.split()]

    def test_tab_is_required_for_each_purchase_even_after_a_rejection(self):
        for kind in ("research", "build", "produce"):
            menu = "panel" if kind == "research" else "panel show-all"
            tail = "page building-symbol command" if kind == "build" else "page command"
            first = self.pages(kind, menu + " " + tail)
            first[-1]["result"] = False
            second = self.pages(kind, "panel " + tail, 2)
            result = self.replay(first + second)
            self.assertEqual(result.attempts, {kind: 2})
            self.assertEqual(result.pages, {kind: 2})
            for bad in (second[2:], [dict(second[1], panel="wrong")] + second[2:],
                        [second[1]] + second[1:]):
                with self.subTest(kind=kind, bad=bad), self.assertRaises(ValueError):
                    self.replay(first + [second[0]] + bad)

    def test_filter_is_shared_across_lists_and_survives_cancellation(self):
        interrupted = self.pages("build", "panel show-all")
        purchase = self.pages("produce", "panel page command", 2)
        self.assertEqual(self.replay(interrupted + purchase).filters, 1)
        with self.assertRaises(ValueError):
            self.replay(purchase)
        with self.assertRaises(ValueError):
            self.replay(interrupted + self.pages("produce", "panel show-all page command", 2))
        with self.assertRaises(ValueError):
            self.replay(self.pages("research", "panel show-all page command"))

    def test_design_tabs_and_reopening_the_factory_are_not_interchangeable(self):
        rows = self.pages("produce", "design show-all template-page new-design body-page body "
                          "propulsion-page propulsion turret-class turret-page turret "
                          "confirm-design close-design panel page command")
        result = self.replay(rows)
        self.assertEqual((result.designs, result.component_pages, result.filters), (1, 4, 1))
        for index in range(len(rows) - 1):
            with self.subTest(index=index), self.assertRaises(ValueError):
                self.replay(rows[:index] + rows[index+1:])
        before, after = rows[:4], rows[4:]
        with self.assertRaises(ValueError):
            self.replay(before + [after[1], after[0]] + after[2:])

    def test_new_comparisons_reject_older_versions_from_the_first_event(self):
        for version in (1, 2, 4, True, 3.0):
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, "control version"):
                PurchaseAudit(require_pages=True).observe(dict(build(1)[0], controls=version))
