"""All tests of the project.

Run:  python -m unittest -v test_algorithms
  or: python -m unittest        (finds this file automatically)

Sections:
    reading csv, strongly connected components, temporal cycles,
    grouping, Edmonds-Karp, PageRank, detection rate on generated data
"""
import itertools
import os
import random
import tempfile
import unittest

import generator
from scc import file_to_graph, kosaraju_scc, filter_by_scc
from transactions_io import read_transactions
from DFS_temporal import find_temporal_cycles, find_scc_cycles
from grouping import find_grouping
from pagerank import (
    build_weighted_graph,
    build_personalization,
    pagerank_step,
    iterate_pagerank,
    risk_pagerank,
)
from Edmonds_Carp import (
    augment,
    bfs,
    build_capacities,
    build_residual,
    edmonds_karp,
)


def write_csv(text):
    """Writes text to a temporary csv file and returns its path"""
    file = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8")
    file.write(text)
    file.close()
    return file.name


# ============================== reading csv ==============================

class TestReadCsv(unittest.TestCase):
    def tearDown(self):
        if hasattr(self, "path"):
            os.remove(self.path)

    def test_header_is_skipped(self):
        self.path = write_csv("source,target,amount,timestamp\nA,B,10,2025-01-01\n")
        self.assertEqual(read_transactions(self.path), [("A", "B", 10.0, "2025-01-01")])

    def test_no_header_and_empty_lines(self):
        self.path = write_csv("A,B,10,2025-01-01\n\nB,C,5.5,2025-01-02\n")
        self.assertEqual(len(read_transactions(self.path)), 2)

    def test_self_transfer_is_skipped(self):
        self.path = write_csv("A,A,10,2025-01-01\nA,B,1,2025-01-01\n")
        vertices, _, _, transactions = file_to_graph(self.path)
        self.assertEqual(vertices, {"A", "B"})
        self.assertEqual(len(transactions), 1)

    def test_timestamp_with_time(self):
        self.path = write_csv("A,B,10,2025-01-01T10:00:00\nB,A,10,2025-01-01 12:00\n")
        self.assertEqual(len(find_temporal_cycles(read_transactions(self.path), 2, 1)), 1)

    def test_bad_rows_raise(self):
        for text in ("A,B,10\n", "A,B,ten,2025-01-01\n", "A,B,10,yesterday\n"):
            self.path = write_csv(text)
            with self.assertRaises(ValueError):
                read_transactions(self.path)
            os.remove(self.path)
        del self.path


# ============================== strongly connected components ==============================

class TestSCC(unittest.TestCase):
    def test_two_components_and_bridge(self):
        edges = [("A", "B"), ("B", "C"), ("C", "A"), ("C", "D"), ("D", "E"), ("E", "D"), ("E", "F")]
        vertices = {v for e in edges for v in e}
        orig, rev = {}, {}
        for a, b in edges:
            orig.setdefault(a, set()).add(b)
            rev.setdefault(b, set()).add(a)
        scc = kosaraju_scc(vertices, orig, rev)
        self.assertEqual(scc, [{"A", "B", "C"}, {"D", "E"}])

        transactions = [(a, b, 1.0, "2025-01-01") for a, b in edges]
        groups = filter_by_scc(transactions, scc)
        self.assertEqual(len(groups[0]), 3)
        self.assertEqual(len(groups[1]), 2)   # C->D and E->F are not inside a component

    def test_acyclic_graph(self):
        scc = kosaraju_scc({"A", "B", "C"}, {"A": {"B"}, "B": {"C"}}, {"B": {"A"}, "C": {"B"}})
        self.assertEqual(scc, [])


# ============================== temporal cycles ==============================

