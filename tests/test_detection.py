"""Tests for detection."""
import os
import random
import tempfile
import unittest
import generator
from scc import file_to_graph, kosaraju_scc
from temporal_cycles import find_scc_cycles
from grouping import find_grouping
from pagerank import risk_pagerank
from edmonds_karp import build_capacities, edmonds_karp

def write_csv(text):
    """Writes text to a temporary csv file and returns its path"""
    file = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False, encoding='utf-8')
    file.write(text)
    file.close()
    return file.name

class TestDetectionRate(unittest.TestCase):
    """Generates synthetic data with built-in schemes and checks how many are found"""

    def test_generated_schemes_are_found(self):
        random.seed(2026)
        path = write_csv('')
        try:
            generator.create_transactions_file(transactions_number=3000, path=path)
            cycles_in = [generator.add_cycle_scheme(3, 50000, 10, path=path) for _ in range(5)]
            groups_in = [generator.add_splitting_scheme(3, 100000, 4, path=path) for _ in range(5)]
            channels_in = [generator.add_channel_scheme(3, 90000, 3, path=path) for _ in range(5)]
            vertices, orig, rev, transactions = file_to_graph(path)
        finally:
            os.remove(path)
        scc = kosaraju_scc(vertices, orig, rev)
        cycles = find_scc_cycles(transactions, scc, 15, 50)
        # a generated scheme lasts up to 8 days (1..4 to split, 1..4 to forward),
        # so the window is the default --group-days of 10
        schemes = find_grouping(transactions, 10, 3)
        found_edges = [{(t[0], t[1]) for t in cycle} for cycle in cycles]
        cycles_found = sum((1 for scheme in cycles_in if {(t[0], t[1]) for t in scheme[1:]} in found_edges))
        groups_found = sum((1 for scheme in groups_in if any((s[0] == scheme[1][0] and s[1] == scheme[2][1] for s in schemes))))
        caps = build_capacities(transactions)
        channels_found = 0
        for scheme in channels_in:
            source, target = (scheme[1][0], scheme[-1][1])
            expected = sum((t[2] for t in scheme if t[1] == target))
            flow, _ = edmonds_karp(caps, source, target)
            channels_found += flow >= expected
        print(f'\nЗнайдено: цикли {cycles_found}/5, дроблення {groups_found}/5, канали (потік) {channels_found}/5')
        self.assertEqual((cycles_found, groups_found, channels_found), (5, 5, 5))
        top = {account for account, _ in risk_pagerank(transactions, cycles, schemes, 10)}
        scheme_accounts = {a for scheme in cycles_in + groups_in for t in scheme for a in t[:2]}
        self.assertGreaterEqual(len(top & scheme_accounts), 8)
