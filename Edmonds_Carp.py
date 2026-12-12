"""Edmonds - Carp"""

from collections import deque

from scc import file_to_graph


def build_capacities(transactions):
    """Creates a weighted graph with sender,recepient and amount of money between them"""

    graph = {}
    for sender, recipient, amount, _ in transactions:
        graph[(sender, recipient)] = graph.get((sender, recipient), 0) + amount

    return graph


def build_residual(caps):
    """Creates dict with residuals between vertices and graph adjacency dict"""
    d = caps
    residual = {}
    adj = {}
    for (a, b), c in d.items():
        if (b, a) not in d:
            residual.setdefault((b, a), 0)
        residual.setdefault((a, b), c)
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    return residual, adj


def bfs(residual, adj, s, t):
    """BFS algorythm to find route from s to t"""
    q = deque([s])
    parent = {s:None}
    while q:
        v = q.popleft()
        for n in adj.get(v,()):
            if residual[(v, n)] > 0 and n not in parent:
                parent[n] = v
                q.append(n)
                if n == t:
                    return parent
    return parent


def augment(residual, parent, t):
    """Finds the narrowest route"""
    v = t
    m = float('inf')
    while parent[v] is not None:
        u = parent[v]
        m = min(m,residual[(u,v)])
        v = u
    v = t
    while parent[v] is not None:
        u = parent[v]
        residual[(u, v)] -= m
        residual[(v, u)] += m
        v = u
    return m

def edmonds_karp(caps, s, t):
    if s == t:
        raise ValueError("Відправник і отримувач мають бути різними вершинами")
    residual, adj = build_residual(caps)
    if s not in adj or t not in adj:
        return 0, []
    max_flow = 0
    while True:
        parent = bfs(residual, adj, s,t)
        if t not in parent:
            break
        max_flow += augment(residual,parent,t)
    cut_edges = []
    for (a,b),c in caps.items():
        if a in parent and b not in parent:
            cut_edges.append((a,b,c))

    return max_flow, cut_edges


# if __name__ == "__main__":
#     vertices, orig, rev, transactions = file_to_graph("Transactions.csv")
#     caps = build_capacities(transactions)
#     print(len(caps))
