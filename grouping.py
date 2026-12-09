"""grouping implementation"""
from datetime import date

def find_grouping(transactions, delt_of_days, m):
    """find money splitting scheme"""
    incoming = {}
    outgoing = {}

    # print(transactions)

    for transaction in transactions:
        # print(transaction)
        source, target, amount, transaction_date = transaction
        transaction_date = date.fromisoformat(transaction_date)

        current = (source, target, amount, transaction_date)

        outgoing.setdefault(source, []).append(current)
        incoming.setdefault(target, []).append(current)

    schemes = []

    for target, target_transactions in incoming.items():
        grouped = {}

        for second_transaction in target_transactions:
            middle = second_transaction[0]
            second_date = second_transaction[3]

            for first_transaction in incoming.get(middle, []):
                source = first_transaction[0] #від кого
                first_date = first_transaction[3] #коли

                if source == middle or source == target:
                    continue

                if first_date >= second_date:
                    continue

                if (second_date - first_date).days > delt_of_days:
                    continue

                grouped.setdefault(source, {})
                grouped[source].setdefault(middle, [])

                grouped[source][middle].append(
                    (first_transaction, second_transaction)
                )

        for source, intermediaries in grouped.items():
            if len(intermediaries) < m:
                continue

            scheme_transactions = []
            for middle_transactions in intermediaries.values():
                for first_transaction, second_transaction in middle_transactions:
                    scheme_transactions.append(first_transaction)
                    scheme_transactions.append(second_transaction)

            schemes.append((
                source,
                target,
                set(intermediaries),
                scheme_transactions
            ))

    # формат - (джерело, кінцевий отримувач, посередники, всі транзакції, які утворюють схему)
    return schemes


if __name__ == "__main__":
    test_transactions = [
        ("S", "A", 25000.0, "2025-01-01"),
        ("S", "B", 25000.0, "2025-01-02"),
        ("S", "C", 25000.0, "2025-01-03"),
        ("A", "D", 25000.0, "2025-01-04"),
        ("B", "D", 25000.0, "2025-01-05"),
        ("C", "D", 25000.0, "2025-01-06"),

        ("X", "Y", 10000.0, "2025-01-01"),
        ("Y", "Z", 10000.0, "2025-01-10")
    ]

    # transactions = []

    # with open("Transactions.csv", "r", encoding="utf-8") as file:
    #     for line in file:
    #         line = line.strip().split(",")
    #         transactions.append(line)


    found_schemes = find_grouping(test_transactions, 5, 3)
    print(found_schemes)
