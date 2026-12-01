import csv
from collections import defaultdict


def load_graph_from_csv(filepath, has_header=False):
    """
    Читає CSV-файл і будує структури графа на звичайних словниках та множинах.
    Повертає кортеж: (vertices, adj, rev_adj, self_loops, transactions)
    """

    with open(filepath, mode="r", encoding="utf-8") as f:
        vertices = set()
        adj = defaultdict(set)       # u -> {v1, v2, ...} (прямий граф)
        rev_adj = defaultdict(set)   # v -> {u1, u2, ...} (інвертований граф)
        self_loops = set()           # вершини з переказами самим собі
        transactions = []            # список транзакцій у вигляді кортежів (source, target, amount, timestamp)

        reader = csv.reader(f)
        if has_header:
            next(reader, None)

        for row in reader:
            if not row or len(row) < 4:
                continue

            source = row[0].strip()
            target = row[1].strip()
            amount = float(row[2].strip())
            timestamp = row[3].strip()

            transactions.append((source, target, amount, timestamp))
            vertices.add(source)
            vertices.add(target)

            if source == target:
                self_loops.add(source)
            else:
                adj[source].add(target)
                rev_adj[target].add(source)

    return vertices, adj, rev_adj, self_loops, transactions


def kosaraju_scc(vertices, adj, rev_adj, self_loops, filter_trivial=True):
    """
    Етап 2: Пошук сильно зв'язних компонент (SCC) алгоритмом Kosaraju.
    Складність: O(V + E).

    1. Перший DFS: кладемо вершину у стек після опрацювання всіх її сусідів.
    2. Розвертаємо ребра (використовуємо rev_adj).
    3. Другий DFS по розвернутому графу в порядку стека: кожне дерево — це одна SCC.
    """
    visited = set()
    finish_stack = []

    # --- КРОК 1: Перший ітеративний DFS ---
    for start_node in vertices:
        if start_node in visited:
            continue

        visited.add(start_node)
        call_stack = [(start_node, iter(adj[start_node]))]

        while call_stack:
            node, neighbors = call_stack[-1]
            try:
                next_node = next(neighbors)
                if next_node not in visited:
                    visited.add(next_node)
                    call_stack.append((next_node, iter(adj[next_node])))
            except StopIteration:
                call_stack.pop()
                finish_stack.append(node)

    # --- КРОК 2 та 3: Другий ітеративний DFS по rev_adj ---
    visited.clear()
    components = []

    while finish_stack:
        seed = finish_stack.pop()
        if seed in visited:
            continue

        component = set()
        dfs_stack = [seed]
        visited.add(seed)

        while dfs_stack:
            curr = dfs_stack.pop()
            component.add(curr)
            for prev_node in rev_adj[curr]:
                if prev_node not in visited:
                    visited.add(prev_node)
                    dfs_stack.append(prev_node)

        # Відсікання: залишаємо лише SCC, де може існувати цикл
        if filter_trivial:
            if len(component) > 1 or (len(component) == 1 and seed in self_loops):
                components.append(component)
        else:
            components.append(component)

    components.sort(key=len, reverse=True)
    return components


def filter_transactions_by_scc(transactions, sccs):
    """
    Допоміжна функція для Етапу 3а (Часові цикли):
    повертає списки транзакцій, які відбуваються суто ВСЕРЕДИНІ кожної SCC.
    Усі ребра між різними SCC відкидаються.
    """
    node_to_scc_idx = {}
    for idx, comp in enumerate(sccs):
        for node in comp:
            node_to_scc_idx[node] = idx

    scc_transactions = [[] for _ in range(len(sccs))]

    for tx in transactions:
        source, target, amount, timestamp = tx
        src_idx = node_to_scc_idx.get(source)
        dst_idx = node_to_scc_idx.get(target)

        if src_idx is not None and src_idx == dst_idx:
            scc_transactions[src_idx].append(tx)

    return scc_transactions


# =====================================================================
# Запуск на файлі Transactions.csv
# =====================================================================
if __name__ == "__main__":
    csv_path = "Transactions.csv"

    vertices, adj, rev_adj, self_loops, transactions = load_graph_from_csv(
        csv_path, has_header=False
    )

    all_sccs = kosaraju_scc(vertices, adj, rev_adj, self_loops, filter_trivial=False)
    candidate_sccs = kosaraju_scc(vertices, adj, rev_adj, self_loops, filter_trivial=True)
    subgraphs_txs = filter_transactions_by_scc(transactions, candidate_sccs)

    print(f"Усього унікальних рахунків (V): {len(vertices)}")
    print(f"Усього транзакцій (E): {len(transactions)}")
    print(f"Усього знайдено SCC: {len(all_sccs)}")
    print(f"SCC-кандидатів на цикли (після відсікання): {len(candidate_sccs)}\n")

    for idx, (comp, txs) in enumerate(zip(candidate_sccs, subgraphs_txs), start=1):
        sample_nodes = ", ".join(list(comp))
        print(f"SCC #{idx}: вершин = {len(comp)}, внутрішніх транзакцій = {len(txs)}")
        print(f"   Приклад рахунків: {sample_nodes}")
