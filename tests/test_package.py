"""Verify that the installable artifacts match the sources and exclude lab code."""

import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / "tools"))
from package_ai import build


class PackageTests(unittest.TestCase):
    def test_release_archives(self):
        for baseline in (False,True):
            name = "TRAGEDY-Fixed.wz" if baseline else "TRAGEDY.wz"
            module = "tragedy_base" if baseline else "tragedy"
            with self.subTest(package=name), tempfile.TemporaryDirectory() as tmp:
                copy = Path(tmp)/name
                build(copy,baseline)
                self.assertEqual(copy.read_bytes(),(ROOT/"dist"/name).read_bytes())
                with ZipFile(copy) as archive:
                    self.assertIsNone(archive.testzip())
                    prefix = "multiplay/skirmish/"
                    descriptor = json.loads(archive.read(prefix+module+".json"))
                    self.assertEqual(descriptor["AI"]["js"],module+".js")
                    entry = archive.read(prefix+module+".js").decode()
                    loaded = set(re.findall(r'include\("/([^"]+)"\)',entry))
                    self.assertEqual(loaded, {p for p in archive.namelist() if p.startswith(prefix+module+"/")})
                    for filename in archive.namelist():
                        self.assertTrue(filename.startswith((prefix,"tragedy-notices/")))
                    self.assertNotIn("function trAuditSight",entry)
                    self.assertIn("const TR_FIXED = "+str(baseline).lower()+";",entry)


if __name__ == "__main__":
    unittest.main()
