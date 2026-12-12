"""Tests for Edmonds_Carp.py.

Run:  python -m unittest test_edmonds_carp -v
(do not run plain "python -m unittest": it would also import test.py,
which is the data generator)
"""

import itertools
import random
import unittest

from Edmonds_Carp import (
    augment,
    bfs,
    build_capacities,
    build_residual,
    edmonds_karp,
)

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


if __name__ == "__main__":
    unittest.main()
