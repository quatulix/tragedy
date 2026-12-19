"""Small counterexamples for the second field, deployment costs and construction records."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
import unittest
from unittest.mock import patch

import check_batteries as fights
import check_purchases as purchases
import check_formations as assembly
import check_inventory as overlap
import current
import check_jobs as jobs
import check_openings as short
import check_projects as research
import check_samples as samples
import check_repeatability as control
import check_reference as league
import sensitivity
from paired_scores import batch_names
from verify import HERE, table


class Evidence(unittest.TestCase):
    def test_survival_in_same_game(self):
        def row(player, opponent):
            keys = ("completed_oil_8", "units_8", "built_8", "research_8", "lost_trucks_8")
            return {"points": "0", **dict(zip(keys, map(str, player))),
                    **{"enemy_"+k: str(v) for k, v in zip(keys, opponent)}}
        values = [row([8, 3, 10, 4, 1], [6, 5, 10, 6, 0]),
                  row([4, 3, 9, 3, 0], [5, 5, 11, 6, 0]),
                  row([6, 8, 13, 4, 0], [9, 7, 11, 5, 1]),
                  row([4, "", 13, 0, 0], [1, 2, 1, 1, 0])]
        result = current.pressure(values)
        self.assertEqual(result["games"], 4)
        self.assertEqual(result["observed"], 3)
        self.assertEqual(result["units_8"]["lower"], 2)
        self.assertEqual(result["built_at_least_as_many_but_fewer_alive"], 1)
        self.assertEqual(result["lost_trucks_8"]["mean_gap"], 0)

    def test_seed_shared_across_different_fixtures(self):
        before = {"a": (1, 13), "b": (1, 14), "c": (0, 15), "d": (0.5, 16)}
        after = {"a": (0, 13), "b": (0, 18), "c": (1, 14), "d": (0.5, 19)}
        stats = current.reused_values(before, after)
        self.assertEqual(stats["repeated_values"], 1)
        self.assertEqual(stats["same_seed"], 1)
        self.assertEqual(stats["retained"], 2)
        self.assertEqual((stats["before_points"], stats["after_points"]), (1.5, 0.5))
        with self.assertRaisesRegex(ValueError, "Seed schedule"):
            current.reused_values(before, {"a": (0, 13)})

    def test_opening_inventory(self):
        short_runs, long_runs = table("diagnostics.csv"), table("openings.csv")
        stats = overlap.inventory()
        self.assertEqual(stats["distinct"], len(short_runs)+20)
        self.assertEqual(stats["shared"], len(long_runs)-20)
        both = {r["journal_sha256"] for r in short_runs}
        example = next(r for r in long_runs if r["log_sha256"] in both)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            overlap.reconcile(short_runs, long_runs+[example], set())
        with self.assertRaisesRegex(ValueError, "scored"):
            overlap.reconcile(short_runs, long_runs, {example["log_sha256"]})
        for column, message in (("position", "fixture"), ("oil_end", "measurement")):
            before = example[column]
            example[column] = str(int(before)+1)
            with self.assertRaisesRegex(ValueError, message):
                overlap.reconcile(short_runs, long_runs, set())
            example[column] = before
        with self.assertRaisesRegex(ValueError, "inventory"):
            overlap.reconcile(short_runs, [r for r in long_runs if r is not example], set())

    def test_substituted_fixture_pairs(self):
        _, order, _ = sensitivity.read_baseline()
        complete = purchases.screen_schedule(order, 28)
        def require_pair(k):
            return {(*k[:3], seat) for seat in (1, 2)}

        changed = 0
        for size, experiment in ((8, "paths167"), (16, "starts173"), (8, "ranks183")):
            panel = purchases.screen_schedule(order, size, experiment)
            purchases.check_schedule(order, size, panel, experiment)
            for original in sorted(k for k in panel if k[3] == 1):
                for replacement in sorted(k for k in complete-panel if k[3] == 1):
                    substitute = (panel-require_pair(original)) | require_pair(replacement)
                    self.assertEqual(len(substitute), size)
                    self.assertEqual({(*k[:3], 3-k[3]) for k in substitute}, substitute)
                    with self.assertRaisesRegex(ValueError, "registered fixtures"):
                        purchases.check_schedule(order, size, substitute, experiment)
                    changed += 1
        self.assertEqual(changed, 128)

    def test_two_different_eight_game_screens(self):
        _, order, _ = sensitivity.read_baseline()
        a = purchases.screen_schedule(order, 8, "ranks183")
        b = purchases.screen_schedule(order, 8, "paths167")
        self.assertEqual(len(a & b), 4)
        self.assertEqual({game[2] for game in a}, {"Cobra", "SemperFi"})
        with self.assertRaisesRegex(ValueError, "registered fixtures"):
            purchases.check_schedule(order, 8, a, "paths167")
        with self.assertRaisesRegex(ValueError, "registered fixtures"):
            purchases.check_schedule(order, 8, b, "ranks183")

    def test_formation_receipts(self):
        rows, games, logs = [], [], []
        for build in ("harbor3", "phalanx", "company"):
            for i in range(8):
                k = "ranks183-"+build
                journal = build+str(i)
                active = int(build != "harbor3")
                games.append(dict(inputs_sha256=journal, batch=k, inputs=500, seconds=1000))
                logs.append(dict(journal=journal, batch=k, scouts=100))
                rows.append(dict(journal=journal, batch=k, inputs=10*active, commands=2*active,
                                 success=2*active, recipients=3*active, unique=2*active,
                                 repeated=active, peak=2*active, first_wave_ms=215000))
        result = assembly.verify(rows, games, logs)
        self.assertEqual(result["ranks183-company"]["repeated"], 8)
        for key, value in (("journal", "phalanx1"), ("inputs", 3), ("commands", 1), ("success", 3),
                           ("recipients", 5), ("unique", 4), ("repeated", -1), ("peak", 1),
                           ("first_wave_ms", 1001999)):
            bad = deepcopy(rows)
            bad[-1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                assembly.verify(bad, games, logs)

    def test_sensitivity_full_panel_matches_existing_estimates(self):
        independent = json.loads((HERE / "independent_league.json").read_bytes())
        direct = league.evaluate(independent)
        fits = sensitivity.compare("quay-repeat")["fits"]
        self.assertEqual(len(fits), 10)
        for refit in direct["reestimates"]:
            field = refit["field"]
            self.assertAlmostEqual(fits["all"][field]["delta"], refit["means"][2])
            self.assertEqual(fits["without NullBot"][field]["games_per_build"], 72)
            self.assertEqual(fits["without NullBot"][field]["points"], [36, 43])
            self.assertEqual(fits["without Monocot"][field]["games_per_build"], 42)

    def test_missing_game_of_excluded_opponent(self):
        first, order, stock = sensitivity.read_baseline()
        rows = {sensitivity.game_key(g): g for g in first["games"] if g["left"] == "TRAGEDY"}
        incomplete = dict(rows)
        del incomplete[next(k for k in rows if k[2] == "NullBot")]
        with self.assertRaisesRegex(ValueError, "complete"):
            sensitivity.selection(order, stock, [rows, incomplete], "NullBot")

    def test_different_arms_required(self):
        with self.assertRaisesRegex(ValueError, "different"):
            batch_names("streets75", ("market", "market"))

    def test_partial_panel_has_no_rating(self):
        with self.assertRaisesRegex(ValueError, "complete leagues"):
            sensitivity.compare("dividend-top")

    def reject(self, module, name, mutate):
        cache = deepcopy(table(name))
        mutate(cache)
        lookup = lambda f: cache if f == name else table(f)
        with patch.object(module, "table", side_effect=lookup), self.assertRaises(ValueError):
            module.check()

    def test_authentic(self):
        with redirect_stdout(io.StringIO()):
            fights.check()
            jobs.check()
            research.check()
            samples.check()
            short.check()
            control.check(json.loads((HERE / "mirror84-report.json").read_bytes()))
            league.check_records((HERE / "independent_league.json").read_bytes())

    def test_natural_defeat_in_stopped_panel(self):
        def remove(rows):
            rows[:] = [r for r in rows if r["natural_loss"] != "1"]
        self.reject(short, "diagnostics.csv", remove)

    def test_stopped_duplicate_input_hash(self):
        self.reject(short, "diagnostics.csv",
                    lambda rows: rows[0].update(journal_sha256=rows[1]["journal_sha256"]))

    def test_stopped_comparison_delta(self):
        self.reject(short, "diagnostic_totals.csv", lambda rows: rows[0].update(combatants_delta="-1"))

    def test_stopped_sample_truncated(self):
        self.reject(short, "diagnostics.csv", lambda rows: rows[0].update(cutoff_s="9999"))

    def test_purchase_summaries(self):
        ledger = [dict(batch="numbered", inputs_sha256="digest", inputs=55, accepted=10, rejected=3)]
        row = dict(batch="numbered", journal="digest", build=4, build_menus=5, icons=5, produce=3,
                   produce_menus=3, research=2, research_menus=2, rejected=2,
                   other_accepted=3, other_rejected=1, other_inputs=14,
                   scouts=2, alt=2, groups=4, partial=1, build_pages=5,
                   produce_pages=3, research_pages=2, component_pages=4, designs=1, filters=1)

        def totals(records, games=ledger):
            lookup = {"matches.csv": games, "purchases.csv": records}
            with patch.object(purchases, "table", side_effect=lookup.__getitem__):
                return purchases.fresh({"numbered"})

        self.assertEqual(totals([row])["numbered"]["build"], 4)
        for key in row.keys() - {"journal", "batch"}:
            with self.subTest(field=key), self.assertRaises(ValueError):
                totals([{**row, key: row[key]+1}])
        for change in (dict(build_pages=3, other_inputs=16), dict(produce_pages=2, other_inputs=15),
                       dict(research_pages=1, other_inputs=15), dict(filters=0, other_inputs=15),
                       dict(component_pages=3, other_inputs=15)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                totals([dict(row, **change)])
        for bad in ([], [row, row], [dict(row, journal="swapped")], [dict(row, batch="old")]):
            with self.assertRaises(ValueError):
                totals(bad)
        with self.assertRaises(ValueError):
            totals([row], ledger+ledger)

    def test_two_distinct_input_journals_per_duel(self):
        game = {"batch": "duel"}
        for side in ("old", "new"):
            for key, value in dict(inputs=16, accepted=3, rejected=0, inputs_sha256=side).items():
                game[side+"_"+key] = value
        rows = [dict(batch="duel-"+side, journal=side, build=1, build_menus=1, icons=1, produce=1,
                     produce_menus=1, research=1, research_menus=1, rejected=0,
                     other_accepted=0, other_rejected=0, other_inputs=5,
                     scouts=0, alt=0, groups=0, partial=0, build_pages=1,
                     produce_pages=1, research_pages=1, component_pages=0, designs=0, filters=1) for side in ("old", "new")]
        lookup = {"direct.csv": [game], "duel_purchases.csv": rows}
        with patch.object(purchases, "table", side_effect=lookup.__getitem__):
            expected = {"duel-old", "duel-new"}
            self.assertEqual(set(purchases.fresh(expected, duels=True)), expected)
            rows[1]["journal"] = "old"
            with self.assertRaises(ValueError):
                purchases.fresh(expected, duels=True)
            rows.pop()
            with self.assertRaises(ValueError):
                purchases.fresh(expected, duels=True)

    def test_wrong_template(self):
        self.reject(fights, "battery_costs.csv", lambda rows: rows[0].update(cost="179"))

    def test_both_teams_repriced(self):
        def change(rows):
            for r in rows:
                r["cost"] = str(int(r["cost"]) + 1)
        self.reject(fights, "batteries.csv", change)

    def test_missing_arm(self):
        def change(rows):
            rows[:] = [r for r in rows if (r["trial"], r["variant"]) != ("ground77", "veteran")]
        self.reject(fights, "batteries.csv", change)

    def test_repeated_lineup(self):
        def change(rows):
            for r in rows:
                if r["trial"] == "array67" and r["variant"] == "viper" and r["slot"] == r["trial_slot"]:
                    r["team"] = "mmmtmttttttm"
        self.reject(fights, "batteries.csv", change)

    def test_duplicate_job(self):
        self.reject(jobs, "assignments.csv", lambda rows: rows.append(rows[0]))

    def test_wrong_observation_tick(self):
        self.reject(jobs, "assignments.csv", lambda rows: rows[0].update(ready_after_ms="23"))

    def test_duplicate_project(self):
        self.reject(research, "projects.csv", lambda rows: rows.append(rows[0]))

    def test_lost_project(self):
        self.reject(research, "projects.csv", lambda rows: rows.pop())

    def test_project_in_prior_interval(self):
        def change(rows):
            r = next(r for r in rows if 480002 < int(r["time_ms"]) < 720002)
            r["time_ms"] = "480002"
        self.reject(research, "projects.csv", change)

    def test_edited_total(self):
        self.reject(research, "research_games.csv", lambda rows: rows[0].update(a_cost12="72"))

    def test_control_selection(self):
        doc = json.loads((HERE / "mirror84-report.json").read_bytes())
        doc["rows"][0]["shared_seed"] = not doc["rows"][0]["shared_seed"]
        with self.assertRaises(ValueError):
            control.check(doc)

    def test_control_reused_as_evidence(self):
        doc = json.loads((HERE / "mirror84-report.json").read_bytes())
        doc["rows"][0]["games"][0]["profile"] = table("matches.csv")[0]["game_log_sha256"]
        with self.assertRaises(ValueError):
            control.check(doc)

    def test_omitted_early_defeat(self):
        def change(rows):
            rows[:] = [r for r in rows if not r["natural_result"]]
        self.reject(samples, "measured_openings.csv", change)

    def test_inputs_past_last_frame(self):
        self.reject(samples, "measured_openings.csv", lambda rows: rows[0].update(inputs_at_sample="123"))

    def test_different_league(self):
        raw = (HERE / "independent_league.json").read_bytes()
        with self.assertRaises(ValueError):
            league.check_records(raw + b"\n")


if __name__ == "__main__":
    unittest.main()
