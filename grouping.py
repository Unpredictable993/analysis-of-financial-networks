"""Splitting schemes (structuring).

A large amount is split between several intermediaries, and each of them
forwards its part to the same final account:

    source -> {at least M intermediaries} -> target
"""
from transactions_io import parse_timestamp, days_between


def find_grouping(transactions, delta_days, m):
    """
    Finds all schemes source -> {at least m intermediaries} -> target.

    A route source -> middle -> target counts only if the second transfer
    happens after the first one and at most delta_days later.

    transactions: list of (source, target, amount, timestamp string)
    Returns a list of (source, target, intermediaries, scheme_transactions),
    where intermediaries is a set of accounts and scheme_transactions lists
    the transfers that form the scheme (first, second, first, second, ...).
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

            scheme_transactions = [
                transfer
                for pairs in by_middle.values()
                for pair in pairs
                for transfer in pair
            ]
            schemes.append((source, target, set(by_middle), scheme_transactions))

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
