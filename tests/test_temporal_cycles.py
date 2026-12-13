"""Tests for temporal_cycles."""
import random
import unittest
from scc import kosaraju_scc
from temporal_cycles import find_temporal_cycles, find_scc_cycles

class TestCycles(unittest.TestCase):
    TRANSACTIONS = [('A', 'B', 500.0, '2025-01-01'), ('B', 'C', 500.0, '2025-01-03'), ('C', 'A', 500.0, '2025-01-05'), ('B', 'D', 200.0, '2025-01-02'), ('D', 'C', 200.0, '2025-01-01')]

    def test_length_and_window(self):
        self.assertEqual(len(find_temporal_cycles(self.TRANSACTIONS, 3, 4)), 1)
        self.assertEqual(len(find_temporal_cycles(self.TRANSACTIONS, 3, 3)), 0)
        self.assertEqual(len(find_temporal_cycles(self.TRANSACTIONS, 2, 5)), 0)

    def test_time_must_increase(self):
        same_day = [('A', 'B', 1.0, '2025-01-01'), ('B', 'A', 1.0, '2025-01-01')]
        self.assertEqual(find_temporal_cycles(same_day, 2, 5), [])

    def test_scc_version_gives_same_cycles(self):
        random.seed(7)
        accounts = [f'a{i}' for i in range(30)]
        transactions = [(*random.sample(accounts, 2), 1.0, f'2025-01-{random.randint(1, 28):02d}') for _ in range(300)]
        vertices = {v for t in transactions for v in t[:2]}
        orig, rev = ({}, {})
        for a, b, _, _ in transactions:
            orig.setdefault(a, set()).add(b)
            rev.setdefault(b, set()).add(a)
        scc = kosaraju_scc(vertices, orig, rev)

        def key(cycles):
            return sorted((tuple(cycle) for cycle in cycles))
        self.assertEqual(key(find_scc_cycles(transactions, scc, 4, 10)), key(find_temporal_cycles(transactions, 4, 10)))

class TestCyclesEdgeCases(unittest.TestCase):
    """Edge cases of find_temporal_cycles"""
    TRANSACTIONS = TestCycles.TRANSACTIONS

    def test_cases(self):
        tx = self.TRANSACTIONS
        self.assertEqual(len(find_temporal_cycles(tx, 3, 5)), 1)
        self.assertEqual(len(find_temporal_cycles(tx, 10, 10)), 1)
        self.assertEqual(len(find_temporal_cycles(tx[::-1], 3, 5)), 1)
        self.assertEqual(find_temporal_cycles([], 3, 5), [])

    def test_self_loop(self):
        self.assertEqual(len(find_temporal_cycles([('A', 'A', 500.0, '2025-01-01')], 1, 0)), 1)
        two = [('A', 'A', 500.0, '2025-01-01'), ('A', 'B', 500.0, '2025-01-02'), ('B', 'A', 500.0, '2025-01-03')]
        self.assertEqual(len(find_temporal_cycles(two, 3, 5)), 2)

    def test_same_date_is_not_a_cycle(self):
        same = [('A', 'B', 500.0, '2025-01-01'), ('B', 'C', 500.0, '2025-01-01'), ('C', 'A', 500.0, '2025-01-01')]
        self.assertEqual(find_temporal_cycles(same, 3, 5), [])

    def test_bad_parameters(self):
        tx = self.TRANSACTIONS
        self.assertEqual(find_temporal_cycles(tx, 0, 5), [])
        self.assertEqual(find_temporal_cycles(tx, -1, 5), [])
        self.assertEqual(find_temporal_cycles(tx, 3, -1), [])

    def test_fractional_day_boundary(self):
        tx = [('A', 'B', 1, '2025-01-01T10:00'), ('B', 'A', 1, '2025-01-02T10:01')]
        self.assertEqual(find_temporal_cycles(tx, 2, 1), [])
        self.assertEqual(len(find_temporal_cycles(tx, 2, 2)), 1)

    def test_parallel_transfers(self):
        tx = [('A', 'B', 1, '2025-01-01'), ('A', 'B', 2, '2025-01-02'), ('B', 'A', 3, '2025-01-03')]
        self.assertEqual(len(find_temporal_cycles(tx, 2, 3)), 2)
