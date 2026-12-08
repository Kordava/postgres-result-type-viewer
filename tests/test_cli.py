"""Verify postgres-result-type-viewer through the installed command."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path


class CommandTests(unittest.TestCase):
    """Compare command results with independently specified cases."""

    def test_examples(self):
        """Check valid outputs and diagnostic failures through JSON and process status."""
        cases = [('wire fields',
          [{'name': 'weight', 'type': 'numeric', 'hex': '000500010000000c04d2162e23340d801ed2'},
           {'name': 'tags',
            'type': 'text[]',
            'hex': '00000001000000010000001900000003000000010000000178ffffffff00000000'},
           {'name': 'sample', 'type': 'timestamptz', 'hex': '00000000055d4a80'}],
          {'weight': '12345678.901234567890',
           'tags': ['x', None, ''],
           'sample': '2000-01-01T00:01:30.000000Z'},
          None),
         ('truncated',
          [{'name': 'tags',
            'type': 'text[]',
            'hex': '00000001000000010000001900000003000000010000000178ffffffff0000'}],
          None,
          'tags: damaged')]
        with tempfile.TemporaryDirectory() as work:
            scenario = Path(work) / "scenario.json"
            for name, payload, expected, diagnostic in cases:
                with self.subTest(case=name):
                    scenario.write_text(json.dumps(payload), encoding="utf-8")
                    result = subprocess.run(["postgres-result-type-viewer", scenario], capture_output=True,
                                            text=True, timeout=8)
                    if diagnostic is None:
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(json.loads(result.stdout), expected)
                    else:
                        self.assertEqual(result.returncode, 2)
                        self.assertEqual(result.stdout, "")
                        self.assertIn(diagnostic, result.stderr)
