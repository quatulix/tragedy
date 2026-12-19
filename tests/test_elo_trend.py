"""Regression checks for the TRAGEDY fit and the eight observed Elo series."""

import json
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import elo_timeline


HISTORY = json.loads((ROOT / "validation/elo-history.json").read_bytes())["benchmarks"]


class TrendTests(unittest.TestCase):
    def assert_curve(self, values, expected):
        samples = elo_timeline.trend(values)
        xs = [x for x, _ in samples]
        self.assertGreaterEqual(len(xs), 3)
        self.assertAlmostEqual(xs[0], 0)
        self.assertAlmostEqual(xs[-1], len(values) - 1)
        self.assertTrue(all(x < y for x, y in zip(xs, xs[1:])))
        for x, fitted in samples:
            self.assertAlmostEqual(fitted, expected(x), places=6)

    def test_quadratic_turning_point_is_preserved(self):
        for count in (3, 17):
            with self.subTest(count=count):
                def curve(x):
                    return 1180 + 1.75 * (x - (count - 1) / 2) ** 2

                self.assert_curve([curve(i) for i in range(count)], curve)

    def test_constant_and_linear_histories_stay_stable_over_the_full_range(self):
        for slope in (0, 0.375, -0.5):
            with self.subTest(slope=slope):
                self.assert_curve([1350 + slope * i for i in range(513)], lambda x: 1350 + slope * x)

    def test_global_least_squares_does_not_interpolate_noise(self):
        # A fourth difference is orthogonal to every polynomial through degree
        # three, so adding this residual leaves the known least-squares fit intact.
        residual = [1, -4, 6, -4, 1]
        self.assert_curve([1250 + 10 * r for r in residual], lambda x: 1250)

    def assert_observations(self, svg, points):
        series = svg.findall(".//*[@data-bot]")
        self.assertEqual(len(series), 8)
        self.assertEqual({s.get("data-bot") for s in series}, set(points[0]["ratings"]))
        for s in series:
            dots = s.findall(".//*[@data-kind]")
            self.assertEqual([dot.get("data-kind") for dot in dots], [p["kind"] for p in points])
        self.assertEqual(len(svg.findall(".//*[@data-kind]")), 8 * len(points))

    def test_full_history_has_one_distinct_tragedy_trend_and_all_observations(self):
        svg = ET.fromstring(elo_timeline.timeline(HISTORY))
        overlays = svg.findall(".//*[@data-trend]")
        self.assertEqual([node.get("data-trend") for node in overlays], ["TRAGEDY"])
        self.assert_observations(svg, HISTORY)

    def test_long_history_fits_both_endpoints_even_when_input_is_out_of_order(self):
        points = [dict(HISTORY[i % len(HISTORY)], timestamp=f"2026-12-10T12:{i//60:02d}:{i%60:02d}+01:00")
                  for i in range(513)]
        svg = ET.fromstring(elo_timeline.timeline(points[::-1]))
        self.assert_observations(svg, points)
        series, = svg.findall(".//*[@data-bot='TRAGEDY']")
        dots = series.findall(".//*[@data-kind]")
        observed = series.find("{*}polyline")
        curve, = svg.findall(".//*[@data-trend]")
        self.assertGreaterEqual(float(curve.get("stroke-width")), 2*float(observed.get("stroke-width")))
        samples = curve.get("d")[1:].split(" L")
        for i in (0, -1):
            self.assertEqual(samples[i].split(",")[0], dots[i].get("cx"))
            self.assertIn(points[i]["label"], dots[i].find("{*}title").text)
        ticks = [node.text for node in svg.findall("{*}text")]
        self.assertIn("1", ticks)
        self.assertIn(str(len(points)), ticks)

    def test_only_tragedy_values_affect_the_fit_on_a_fixed_axis(self):
        def overlay(offset, slope):
            points = []
            for i, point in enumerate(HISTORY[:8]):
                # Keep the chart bounds identical while changing stock results.
                ratings = dict.fromkeys(point["ratings"], 1500 + offset * i)
                ratings.update({"SemperFi": 1950, "Turtle AI": 1050, "TRAGEDY": 1200 + slope * i})
                points.append(dict(point, ratings=ratings))
            svg = ET.fromstring(elo_timeline.timeline(points))
            node, = svg.findall(".//*[@data-trend='TRAGEDY']")
            return ET.tostring(node)

        reference = overlay(0, 20)
        self.assertEqual(overlay(30, 20), reference)
        self.assertNotEqual(overlay(0, -10), reference)

    def test_fewer_than_three_benchmarks_add_no_trend_points(self):
        for count in (0, 1, 2):
            with self.subTest(count=count):
                points = HISTORY[:count]
                self.assertEqual(elo_timeline.trend([p["ratings"]["TRAGEDY"] for p in points]), [])
                if points:
                    svg = ET.fromstring(elo_timeline.timeline(points))
                    self.assertFalse(svg.findall(".//*[@data-trend]"))
                    self.assert_observations(svg, points)


if __name__ == "__main__":
    unittest.main()
