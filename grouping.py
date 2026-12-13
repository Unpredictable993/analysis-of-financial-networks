"""Splitting schemes (structuring).

A large amount is split between several intermediaries, and each of them
forwards its part to the same final account:

    source -> {at least M intermediaries} -> target

The whole scheme must fit into delta_days: from the first transfer
source -> middle to the last transfer middle -> target.
"""
from transactions_io import parse_timestamp, days_between


def best_window(by_middle, delta_days):
    """
    The largest set of routes that fits into one window of delta_days days.

    by_middle: {middle: [(first transfer, second transfer), ...]}
    A window starts at some first transfer t0 and holds every route whose
    first transfer is not earlier than t0 and whose second transfer is at
    most delta_days after t0. The window with the most different
    intermediaries wins (the earliest one on a tie).
    Returns the list of (first, second) pairs in that window.
    """
    pairs = sorted((pair for pairs in by_middle.values() for pair in pairs),
                   key=lambda pair: pair[0][3])

    best, best_count = [], 0
    for i, (start, _) in enumerate(pairs):
        t0 = start[3]
        inside = [pair for pair in pairs[i:] if days_between(t0, pair[1][3]) <= delta_days]
        count = len({first[1] for first, _ in inside})
        if count > best_count:
            best, best_count = inside, count
    return best


def find_grouping(transactions, delta_days, m):
    """
    Finds all schemes source -> {at least m intermediaries} -> target.

    A route source -> middle -> target counts only if the second transfer
    happens after the first one. At least m different intermediaries must
    fit into one time window of delta_days (see best_window); routes spread
    over a longer period are not one scheme.

    transactions: list of (source, target, amount, timestamp string)
    Returns a list of (source, target, intermediaries, scheme_transactions),
    where intermediaries is a set of accounts and scheme_transactions lists
    the transfers that form the scheme (first, second, first, second, ...).
    For every (source, target) pair the window with the most intermediaries
    is reported.
    """
    # account -> transfers it received
    incoming = {}
    for source, target, amount, timestamp in transactions:
        incoming.setdefault(target, []).append((source, target, amount, parse_timestamp(timestamp)))

    schemes = []
    for target, into_target in incoming.items():
        # source -> {middle: [(first transfer, second transfer), ...]}
        routes = {}

        for second in into_target:
            middle, second_time = second[0], second[3]

            for first in incoming.get(middle, []):
                source, first_time = first[0], first[3]

                if source in (middle, target):
                    continue
                if first_time >= second_time:
                    continue
                if days_between(first_time, second_time) > delta_days:
                    continue

                routes.setdefault(source, {}).setdefault(middle, []).append((first, second))

        for source, by_middle in routes.items():
            if len(by_middle) < m:
                continue

            window = best_window(by_middle, delta_days)
            middles = {first[1] for first, _ in window}
            if len(middles) < m:
                continue

            scheme_transactions = [transfer for pair in window for transfer in pair]
            schemes.append((source, target, middles, scheme_transactions))

    return schemes


if __name__ == "__main__":
    demo = [
        ("S", "A", 25000.0, "2025-01-01"),
        ("S", "B", 25000.0, "2025-01-02"),
        ("S", "C", 25000.0, "2025-01-03"),
        ("A", "D", 25000.0, "2025-01-04"),
        ("B", "D", 25000.0, "2025-01-05"),
        ("C", "D", 25000.0, "2025-01-06"),
        ("X", "Y", 10000.0, "2025-01-01"),
        ("Y", "Z", 10000.0, "2025-01-10"),
    ]
    for src, dst, middles, _ in find_grouping(demo, 5, 3):
        print(f"{src} -> [{', '.join(sorted(middles))}] -> {dst}")
