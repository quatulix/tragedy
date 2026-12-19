"""Verify that SVG points, labels and dates match the benchmark history."""

import json
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from elo_timeline import timeline


SVG = "{http://www.w3.org/2000/svg}"
LEAGUE = json.loads((ROOT / "validation/elo-2026-12-12.json").read_bytes())


def benchmark(index, kind="estimate"):
    return {
        "id": f"run-{index}",
        "timestamp": f"2026-12-{10 + index // 15}T16:{index % 15:02d}:00+01:00",
        "label": "Research & scouting <revision 2>",
        "kind": kind,
        "games": 28 if kind == "league" else 4,
        "ratings": {name: record["elo"] for name, record in LEAGUE["ratings"].items()},
    }


class TimelineTests(unittest.TestCase):
    def test_league_settings_are_visible_and_do_not_change_the_series(self):
        points = [benchmark(i) for i in range(4)]
        before = ET.fromstring(timeline(points))
        after = ET.fromstring(timeline(points, LEAGUE["settings"]))
        labels = " ".join(t.text for t in after.findall(f"{SVG}text"))
        for word in ("4.7.0", "Medium", "Gamma", "Monocot"):
            self.assertIn(word, labels)
        for doc in (before, after):
            self.assertEqual(len(doc.findall(".//*[@data-trend]")), 1)
        self.assertEqual([ET.tostring(g) for g in before.findall(f"{SVG}g")],
                         [ET.tostring(g) for g in after.findall(f"{SVG}g")])

    def test_single_benchmark_contains_exact_latest_values_and_no_invented_segments(self):
        point = benchmark(0, "league")
        svg = ET.fromstring(timeline([point]))
        self.assertEqual(len(svg.findall(f"{SVG}g/{SVG}circle")), 8)
        self.assertFalse(svg.findall(f".//{SVG}polyline"))
        texts = [element.text for element in svg.findall(f"{SVG}text")]
        for bot, value in point["ratings"].items():
            self.assertIn(bot, texts)
            self.assertIn(f"{value:.1f}", texts)
        self.assertIn("Dec 10", texts)

    def test_every_point_is_shown_even_on_the_same_day(self):
        points = [benchmark(i) for i in range(39)] + [benchmark(39, "league")]
        svg = ET.fromstring(timeline(points))
        groups = svg.findall(f"{SVG}g")
        self.assertEqual({group.attrib["data-bot"] for group in groups}, set(points[0]["ratings"]))
        for group in groups:
            dots = group.findall(f"{SVG}circle")
            self.assertEqual(len(dots), 40)
            self.assertEqual(len(group.find(f"{SVG}polyline").attrib["points"].split()), 40)
            xs = [float(dot.attrib["cx"]) for dot in dots]
            self.assertEqual(xs, sorted(set(xs)))
            self.assertEqual([dot.attrib["data-kind"] for dot in dots], [p["kind"] for p in points])
            self.assertNotEqual(dots[0].attrib["fill"], dots[-1].attrib["fill"])
            self.assertIn(points[0]["label"], dots[0].find(f"{SVG}title").text)
        texts = [element.text for element in svg.findall(f"{SVG}text")]
        for day in ("Dec 10", "Dec 11", "Dec 12"):
            self.assertEqual(texts.count(day), 1)

    def test_three_digit_axis_keeps_both_endpoints_and_separates_labels(self):
        for count in (108, 120, 164, 211):
            with self.subTest(count=count):
                svg = ET.fromstring(timeline([benchmark(i) for i in range(count)]))
                labels = [node for node in svg.findall(f"{SVG}text") if float(node.get("y")) == 596]
                self.assertEqual((labels[0].text, labels[-1].text), ("1", str(count)))
                for a, b in zip(labels, labels[1:]):
                    distance = float(b.get("x")) - float(a.get("x"))
                    self.assertGreaterEqual(distance, 4 * (len(a.text) + len(b.text)) + 5)
                for group in svg.findall(f"{SVG}g"):
                    self.assertEqual(len(group.findall(f"{SVG}circle")), count)

    def test_tied_elo_names_do_not_overlap(self):
        point = benchmark(0)
        point["ratings"] = dict.fromkeys(point["ratings"], 1500)
        svg = ET.fromstring(timeline([point]))
        positions = sorted(float(t.attrib["y"]) for t in svg.findall(f"{SVG}text")
                           if t.text in point["ratings"])
        self.assertEqual(len(positions), 8)
        self.assertTrue(all(b - a >= 24 for a, b in zip(positions, positions[1:])))

    def test_incomplete_or_invalid_observations_are_rejected(self):
        point = benchmark(0)
        with self.assertRaises(ValueError):
            timeline([])
        with self.assertRaises(ValueError):
            timeline([dict(point, kind="unverified")])
        point["ratings"]["TRAGEDY"] = float("nan")
        with self.assertRaises(ValueError):
            timeline([point])
        del point["ratings"]["TRAGEDY"]
        with self.assertRaises(ValueError):
            timeline([point])


if __name__ == "__main__":
    unittest.main()