class TestCycles(unittest.TestCase):
    TRANSACTIONS = [
        ("A", "B", 500.0, "2025-01-01"),
        ("B", "C", 500.0, "2025-01-03"),
        ("C", "A", 500.0, "2025-01-05"),
        ("B", "D", 200.0, "2025-01-02"),
        ("D", "C", 200.0, "2025-01-01"),
    ]

    def test_length_and_window(self):
        self.assertEqual(len(find_temporal_cycles(self.TRANSACTIONS, 3, 4)), 1)
        self.assertEqual(len(find_temporal_cycles(self.TRANSACTIONS, 3, 3)), 0)
        self.assertEqual(len(find_temporal_cycles(self.TRANSACTIONS, 2, 5)), 0)

    def test_time_must_increase(self):
        same_day = [("A", "B", 1.0, "2025-01-01"), ("B", "A", 1.0, "2025-01-01")]
        self.assertEqual(find_temporal_cycles(same_day, 2, 5), [])

    def test_scc_version_gives_same_cycles(self):
        random.seed(7)
        accounts = [f"a{i}" for i in range(30)]
        transactions = [
            (*random.sample(accounts, 2), 1.0, f"2025-01-{random.randint(1, 28):02d}")
            for _ in range(300)
        ]
        vertices = {v for t in transactions for v in t[:2]}
        orig, rev = {}, {}
        for a, b, _, _ in transactions:
            orig.setdefault(a, set()).add(b)
            rev.setdefault(b, set()).add(a)
        scc = kosaraju_scc(vertices, orig, rev)

        def key(cycles):
            return sorted(tuple(cycle) for cycle in cycles)

        self.assertEqual(key(find_scc_cycles(transactions, scc, 4, 10)),
                         key(find_temporal_cycles(transactions, 4, 10)))


class TestCyclesEdgeCases(unittest.TestCase):
    """Cases that used to live in the __main__ block of DFS_temporal.py"""
    TRANSACTIONS = TestCycles.TRANSACTIONS

    def test_cases(self):
        tx = self.TRANSACTIONS
        self.assertEqual(len(find_temporal_cycles(tx, 3, 5)), 1)
        self.assertEqual(len(find_temporal_cycles(tx, 10, 10)), 1)
        self.assertEqual(len(find_temporal_cycles(tx[::-1], 3, 5)), 1)
        self.assertEqual(find_temporal_cycles([], 3, 5), [])

    def test_self_loop(self):
        self.assertEqual(len(find_temporal_cycles([("A", "A", 500.0, "2025-01-01")], 1, 0)), 1)
        two = [("A", "A", 500.0, "2025-01-01"), ("A", "B", 500.0, "2025-01-02"),
               ("B", "A", 500.0, "2025-01-03")]
        self.assertEqual(len(find_temporal_cycles(two, 3, 5)), 2)

    def test_same_date_is_not_a_cycle(self):
        same = [("A", "B", 500.0, "2025-01-01"), ("B", "C", 500.0, "2025-01-01"),
                ("C", "A", 500.0, "2025-01-01")]
        self.assertEqual(find_temporal_cycles(same, 3, 5), [])

    def test_bad_parameters(self):
        tx = self.TRANSACTIONS
        self.assertEqual(find_temporal_cycles(tx, 0, 5), [])
        self.assertEqual(find_temporal_cycles(tx, -1, 5), [])
        self.assertEqual(find_temporal_cycles(tx, 3, -1), [])


# ============================== grouping ==============================

class TestGrouping(unittest.TestCase):
    TRANSACTIONS = [
        ("S", "A", 25000.0, "2025-01-01"),
        ("S", "B", 25000.0, "2025-01-02"),
        ("S", "C", 25000.0, "2025-01-03"),
        ("A", "D", 25000.0, "2025-01-04"),
        ("B", "D", 25000.0, "2025-01-05"),
        ("C", "D", 25000.0, "2025-01-06"),
        ("X", "Y", 10000.0, "2025-01-01"),
        ("Y", "Z", 10000.0, "2025-01-10"),
    ]

    def test_scheme_found(self):
        schemes = find_grouping(self.TRANSACTIONS, 5, 3)
        self.assertEqual(len(schemes), 1)
        source, target, mids, transactions = schemes[0]
        self.assertEqual((source, target, mids), ("S", "D", {"A", "B", "C"}))
        self.assertEqual(len(transactions), 6)

    def test_too_few_intermediaries(self):
        self.assertEqual(find_grouping(self.TRANSACTIONS, 5, 4), [])

    def test_time_window(self):
        # every middle account forwards the money 3 days later
        self.assertEqual(find_grouping(self.TRANSACTIONS, 2, 3), [])

    def test_order_in_time(self):
        reversed_time = [("S", m, 1.0, "2025-01-05") for m in "ABC"] + \
                        [(m, "D", 1.0, "2025-01-01") for m in "ABC"]
        self.assertEqual(find_grouping(reversed_time, 10, 3), [])


