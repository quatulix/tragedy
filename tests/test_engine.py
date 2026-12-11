"""Check engine selection without starting Warzone 2100."""

import argparse
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/04-testing"))
from run_matches import resolve_engine


class EngineTests(unittest.TestCase):
    def test_priority(self):
        parser = argparse.ArgumentParser()
        explicit = Path(__file__).resolve()
        configured = Path(sys.executable).resolve()
        with patch.dict(os.environ, {"WZ2100_BIN": str(configured)}), patch("shutil.which") as which:
            self.assertEqual(resolve_engine(parser, explicit), explicit)
            self.assertEqual(resolve_engine(parser, None), configured)
            which.assert_not_called()
            del os.environ["WZ2100_BIN"]
            which.return_value = str(configured)
            self.assertEqual(resolve_engine(parser, None), configured)
            which.assert_called_once_with("warzone2100")

    def test_invalid_override_does_not_silently_switch_engines(self):
        with patch.dict(os.environ, {"WZ2100_BIN": sys.executable}), patch("sys.stderr"):
            with self.assertRaises(SystemExit) as error:
                resolve_engine(argparse.ArgumentParser(), ROOT)
            self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
