"""Exercise the traffic evidence checker without starting a second engine."""

from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parent))
from field.check_native import traffic


class TrafficTests(unittest.TestCase):
    def setUp(self):
        names = [f"tank{i}" for i in range(12)]
        actors = list(range(101, 113))
        self.ids = {k: [0, 1, i] for k, i in zip(names, actors)}
        self.anchors = {k: {"x": 8, "y": 18} for k in names}
        self.world = [{"t": 602, "units": {k: [8, 18] for k in names}},
                      {"t": 21602, "units": {k: [8, 26] for k in names}}]
        steps = ["box-start", "box-end", "ctrl", "bind"] + ["camera"] * 8 + ["command"]
        self.inputs = [{"key": "group", "actors": actors, "kind": "scout", "step": name,
                        "t": 1002 + 400 * i, "result": True if name == "command" else None}
                       for i, name in enumerate(steps)]
        self.receipt = {"signature": "scout|" + ",".join(map(str, actors)) + "|6,94"}
        self.plans = [{"t": 6002, "orders": {"group": self.receipt}}]

    def evaluate(self):
        return traffic(self.ids, self.anchors, self.world, self.inputs, self.plans)

    def test_paid_selection_and_travel(self):
        result = self.evaluate()
        self.assertEqual(result["cameraInputs"], 8)
        self.assertEqual(result["selectionAndOrderInputs"], 13)
        self.assertEqual(result["allEightTilesAwayMs"], 21602)

    def test_camera_move_after_the_order_cannot_pay_for_it(self):
        self.inputs[-2]["t"] = self.inputs[-1]["t"] + 400
        self.inputs.sort(key=lambda i: i["t"])
        with self.assertRaisesRegex(AssertionError, "Insufficient paid camera"):
            self.evaluate()

    def test_other_group_cannot_certify_the_order(self):
        self.receipt["signature"] = self.receipt["signature"].replace("101,", "301,")
        with self.assertRaisesRegex(AssertionError, "Wrong group receipt"):
            self.evaluate()

    def test_accepted_order_does_not_certify_departure(self):
        self.world[-1]["units"]["tank2"] = [8, 18]
        with self.assertRaisesRegex(AssertionError, "never moved"):
            self.evaluate()

    def test_late_arrival_is_not_success(self):
        self.world[-1]["t"] = 32602
        with self.assertRaisesRegex(AssertionError, "Late departure"):
            self.evaluate()


if __name__ == "__main__":
    unittest.main()
