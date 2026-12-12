"""Edmonds-Karp: maximum flow and minimum cut in the transfer graph.

The capacity of an edge u -> v is the total amount of all (parallel)
transfers from u to v. Dates are ignored here: the question is how much
money could go from account s to account t at most, and which transfers
have to be blocked to cut that channel.
"""

from collections import deque

# remaining capacity below this value is treated as zero:
# amounts are floats, so subtraction can leave tiny leftovers
EPS = 1e-9


def build_capacities(transactions):
    """
    Build the capacity of every edge from a list of transactions.

    transactions: iterable of (sender, recipient, amount, date)

    Returns dict: (sender, recipient) -> total amount sent.
    Parallel transfers are summed, self-transfers are skipped.
    """
    graph = {}
    for sender, recipient, amount, _ in transactions:
        if sender == recipient:
            continue
        key = (sender, recipient)
        graph[key] = graph.get(key, 0.0) + float(amount)
    return graph


def build_residual(caps):
    """
    Build the residual network.

    Returns (residual, adj):
        residual - dict (u, v) -> remaining capacity. Every edge also gets
                   a reverse edge with zero capacity, unless the reverse
                   transfer exists on its own: then its capacity is kept.
        adj      - dict u -> set of neighbours in both directions, so BFS
                   can walk along reverse edges too.
    """
    residual = {}
    adj = {}
    for (a, b), c in caps.items():
        residual[(a, b)] = c
        residual.setdefault((b, a), 0)
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    return residual, adj


def bfs(residual, adj, s, t):
    """
    Breadth-first search for the shortest s -> t path with free capacity.

    Returns dict parent: vertex -> the vertex we came from (None for s).
    If t is not in the result, there is no path, and the keys are exactly
    the vertices reachable from s in the residual network.
    """
    q = deque([s])
    parent = {s: None}
    while q:
        v = q.popleft()
        for n in adj.get(v, ()):
            if residual[(v, n)] > EPS and n not in parent:
                parent[n] = v
                q.append(n)
                if n == t:
                    return parent
    return parent


def augment(residual, parent, t):
    """
    Push flow along the path stored in parent (walking back from t).

    The flow is limited by the narrowest edge of the path. Forward edges
    lose that amount, reverse edges gain it.
    Returns the amount of flow that was pushed.
    """
    v = t
    m = float("inf")
    while parent[v] is not None:
        u = parent[v]
        m = min(m, residual[(u, v)])
        v = u

    v = t
    while parent[v] is not None:
        u = parent[v]
        residual[(u, v)] -= m
        residual[(v, u)] += m
        v = u
    return m


def edmonds_karp(caps, s, t):
    """
    Maximum flow from s to t and a minimum cut.

    caps: dict (u, v) -> capacity, see build_capacities
    Returns (max_flow, cut_edges), where cut_edges is a list of
    (u, v, capacity), the biggest first. The capacities of the cut edges
    add up to max_flow. If s or t is not in the graph, or there is no
    path between them, the result is (0, []).
    Raises ValueError if s and t are the same account.
    """
    if s == t:
        raise ValueError("Відправник і отримувач мають бути різними вершинами")

    residual, adj = build_residual(caps)
    if s not in adj or t not in adj:
        return 0, []

    max_flow = 0
    while True:
        parent = bfs(residual, adj, s, t)
        if t not in parent:
            break
        max_flow += augment(residual, parent, t)

    # the last BFS found no path, so parent is exactly the set of vertices
    # reachable from s; the cut is every original edge leaving that set
    cut_edges = [
        (a, b, c) for (a, b), c in caps.items()
        if a in parent and b not in parent
    ]
    cut_edges.sort(key=lambda edge: (-edge[2], edge[0], edge[1]))
    return max_flow, cut_edges


if __name__ == "__main__":
    # example from the presentation: max flow 4, cut s -> b and a -> t
    demo = {("s", "a"): 3, ("s", "b"): 2, ("a", "t"): 2, ("b", "t"): 3}
    demo_flow, demo_cut = edmonds_karp(demo, "s", "t")
    print(demo_flow, demo_cut)
