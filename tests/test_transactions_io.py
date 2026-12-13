"""Tests for transactions_io."""
import os
import tempfile
import unittest
from scc import file_to_graph
from transactions_io import read_transactions
from temporal_cycles import find_temporal_cycles

def write_csv(text):
    """Writes text to a temporary csv file and returns its path"""
    file = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False, encoding='utf-8')
    file.write(text)
    file.close()
    return file.name

class TestReadCsv(unittest.TestCase):

    def tearDown(self):
        if hasattr(self, 'path'):
            os.remove(self.path)

    def test_header_is_skipped(self):
        self.path = write_csv('source,target,amount,timestamp\nA,B,10,2025-01-01\n')
        self.assertEqual(read_transactions(self.path), [('A', 'B', 10.0, '2025-01-01')])

    def test_no_header_and_empty_lines(self):
        self.path = write_csv('A,B,10,2025-01-01\n\nB,C,5.5,2025-01-02\n')
        self.assertEqual(len(read_transactions(self.path)), 2)

    def test_self_transfer_is_skipped(self):
        self.path = write_csv('A,A,10,2025-01-01\nA,B,1,2025-01-01\n')
        vertices, _, _, transactions = file_to_graph(self.path)
        self.assertEqual(vertices, {'A', 'B'})
        self.assertEqual(len(transactions), 1)

    def test_timestamp_with_time(self):
        self.path = write_csv('A,B,10,2025-01-01T10:00:00\nB,A,10,2025-01-01 12:00\n')
        self.assertEqual(len(find_temporal_cycles(read_transactions(self.path), 2, 1)), 1)

    def test_bad_rows_raise(self):
        for text in ('A,B,10\n', 'A,B,ten,2025-01-01\n', 'A,B,10,yesterday\n'):
            self.path = write_csv(text)
            with self.assertRaises(ValueError):
                read_transactions(self.path)
            os.remove(self.path)
        del self.path

    def test_quoted_account_with_comma(self):
        self.path = write_csv('"A, Inc",B,10,2025-01-01\n')
        self.assertEqual(read_transactions(self.path), [('A, Inc', 'B', 10.0, '2025-01-01')])