# ============================== Edmonds-Karp ==============================

# example from the presentation (slide on Edmonds-Karp)
SLIDE = {("s", "a"): 3, ("s", "b"): 2, ("a", "t"): 2, ("b", "t"): 3}


def reachable_from(caps, s):
    """Vertices reachable from s along edges of caps (plain DFS)."""
    seen = {s}
    stack = [s]
    while stack:
        u = stack.pop()
        for (a, b) in caps:
            if a == u and b not in seen:
                seen.add(b)
                stack.append(b)
    return seen


def brute_force_min_cut(caps, s, t):
    """Smallest cut capacity, checked over all vertex subsets."""
    others = sorted({v for edge in caps for v in edge} - {s, t})
    best = float("inf")
    for size in range(len(others) + 1):
        for subset in itertools.combinations(others, size):
            side = {s, *subset}
            value = sum(
                c for (u, v), c in caps.items() if u in side and v not in side
            )
            best = min(best, value)
    return best


class TestBuildCapacities(unittest.TestCase):
    def test_parallel_transfers_are_summed(self):
        tx = [("A", "B", 5.0, "2024-01-01"), ("A", "B", 7.0, "2024-01-02")]
        self.assertEqual(build_capacities(tx), {("A", "B"): 12.0})

    def test_opposite_directions_are_different_edges(self):
        tx = [("A", "B", 5.0, "d"), ("B", "A", 3.0, "d"), ("B", "C", 4.0, "d")]
        self.assertEqual(
            build_capacities(tx),
            {("A", "B"): 5.0, ("B", "A"): 3.0, ("B", "C"): 4.0},
        )

    def test_self_transfers_are_skipped(self):
        self.assertEqual(build_capacities([("A", "A", 9.0, "d")]), {})

    def test_empty(self):
        self.assertEqual(build_capacities([]), {})


class TestBuildResidual(unittest.TestCase):
    def test_reverse_edges_added_with_zero(self):
        residual, adj = build_residual({("A", "B"): 12.0, ("B", "C"): 4.0})
        self.assertEqual(
            residual,
            {("A", "B"): 12.0, ("B", "A"): 0, ("B", "C"): 4.0, ("C", "B"): 0},
        )
        self.assertEqual(adj, {"A": {"B"}, "B": {"A", "C"}, "C": {"B"}})

    def test_real_reverse_edge_is_not_overwritten(self):
        caps = {("A", "B"): 12.0, ("B", "A"): 3.0}
        residual, _ = build_residual(caps)
        self.assertEqual(residual[("A", "B")], 12.0)
        self.assertEqual(residual[("B", "A")], 3.0)

    def test_real_reverse_edge_in_any_order(self):
        caps = {("B", "A"): 3.0, ("A", "B"): 12.0}
        residual, _ = build_residual(caps)
        self.assertEqual(residual[("A", "B")], 12.0)
        self.assertEqual(residual[("B", "A")], 3.0)


class TestBfs(unittest.TestCase):
    def test_finds_shortest_path(self):
        residual, adj = build_residual(
            {("A", "B"): 12.0, ("B", "C"): 4.0, ("A", "C"): 1.0}
        )
        parent = bfs(residual, adj, "A", "C")
        # BFS stops as soon as C is found, so only the route to C is certain:
        # the direct edge A -> C (1 step) beats A -> B -> C (2 steps)
        self.assertEqual(parent["C"], "A")
        self.assertIsNone(parent["A"])

    def test_path_through_middle(self):
        residual, adj = build_residual({("A", "B"): 12.0, ("B", "C"): 4.0})
        self.assertEqual(
            bfs(residual, adj, "A", "C"), {"A": None, "B": "A", "C": "B"}
        )

    def test_edge_with_zero_residual_is_not_used(self):
        residual, adj = build_residual({("A", "B"): 12.0, ("B", "C"): 4.0})
        self.assertEqual(bfs(residual, adj, "C", "A"), {"C": None})

    def test_no_path_returns_reachable_set(self):
        residual, adj = build_residual({("s", "a"): 1, ("b", "t"): 1})
        parent = bfs(residual, adj, "s", "t")
        self.assertNotIn("t", parent)
        self.assertEqual(set(parent), {"s", "a"})


