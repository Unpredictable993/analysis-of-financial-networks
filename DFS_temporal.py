'''dfs implementation '''
from scc import filter_by_scc
from transactions_io import parse_timestamp, days_between



def deep_look(graph, k, d, start, current, init_date, last_date, path, visited, cycles):
    '''
    main function used to find cycles,
    it is given the inital edge from which it gos thru every single path there is
    unless ofc it runs out of th max distance traveeled, or the time stamppoint goes back
    '''

    #k = max acc
    #t = the time difff



    da_le_staack = [(k, current, last_date, path, visited)]
    #we litterally did this in Op why do i gotta rewrite ts :(
    #ts so messy with all these vars but its lowkey kinda understandable



    while da_le_staack:
        k, current,  last_date, path, visited = da_le_staack.pop()


        #at least ts part is the same k cant be 0 but i did have to change the return to cont
        #never fall
        #got milk?
        #david would understand
        if k <= 0:
            continue


        for transaction in graph.get(current, []):
            next_vertex = transaction[1]
            current_date = transaction[3]

            if current_date <= last_date:
                continue

            if days_between(init_date, current_date) > d:
                continue

            if next_vertex == start:
                cycles.append(path + [transaction])
                continue

            if next_vertex in visited:
                continue

            da_le_staack.append((k - 1, next_vertex, current_date, path + [transaction], visited | {next_vertex}))

            #ok i thought ts would be bad but all i had to do was adda  while loop
            #noice
            #ts so corny, im talking abt the comments, yes they corny


def find_temporal_cycles(transactions, k, delt_of_days):
    '''finding the temporal cycles in a graphh of transactions'''

    if k <= 0 or delt_of_days < 0:
        return []



    trnsatn_dct = {}
    for t in transactions:
        trnsatn_dct.setdefault(t[0], []).append((t[0], t[1], t[2], parse_timestamp(t[3])))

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


def find_scc_cycles(transactions, scc, k, delt_of_days):
    """
    Temporal cycles searched only inside strongly connected components.
    Every cycle lies entirely within one SCC, so transfers between
    different components can never be part of a cycle and are dropped.
    """
    cycles = []
    for group in filter_by_scc(transactions, scc):
        cycles.extend(find_temporal_cycles(group, k, delt_of_days))
    return cycles
