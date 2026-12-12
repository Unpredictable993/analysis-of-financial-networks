"""Temporal cycles: money that goes around a chain of accounts and comes back.

A temporal cycle is a closed path of transfers in which every next transfer
happens strictly later than the previous one, and the whole cycle fits into
a time window of delta_days days counted from its first transfer.
"""
from scc import filter_by_scc
from transactions_io import parse_timestamp, days_between


def extend_paths(graph, first, max_len, delta_days, cycles):
    """
    Iterative DFS over all paths that start with the transfer `first`.

    A path is extended only by a transfer that happens after the previous one
    and at most delta_days after the first one. A path that returns to the
    start account is saved to `cycles`; other accounts may not repeat.
    """
    start, second, _, start_time = first

    # stack entry: (current account, time of the last transfer,
    #               transfers on the path, accounts on the path)
    stack = [(second, start_time, [first], {start, second})]

    while stack:
        account, last_time, path, visited = stack.pop()
        if len(path) >= max_len:
            continue

        for transfer in graph.get(account, ()):
            target, time = transfer[1], transfer[3]

            if time <= last_time:
                continue
            if days_between(start_time, time) > delta_days:
                continue

            if target == start:
                cycles.append(path + [transfer])
            elif target not in visited:
                stack.append((target, time, path + [transfer], visited | {target}))


def find_temporal_cycles(transactions, k, delta_days):
    """
    Finds all temporal cycles of at most k transfers within delta_days.

    transactions: list of (source, target, amount, timestamp string)
    Every transfer is tried as the first one of a cycle: the usual trick
    "start the search from the smallest vertex" does not work when time
    matters. Because time strictly increases along a cycle, each cycle is
    found exactly once - from its earliest transfer.
    Returns a list of cycles; a cycle is a list of transfers with parsed timestamps.
    """
    if k <= 0 or delta_days < 0:
        return []

    # account -> its outgoing transfers
    graph = {}
    for source, target, amount, timestamp in transactions:
        graph.setdefault(source, []).append((source, target, amount, parse_timestamp(timestamp)))

    cycles = []
    for outgoing in graph.values():
        for first in outgoing:
            if first[0] == first[1]:
                # a transfer to yourself is a cycle of length 1
                cycles.append([first])
            else:
                extend_paths(graph, first, k, delta_days, cycles)
    return cycles


def find_scc_cycles(transactions, scc, k, delta_days):
    """
    Temporal cycles searched only inside strongly connected components.
    Every cycle lies entirely within one SCC, so transfers between
    different components can never be part of a cycle and are dropped.
    """
    cycles = []
    for group in filter_by_scc(transactions, scc):
        cycles.extend(find_temporal_cycles(group, k, delta_days))
    return cycles
