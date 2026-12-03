
def file_to_graph(path):

    # кожен рахунок буде вершиною графа. vertices - сет вершин
    vertices = set()

    # transfer_dict - словники де будуть записи про те, 
    # куди переказував кошти кожен рахунок
    original_transfer_dict = {}
    reversed_transfer_dict = {}

    # список усіх переказів у форматі кортежів 
    # (відправник, отримувач, сума, дата)
    transactions = []

    with open(path, "r", encoding="utf-8") as tranc_list:
        for record in tranc_list:
            sender, recipient, amount, date = record.strip().split(",")

            if sender == recipient:
                continue

            transactions.append( (sender, recipient, float(amount), date) )
            vertices.update( [sender, recipient] )

            original_transfer_dict.setdefault(sender, set()).add(recipient)
            reversed_transfer_dict.setdefault(recipient, set()).add(sender)

    return vertices, original_transfer_dict, reversed_transfer_dict, transactions

def dfs(start_client, graph, visited):

    finished = []
    visited.add(start_client)
    stack = [start_client]

    while stack:

        node = stack[-1]

        unvisited = None
        for record in graph.get(node, ()):
            if record not in visited:
                unvisited = record
                break

        if unvisited is not None:
            visited.add(unvisited)
            stack.append(unvisited)
        else:
            finished.append(stack.pop())
    return finished

def kosaraju_scc(vertices, transfer_dict, rev_transfer_dict):
    visited = set()
    order = []

    for people in vertices:
        if people not in visited:
            order.extend(dfs(people, transfer_dict, visited))

    visited.clear()
    scc = []

    for visited_vert in reversed(order):
        if visited_vert not in visited:
            new_scc = set(dfs(visited_vert, rev_transfer_dict, visited))
            if len(new_scc) > 1:
                scc.append(new_scc)

    scc.sort(key=len, reverse=True)
    return scc

def filter_by_scc(transactions, scc):
    node_to_scc = {node: i for i, components in enumerate(scc) for node in components}
    groups = [[] for _ in scc]

    for trcn in transactions:
        number = node_to_scc.get(trcn[0])
        if number is not None and number == node_to_scc.get(trcn[1]):
            groups[number].append(trcn)
    return groups

if __name__ == "__main__":
    csv_path = "Transactions.csv"

    vertices, original_transfer_dict, reversed_transfer_dict, transactions = file_to_graph(csv_path)

    all_scc = kosaraju_scc(vertices, original_transfer_dict, reversed_transfer_dict)
    groups_scc = filter_by_scc(transactions, all_scc)

    print('Кількість унікальних клієнтів:', len(vertices))
    print('Кількість транзакцій: ', len(transactions) )
    print('Кількість сильно зв`язних компонент: ', len(all_scc))

    for i in range(len(all_scc)):
        print(f'В групі №{i+1} (учасників: {len(all_scc[i])}, транзакцій: {len(groups_scc[i])})')
        print('Учасники:', ", ".join(all_scc[i]))

        for trnc in groups_scc[i]:
            sender, recipient, amount, date = trnc
            print(f' {date} | {sender} -> {recipient} | {amount}')
    print()
