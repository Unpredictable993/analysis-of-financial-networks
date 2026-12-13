"""Tests for grouping."""
import unittest
from grouping import find_grouping

class TestGrouping(unittest.TestCase):
    TRANSACTIONS = [('S', 'A', 25000.0, '2025-01-01'), ('S', 'B', 25000.0, '2025-01-02'), ('S', 'C', 25000.0, '2025-01-03'), ('A', 'D', 25000.0, '2025-01-04'), ('B', 'D', 25000.0, '2025-01-05'), ('C', 'D', 25000.0, '2025-01-06'), ('X', 'Y', 10000.0, '2025-01-01'), ('Y', 'Z', 10000.0, '2025-01-10')]

    def test_scheme_found(self):
        schemes = find_grouping(self.TRANSACTIONS, 5, 3)
        self.assertEqual(len(schemes), 1)
        source, target, mids, transactions = schemes[0]
        self.assertEqual((source, target, mids), ('S', 'D', {'A', 'B', 'C'}))
        self.assertEqual(len(transactions), 6)

    def test_too_few_intermediaries(self):
        self.assertEqual(find_grouping(self.TRANSACTIONS, 5, 4), [])

    def test_time_window(self):
        self.assertEqual(find_grouping(self.TRANSACTIONS, 2, 3), [])

    def test_order_in_time(self):
        reversed_time = [('S', m, 1.0, '2025-01-05') for m in 'ABC'] + [(m, 'D', 1.0, '2025-01-01') for m in 'ABC']
        self.assertEqual(find_grouping(reversed_time, 10, 3), [])

    def test_parallel_transfers_do_not_count_as_distinct_intermediaries(self):
        tx = [('S', 'A', 1, '2025-01-01'), ('S', 'A', 2, '2025-01-02'), ('A', 'D', 3, '2025-01-03')]
        self.assertEqual(find_grouping(tx, 5, 2), [])
