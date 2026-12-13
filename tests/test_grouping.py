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

    def test_spread_over_a_year_is_not_a_scheme(self):
        # every route takes 2 days, but the routes are months apart
        tx = [('S', 'A', 1, '2025-01-01'), ('A', 'D', 1, '2025-01-03'),
              ('S', 'B', 1, '2025-06-01'), ('B', 'D', 1, '2025-06-03'),
              ('S', 'C', 1, '2025-12-01'), ('C', 'D', 1, '2025-12-03')]
        self.assertEqual(find_grouping(tx, 10, 3), [])

    def test_whole_scheme_must_fit_into_window(self):
        # each route alone takes 3 days, the whole scheme takes 7
        tx = [('S', 'A', 1, '2025-01-01'), ('A', 'D', 1, '2025-01-04'),
              ('S', 'B', 1, '2025-01-02'), ('B', 'D', 1, '2025-01-05'),
              ('S', 'C', 1, '2025-01-05'), ('C', 'D', 1, '2025-01-08')]
        self.assertEqual(find_grouping(tx, 6, 3), [])
        self.assertEqual(len(find_grouping(tx, 7, 3)), 1)

    def test_reports_the_window_with_most_intermediaries(self):
        # a burst of 3 intermediaries in March and a lonely route in October
        tx = [('S', m, 1, '2025-03-01') for m in 'ABC'] + [(m, 'D', 1, '2025-03-03') for m in 'ABC']
        tx += [('S', 'E', 1, '2025-10-01'), ('E', 'D', 1, '2025-10-02')]
        [(source, target, mids, transfers)] = find_grouping(tx, 10, 3)
        self.assertEqual((source, target, mids), ('S', 'D', {'A', 'B', 'C'}))
        self.assertEqual(len(transfers), 6)
