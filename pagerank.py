"""Weighted PageRank"""


def build_weighted_graph(transactions):
    """
    Build a weighted directed graph from a list of transactions.

    transactions: iterable of (source, target, amount, timestamp)

    Returns:
        vertices - set of all accounts
        incoming - dict: v -> {u: w(u, v)}, total amount u sent to v
        out_sum  - dict: u -> sum of w(u, x) over all targets x
    """
    vertices = set()
    incoming = {}
    out_sum = {}
    for source, target, amount, _ in transactions:
        amount = float(amount)
        vertices.add(source)
        vertices.add(target)

        # a transfer to yourself passes rank to nobody, skip it
        if source == target:
            continue

        # parallel transfers u -> v are merged into one edge
        # whose weight is the sum of their amounts
        edges_into_target = incoming.setdefault(target, {})
        edges_into_target[source] = edges_into_target.get(source, 0.0) + amount
        out_sum[source] = out_sum.get(source, 0.0) + amount

    return vertices, incoming, out_sum



def build_personalization(vertices, cycles, schemes):
    """
    Build the personalization vector p(v) from the detected schemes.

    cycles  - output of find_temporal_cycles: list of cycles,
              each cycle is a list of (source, target, amount, date)
    schemes - output of find_grouping:
              list of (source, target, intermediaries, transactions)

    p(v) is proportional to the number of schemes account v takes part in.
    If no schemes were found, p is uniform over all vertices.
    Returns dict: v -> p(v), values sum to 1.
    """
    counts = {}

    for cycle in cycles:
        # a set, so an account is counted once per cycle
        participants = set()
        for source, target, _, _ in cycle:
            participants.add(source)
            participants.add(target)
        for account in participants:
            counts[account] = counts.get(account, 0) + 1

    for source, target, intermediaries, _ in schemes:
        participants = {source, target} | set(intermediaries)
        for account in participants:
            counts[account] = counts.get(account, 0) + 1

    # ignore accounts that are not in the graph (should not happen,
    # but keeps p consistent with the vertex set)
    total = sum(c for v, c in counts.items() if v in vertices)

    if total == 0:
        # nothing suspicious found: fall back to classic PageRank
        return {v: 1.0 / len(vertices) for v in vertices} if vertices else {}

    return {v: counts.get(v, 0) / total for v in vertices}



def pagerank_step(vertices, incoming, out_sum, p, rank, d):
    """
    One iteration of weighted personalized PageRank.

    PR_new(v) = (1 - d) * p(v)
                + d * sum over u -> v of PR(u) * w(u, v) / out_sum(u)
                + d * dangling_mass * p(v)

    dangling_mass is the total rank of accounts with no outgoing
    transfers; it is redistributed according to p, so the ranks
    always sum to 1.
    Returns a new dict: v -> rank.
    """
    # rank that would otherwise get stuck in dangling nodes
    dangling_mass = sum(rank[v] for v in vertices if v not in out_sum)

    new_rank = {}
    for v in vertices:
        # rank flowing into v, proportional to the amounts sent
        flow_in = 0.0
        for u, weight in incoming.get(v, {}).items():
            flow_in += rank[u] * weight / out_sum[u]

        new_rank[v] = (1 - d) * p[v] + d * (flow_in + dangling_mass * p[v])

    return new_rank



def iterate_pagerank(vertices, incoming, out_sum, p):
    """
    Repeat pagerank_step until the ranks stop changing.

    Stops when the L1 distance between two consecutive rank vectors
    is below eps, or after max_iter iterations.
    Returns (rank, number_of_iterations).
    """
    d = 0.85          # damping factor: share of rank passed along transfers
    eps = 1e-8        # convergence threshold for the L1 distance
    max_iter = 200    # safety limit, convergence needs ~120 at most

    if not vertices:
        return {}, 0

    # start from p: any start converges, but this one is already
    # close to the answer when most rank comes from the schemes
    rank = dict(p)

    for iteration in range(1, max_iter + 1):
        new_rank = pagerank_step(vertices, incoming, out_sum, p, rank, d)
        diff = sum(abs(new_rank[v] - rank[v]) for v in vertices)
        rank = new_rank
        if diff < eps:
            return rank, iteration

    return rank, max_iter


def risk_pagerank(transactions, cycles, schemes, top_n=None):
    """
    Rank accounts by laundering risk.

    transactions - list of (source, target, amount, timestamp)
    cycles       - output of find_temporal_cycles
    schemes      - output of find_grouping
    top_n        - how many of the riskiest accounts to return
                   (None = all of them)

    Returns a list of (account, rank), the riskiest first.
    """
    vertices, incoming, out_sum = build_weighted_graph(transactions)
    p = build_personalization(vertices, cycles, schemes)
    rank, _ = iterate_pagerank(vertices, incoming, out_sum, p)

    # ties are broken by account name, so the output is deterministic
    ranking = sorted(rank.items(), key=lambda item: (-item[1], item[0]))

    if top_n is None:
        return ranking
    return ranking[:top_n]


