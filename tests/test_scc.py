"""Tests for scc."""
import unittest
from scc import kosaraju_scc, filter_by_scc

class TestSCC(unittest.TestCase):

    def test_two_components_and_bridge(self):
        edges = [('A', 'B'), ('B', 'C'), ('C', 'A'), ('C', 'D'), ('D', 'E'), ('E', 'D'), ('E', 'F')]
        vertices = {v for e in edges for v in e}
        orig, rev = ({}, {})
        for a, b in edges:
            orig.setdefault(a, set()).add(b)
            rev.setdefault(b, set()).add(a)
        scc = kosaraju_scc(vertices, orig, rev)
        self.assertEqual(scc, [{'A', 'B', 'C'}, {'D', 'E'}])
        transactions = [(a, b, 1.0, '2025-01-01') for a, b in edges]
        groups = filter_by_scc(transactions, scc)
        self.assertEqual(len(groups[0]), 3)
        self.assertEqual(len(groups[1]), 2)

    def test_acyclic_graph(self):
        scc = kosaraju_scc({'A', 'B', 'C'}, {'A': {'B'}, 'B': {'C'}}, {'B': {'A'}, 'C': {'B'}})
        self.assertEqual(scc, [])