class TestAugment(unittest.TestCase):
    def test_pushes_bottleneck_and_updates_both_directions(self):
        residual = {("A", "B"): 12.0, ("B", "A"): 3.0,
                    ("B", "C"): 4.0, ("C", "B"): 0}
        parent = {"A": None, "B": "A", "C": "B"}
        self.assertEqual(augment(residual, parent, "C"), 4.0)
        self.assertEqual(
            residual,
            {("A", "B"): 8.0, ("B", "A"): 7.0,
             ("B", "C"): 0.0, ("C", "B"): 4.0},
        )


class TestEdmondsKarp(unittest.TestCase):
    def test_slide_example(self):
        flow, cut = edmonds_karp(SLIDE, "s", "t")
        self.assertEqual(flow, 4)
        self.assertEqual({(u, v) for u, v, _ in cut}, {("s", "b"), ("a", "t")})
        self.assertEqual(sum(c for _, _, c in cut), flow)

    def test_no_path(self):
        self.assertEqual(
            edmonds_karp({("s", "a"): 5, ("b", "t"): 5}, "s", "t"), (0, [])
        )

    def test_direction_matters(self):
        self.assertEqual(edmonds_karp({("t", "s"): 5}, "s", "t"), (0, []))

    def test_unknown_vertices(self):
        self.assertEqual(edmonds_karp(SLIDE, "nobody", "t"), (0, []))
        self.assertEqual(edmonds_karp(SLIDE, "s", "nobody"), (0, []))
        self.assertEqual(edmonds_karp({}, "s", "t"), (0, []))

    def test_same_source_and_sink(self):
        with self.assertRaises(ValueError):
            edmonds_karp(SLIDE, "s", "s")

    def test_parallel_transfers_from_transactions(self):
        tx = [("s", "a", 5, "d"), ("s", "a", 7, "d"), ("a", "t", 10, "d")]
        flow, cut = edmonds_karp(build_capacities(tx), "s", "t")
        self.assertEqual(flow, 10)
        self.assertEqual(cut, [("a", "t", 10.0)])

    def test_cut_is_sorted_biggest_first(self):
        _, cut = edmonds_karp(
            {("s", "a"): 1, ("s", "b"): 5, ("a", "t"): 9, ("b", "t"): 9},
            "s", "t",
        )
        capacities = [c for _, _, c in cut]
        self.assertEqual(capacities, sorted(capacities, reverse=True))

    def test_float_amounts(self):
        caps = {("s", "a"): 0.1, ("s", "b"): 0.2, ("a", "t"): 0.5, ("b", "t"): 0.5}
        flow, cut = edmonds_karp(caps, "s", "t")
        self.assertAlmostEqual(flow, 0.3)
        self.assertAlmostEqual(sum(c for _, _, c in cut), flow)

    def test_channel_like_generator(self):
        """3 chains A -> p1 -> p2 -> p3 -> B with a 5% fee on every hop."""
        caps = {}
        for i in range(3):
            chain = ["A", f"p{i}1", f"p{i}2", f"p{i}3", "B"]
            money = 30000
            for u, v in zip(chain, chain[1:]):
                caps[(u, v)] = money
                money = int(money * 0.95)
        flow, cut = edmonds_karp(caps, "A", "B")
        self.assertEqual(flow, 3 * 25721)
        self.assertEqual(
            {(u, v) for u, v, _ in cut},
            {(f"p{i}3", "B") for i in range(3)},
        )

    def test_does_not_change_input(self):
        caps = dict(SLIDE)
        edmonds_karp(caps, "s", "t")
        self.assertEqual(caps, SLIDE)

    def test_random_graphs_against_brute_force(self):
        rng = random.Random(42)
        vertices = list(range(6))
        for _ in range(300):
            caps = {
                (u, v): rng.randint(1, 10)
                for u in vertices for v in vertices
                if u != v and rng.random() < 0.4
            }
            flow, cut = edmonds_karp(caps, 0, 5)

            self.assertEqual(flow, brute_force_min_cut(caps, 0, 5), caps)
            self.assertEqual(sum(c for _, _, c in cut), flow, caps)

            # removing the cut edges really disconnects s from t
            rest = {e: c for e, c in caps.items()
                    if e not in {(u, v) for u, v, _ in cut}}
            self.assertNotIn(5, reachable_from(rest, 0), caps)


