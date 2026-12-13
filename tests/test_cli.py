"""End-to-end CLI smoke tests."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

class TestCLI(unittest.TestCase):
    def test_all_algorithms(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sample.csv'
            path.write_text('A,B,10,2025-01-01\nB,A,10,2025-01-02\n', encoding='utf-8')
            result = subprocess.run([sys.executable, 'main.py', '-f', str(path), '-a', 'all', '--flow', 'A', 'B'], capture_output=True, text=True, encoding='utf-8', timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            for label in ('[SCC]', '[Cycles]', '[Grouping]', '[PageRank]'):
                self.assertIn(label, result.stdout)

    def test_invalid_cycle_length(self):
        result = subprocess.run([sys.executable, 'main.py', '-k', '0'], capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 2)
