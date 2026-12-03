'''dfs implementation '''
from datetime import date



def deep_look(graph, k, d, start, current, init_date, last_date, path, visited, cycles):
    '''
    main function used to find cycles,
    it is given the inital edge from which it gos thru every single path there is
    unless ofc it runs out of th max distance traveeled, or the time stamppoint goes back
    '''

    if k <= 0:
        return




    for transaction in graph.get(current, []):
        next_vertex = transaction[1]
        current_date = transaction[3]

        if current_date <= last_date:
            continue




        if (current_date - init_date).days > d:
            continue




        if next_vertex == start:
            cycles.append(path + [transaction])
            continue

        if next_vertex in visited:
            continue

        path.append(transaction)
        visited.add(next_vertex)

        deep_look(graph, k - 1, d, start, next_vertex, init_date, current_date, path, visited, cycles)



        path.pop()
        visited.remove(next_vertex)

def find_temporal_cycles(transactions, k, delt_of_days):
    '''finding the temporal cycles in a graphh of transactions'''

    if k <= 0 or delt_of_days < 0:
        return []



    trnsatn_dct = {}
    for t in transactions:
        trnsatn_dct.setdefault(t[0], []).append((t[0], t[1], t[2], date.fromisoformat(t[3])))

    cycles = []



    for value in trnsatn_dct.values():
        for transaction in value:
            start = transaction[0]
            current = transaction[1]
            init_date = transaction[3]
            last_date = transaction[3]
            path = [transaction]
            visited = {start, current}
            if start == current:
                if k >= 1 and delt_of_days >= 0:
                    cycles.append(path)

                continue
            deep_look(trnsatn_dct, k - 1, delt_of_days, start, current, init_date, last_date, path, visited, cycles)

    return cycles

# transactions = [
#     ("A", "B", 500.0, "2025-01-01"),
#     ("B", "C", 500.0, "2025-01-03"),
#     ("C", "A", 500.0, "2025-01-05"),
#     ("B", "D", 200.0, "2025-01-02"),
#     ("D", "C", 200.0, "2025-01-01")
# ]

if __name__ == "__main__":

    transactions = [
        ("A", "B", 500.0, "2025-01-01"),
        ("B", "C", 500.0, "2025-01-03"),
        ("C", "A", 500.0, "2025-01-05"),
        ("B", "D", 200.0, "2025-01-02"),
        ("D", "C", 200.0, "2025-01-01")
    ]


    assert len(find_temporal_cycles(transactions, 3, 5)) == 1
    assert len(find_temporal_cycles(transactions, 3, 4)) == 1
    assert len(find_temporal_cycles(transactions, 3, 3)) == 0
    assert len(find_temporal_cycles(transactions, 2, 5)) == 0
    assert len(find_temporal_cycles(transactions, 10, 10)) == 1
    assert find_temporal_cycles([], 3, 5) == []
    assert len(find_temporal_cycles([("A", "A", 500.0, "2025-01-01")], 1, 0)) == 1
    assert find_temporal_cycles([("A", "B", 500.0, "2025-01-01"), ("B", "C", 500.0, "2025-01-01"), ("C", "A", 500.0, "2025-01-01")], 3, 5) == []
    assert find_temporal_cycles(transactions, 0, 5) == []
    assert find_temporal_cycles(transactions, -1, 5) == []
    assert find_temporal_cycles(transactions, 3, -1) == []
    assert len(find_temporal_cycles(transactions[::-1], 3, 5)) == 1
    assert len(find_temporal_cycles([("A", "A", 500.0, "2025-01-01"), ("A", "B", 500.0, "2025-01-02"), ("B", "A", 500.0, "2025-01-03")], 3, 5)) == 2


    print("All tests passed!")