# ============================== PageRank ==============================

class TestPageRank(unittest.TestCase):
    """Cases that used to live in the __main__ block of pagerank.py"""
    STEP = [
        ("A", "B", 300.0, "2025-01-01"),
        ("A", "C", 100.0, "2025-01-02"),
        ("B", "C", 50.0, "2025-01-03"),
    ]

    def test_build_weighted_graph(self):
        tx = [
            ("A", "B", 100.0, "2025-01-01"),
            ("A", "B", 200.0, "2025-01-02"),  # parallel to the previous one
            ("A", "C", 100.0, "2025-01-03"),
            ("B", "C", 50.0, "2025-01-04"),
            ("C", "C", 999.0, "2025-01-05"),  # self-transfer
        ]
        vertices, incoming, out_sum = build_weighted_graph(tx)
        self.assertEqual(vertices, {"A", "B", "C"})
        self.assertEqual(incoming["B"], {"A": 300.0})
        self.assertEqual(incoming["C"], {"A": 100.0, "B": 50.0})
        self.assertEqual(out_sum, {"A": 400.0, "B": 50.0})  # C is a dangling node

    def test_personalization(self):
        accounts = {"A", "B", "C", "S", "M1", "M2", "D", "X"}
        cycles = [[("A", "B", 500.0, "d1"), ("B", "C", 500.0, "d2"), ("C", "A", 500.0, "d3")]]
        schemes = [("S", "D", {"M1", "M2", "A"}, [])]
        p = build_personalization(accounts, cycles, schemes)
        # A is in the cycle and in the scheme -> 2, others -> 1, X -> 0; total = 8
        self.assertEqual(p["A"], 2 / 8)
        for v in ("B", "C", "S", "D", "M1"):
            self.assertEqual(p[v], 1 / 8)
        self.assertEqual(p["X"], 0)
        self.assertAlmostEqual(sum(p.values()), 1, places=12)

    def test_personalization_without_schemes_is_uniform(self):
        p = build_personalization({"A", "B", "C", "D"}, [], [])
        self.assertTrue(all(value == 0.25 for value in p.values()))
        self.assertEqual(build_personalization(set(), [], []), {})

    def test_one_step(self):
        vertices, incoming, out_sum = build_weighted_graph(self.STEP)
        uniform = {v: 1 / 3 for v in vertices}
        new = pagerank_step(vertices, incoming, out_sum, uniform, uniform, 0.85)
        self.assertAlmostEqual(sum(new.values()), 1, places=12)  # rank is conserved

        # all suspicion on A: C's dangling rank goes back to A, not to B or C
        p_only_a = {"A": 1.0, "B": 0.0, "C": 0.0}
        new = pagerank_step(vertices, incoming, out_sum, p_only_a, uniform, 0.85)
        self.assertAlmostEqual(new["A"], 0.15 + 0.85 / 3, places=12)
        self.assertAlmostEqual(sum(new.values()), 1, places=12)

    def test_convergence(self):
        vertices, incoming, out_sum = build_weighted_graph(self.STEP)
        uniform = {v: 1 / 3 for v in vertices}
        rank, iterations = iterate_pagerank(vertices, incoming, out_sum, uniform)
        self.assertLess(iterations, 200)
        self.assertAlmostEqual(sum(rank.values()), 1, places=9)
        self.assertGreater(rank["C"], rank["B"])
        self.assertGreater(rank["B"], rank["A"])
        # reference values, checked against networkx.pagerank
        self.assertAlmostEqual(rank["A"], 0.190771, places=6)
        self.assertAlmostEqual(rank["C"], 0.496840, places=6)

        # the result is a fixed point: one more step changes almost nothing
        again = pagerank_step(vertices, incoming, out_sum, uniform, rank, 0.85)
        self.assertTrue(all(abs(again[v] - rank[v]) < 1e-8 for v in vertices))

        # all suspicion on A makes A the riskiest
        rank, _ = iterate_pagerank(vertices, incoming, out_sum, {"A": 1.0, "B": 0.0, "C": 0.0})
        self.assertAlmostEqual(rank["A"], 0.418082, places=6)
        self.assertEqual(iterate_pagerank(set(), {}, {}, {}), ({}, 0))

    def test_whole_pipeline(self):
        # S splits money through M1, M2, M3 into D; D sends part back to S;
        # N1 -> N2 -> N3 is unrelated noise
        tx = [
            ("S", "M1", 1000.0, "2025-01-01"),
            ("S", "M2", 1000.0, "2025-01-01"),
            ("S", "M3", 1000.0, "2025-01-02"),
            ("M1", "D", 1000.0, "2025-01-03"),
            ("M2", "D", 1000.0, "2025-01-03"),
            ("M3", "D", 1000.0, "2025-01-04"),
            ("D", "S", 500.0, "2025-01-05"),
            ("N1", "N2", 5000.0, "2025-01-01"),
            ("N2", "N3", 5000.0, "2025-01-02"),
        ]
        cycles = find_temporal_cycles(tx, 4, 10)
        schemes = find_grouping(tx, 5, 3)
        ranking = risk_pagerank(tx, cycles, schemes)

        self.assertEqual(len(ranking), 8)
        top = [account for account, _ in ranking[:5]]
        self.assertEqual(set(top), {"S", "D", "M1", "M2", "M3"})
        self.assertIn(top[0], {"S", "D"})
        # noise accounts are not part of any scheme and get no rank
        self.assertTrue(all(score == 0 for account, score in ranking if account.startswith("N")))
        self.assertAlmostEqual(sum(score for _, score in ranking), 1, places=9)

        self.assertEqual(len(risk_pagerank(tx, cycles, schemes, 3)), 3)
        self.assertEqual(risk_pagerank([], [], []), [])


