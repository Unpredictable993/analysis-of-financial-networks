"""Tests for pagerank."""
import unittest
from temporal_cycles import find_temporal_cycles
from grouping import find_grouping
from pagerank import build_weighted_graph, build_personalization, pagerank_step, iterate_pagerank, risk_pagerank

class TestPageRank(unittest.TestCase):
    """Weighted personalized PageRank"""
    STEP = [('A', 'B', 300.0, '2025-01-01'), ('A', 'C', 100.0, '2025-01-02'), ('B', 'C', 50.0, '2025-01-03')]

    def test_build_weighted_graph(self):
        tx = [('A', 'B', 100.0, '2025-01-01'), ('A', 'B', 200.0, '2025-01-02'), ('A', 'C', 100.0, '2025-01-03'), ('B', 'C', 50.0, '2025-01-04'), ('C', 'C', 999.0, '2025-01-05')]
        vertices, incoming, out_sum = build_weighted_graph(tx)
        self.assertEqual(vertices, {'A', 'B', 'C'})
        self.assertEqual(incoming['B'], {'A': 300.0})
        self.assertEqual(incoming['C'], {'A': 100.0, 'B': 50.0})
        self.assertEqual(out_sum, {'A': 400.0, 'B': 50.0})

    def test_personalization(self):
        accounts = {'A', 'B', 'C', 'S', 'M1', 'M2', 'D', 'X'}
        cycles = [[('A', 'B', 500.0, 'd1'), ('B', 'C', 500.0, 'd2'), ('C', 'A', 500.0, 'd3')]]
        schemes = [('S', 'D', {'M1', 'M2', 'A'}, [])]
        p = build_personalization(accounts, cycles, schemes)
        self.assertEqual(p['A'], 2 / 8)
        for v in ('B', 'C', 'S', 'D', 'M1'):
            self.assertEqual(p[v], 1 / 8)
        self.assertEqual(p['X'], 0)
        self.assertAlmostEqual(sum(p.values()), 1, places=12)

    def test_personalization_without_schemes_is_uniform(self):
        p = build_personalization({'A', 'B', 'C', 'D'}, [], [])
        self.assertTrue(all((value == 0.25 for value in p.values())))
        self.assertEqual(build_personalization(set(), [], []), {})

    def test_one_step(self):
        vertices, incoming, out_sum = build_weighted_graph(self.STEP)
        uniform = {v: 1 / 3 for v in vertices}
        new = pagerank_step(vertices, incoming, out_sum, uniform, uniform, 0.85)
        self.assertAlmostEqual(sum(new.values()), 1, places=12)
        p_only_a = {'A': 1.0, 'B': 0.0, 'C': 0.0}
        new = pagerank_step(vertices, incoming, out_sum, p_only_a, uniform, 0.85)
        self.assertAlmostEqual(new['A'], 0.15 + 0.85 / 3, places=12)
        self.assertAlmostEqual(sum(new.values()), 1, places=12)

    def test_convergence(self):
        vertices, incoming, out_sum = build_weighted_graph(self.STEP)
        uniform = {v: 1 / 3 for v in vertices}
        rank, iterations = iterate_pagerank(vertices, incoming, out_sum, uniform)
        self.assertLess(iterations, 200)
        self.assertAlmostEqual(sum(rank.values()), 1, places=9)
        self.assertGreater(rank['C'], rank['B'])
        self.assertGreater(rank['B'], rank['A'])
        self.assertAlmostEqual(rank['A'], 0.190771, places=6)
        self.assertAlmostEqual(rank['C'], 0.49684, places=6)
        again = pagerank_step(vertices, incoming, out_sum, uniform, rank, 0.85)
        self.assertTrue(all((abs(again[v] - rank[v]) < 1e-08 for v in vertices)))
        rank, _ = iterate_pagerank(vertices, incoming, out_sum, {'A': 1.0, 'B': 0.0, 'C': 0.0})
        self.assertAlmostEqual(rank['A'], 0.418082, places=6)
        self.assertEqual(iterate_pagerank(set(), {}, {}, {}), ({}, 0))

    def test_whole_pipeline(self):
        tx = [('S', 'M1', 1000.0, '2025-01-01'), ('S', 'M2', 1000.0, '2025-01-01'), ('S', 'M3', 1000.0, '2025-01-02'), ('M1', 'D', 1000.0, '2025-01-03'), ('M2', 'D', 1000.0, '2025-01-03'), ('M3', 'D', 1000.0, '2025-01-04'), ('D', 'S', 500.0, '2025-01-05'), ('N1', 'N2', 5000.0, '2025-01-01'), ('N2', 'N3', 5000.0, '2025-01-02')]
        cycles = find_temporal_cycles(tx, 4, 10)
        schemes = find_grouping(tx, 5, 3)
        ranking = risk_pagerank(tx, cycles, schemes)
        self.assertEqual(len(ranking), 8)
        top = [account for account, _ in ranking[:5]]
        self.assertEqual(set(top), {'S', 'D', 'M1', 'M2', 'M3'})
        self.assertIn(top[0], {'S', 'D'})
        self.assertTrue(all((score == 0 for account, score in ranking if account.startswith('N'))))
        self.assertAlmostEqual(sum((score for _, score in ranking)), 1, places=9)
        self.assertEqual(len(risk_pagerank(tx, cycles, schemes, 3)), 3)
        self.assertEqual(risk_pagerank([], [], []), [])