if __name__ == "__main__":
    # All the checking
    test_transactions = [
        ("A", "B", 100.0, "2025-01-01"),
        ("A", "B", 200.0, "2025-01-02"),  # parallel to the previous one
        ("A", "C", 100.0, "2025-01-03"),
        ("B", "C", 50.0, "2025-01-04"),
        ("C", "C", 999.0, "2025-01-05")  # self-transfer
    ]

    vertices, incoming, out_sum = build_weighted_graph(test_transactions)
    assert vertices == {"A", "B", "C"}
    assert incoming["B"] == {"A": 300.0}
    assert incoming["C"] == {"A": 100.0, "B": 50.0}
    assert out_sum == {"A": 400.0, "B": 50.0}
    assert "C" not in out_sum           # C is a dangling node
    # step 2: personalization
    accounts = {"A", "B", "C", "S", "M1", "M2", "D", "X"}
    test_cycles = [
        [("A", "B", 500.0, "d1"), ("B", "C", 500.0, "d2"), ("C", "A", 500.0, "d3")],
    ]
    test_schemes = [
        ("S", "D", {"M1", "M2", "A"}, []),
    ]
    p = build_personalization(accounts, test_cycles, test_schemes)
    # A is in the cycle and in the scheme -> 2, others -> 1, X -> 0
    # total = 3 (cycle) + 5 (scheme) = 8
    assert p["A"] == 2 / 8
    assert p["B"] == p["C"] == p["S"] == p["D"] == p["M1"] == 1 / 8
    assert p["X"] == 0
    assert abs(sum(p.values()) - 1) < 1e-12

    # no schemes at all -> uniform distribution
    p_empty = build_personalization({"A", "B", "C", "D"}, [], [])
    assert all(value == 0.25 for value in p_empty.values())
    assert build_personalization(set(), [], []) == {}

    # step 3: one iteration
    step_transactions = [
        ("A", "B", 300.0, "2025-01-01"),
        ("A", "C", 100.0, "2025-01-02"),
        ("B", "C", 50.0, "2025-01-03"),
    ]
    vertices, incoming, out_sum = build_weighted_graph(step_transactions)
    uniform = {v: 1 / 3 for v in vertices}
    new = pagerank_step(vertices, incoming, out_sum, uniform, uniform, 0.85)

    assert abs(sum(new.values()) - 1) < 1e-12   # rank is conserved

    # all suspicion on A: C's dangling rank goes back to A, not to B or C
    p_only_a = {"A": 1.0, "B": 0.0, "C": 0.0}
    new = pagerank_step(vertices, incoming, out_sum, p_only_a, uniform, 0.85)
    assert abs(new["A"] - (0.15 + 0.85 * 1 / 3)) < 1e-12
    assert abs(sum(new.values()) - 1) < 1e-12
    # step 4: iterate until convergence
    vertices, incoming, out_sum = build_weighted_graph(step_transactions)
    uniform = {v: 1 / 3 for v in vertices}
    rank, iterations = iterate_pagerank(vertices, incoming, out_sum, uniform)

    assert iterations < 200                          # it did converge
    assert abs(sum(rank.values()) - 1) < 1e-9
    assert rank["C"] > rank["B"] > rank["A"]
    # reference values, checked against networkx.pagerank
    assert abs(rank["A"] - 0.190771) < 1e-6
    assert abs(rank["C"] - 0.496840) < 1e-6

    # the result is a fixed point: one more step changes almost nothing
    again = pagerank_step(vertices, incoming, out_sum, uniform, rank, 0.85)
    assert all(abs(again[v] - rank[v]) < 1e-8 for v in vertices)

    # all suspicion on A makes A the riskiest
    p_only_a = {"A": 1.0, "B": 0.0, "C": 0.0}
    rank, _ = iterate_pagerank(vertices, incoming, out_sum, p_only_a)
    assert abs(rank["A"] - 0.418082) < 1e-6

    assert iterate_pagerank(set(), {}, {}, {}) == ({}, 0)


    # step 5: the whole pipeline
    # S splits money through M1, M2, M3 into D; D sends part back to S;
    # N1 -> N2 -> N3 is unrelated noise
    pipeline_transactions = [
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
    from DFS_temporal import find_temporal_cycles
    from grouping import find_grouping

    found_cycles = find_temporal_cycles(pipeline_transactions, 4, 10)
    found_schemes = find_grouping(pipeline_transactions, 5, 3)
    ranking = risk_pagerank(pipeline_transactions, found_cycles, found_schemes)

    assert len(ranking) == 8
    top_accounts = [account for account, _ in ranking[:5]]
    assert set(top_accounts) == {"S", "D", "M1", "M2", "M3"}
    assert top_accounts[0] in {"S", "D"}
    # noise accounts are not part of any scheme and get no rank
    assert all(score == 0 for account, score in ranking if account.startswith("N"))
    assert abs(sum(score for _, score in ranking) - 1) < 1e-9

    assert len(risk_pagerank(pipeline_transactions, found_cycles, found_schemes, 3)) == 3
    assert risk_pagerank([], [], []) == []

