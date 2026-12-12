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