# ============================== detection rate ==============================

class TestDetectionRate(unittest.TestCase):
    """Generates synthetic data with built-in schemes and checks how many are found"""

    def test_generated_schemes_are_found(self):
        random.seed(2026)
        path = write_csv("")
        try:
            generator.create_transactions_file(transacions_number=3000, path=path)
            cycles_in = [generator.add_specail_transacions1(3, 50000, 10, path=path) for _ in range(5)]
            groups_in = [generator.add_specail_transacions2(3, 100000, 4, path=path) for _ in range(5)]
            channels_in = [generator.add_specail_transacions3(3, 90000, 3, path=path) for _ in range(5)]

            vertices, orig, rev, transactions = file_to_graph(path)
        finally:
            os.remove(path)

        scc = kosaraju_scc(vertices, orig, rev)
        cycles = find_scc_cycles(transactions, scc, 15, 50)
        schemes = find_grouping(transactions, 5, 3)

        found_edges = [{(t[0], t[1]) for t in cycle} for cycle in cycles]
        cycles_found = sum(1 for scheme in cycles_in
                           if {(t[0], t[1]) for t in scheme[1:]} in found_edges)
        groups_found = sum(1 for scheme in groups_in
                           if any(s[0] == scheme[1][0] and s[1] == scheme[2][1] for s in schemes))

        caps = build_capacities(transactions)
        channels_found = 0
        for scheme in channels_in:
            source, target = scheme[1][0], scheme[-1][1]
            expected = sum(t[2] for t in scheme if t[1] == target)
            flow, _ = edmonds_karp(caps, source, target)
            channels_found += flow >= expected

        print(f"\nЗнайдено: цикли {cycles_found}/5, дроблення {groups_found}/5, "
              f"канали (потік) {channels_found}/5")
        self.assertEqual((cycles_found, groups_found, channels_found), (5, 5, 5))

        top = {account for account, _ in risk_pagerank(transactions, cycles, schemes, 10)}
        scheme_accounts = {a for scheme in cycles_in + groups_in for t in scheme for a in t[:2]}
        self.assertGreaterEqual(len(top & scheme_accounts), 8)


if __name__ == "__main__":
    unittest.main()
