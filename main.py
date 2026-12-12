from scc import file_to_graph, kosaraju_scc, filter_by_scc
from DFS_temporal import find_temporal_cycles
from grouping import find_grouping
from pagerank import risk_pagerank
from test import (
    create_transactions_file,
    add_specail_transacions1,
    add_specail_transacions2,
    add_specail_transacions3,
)


def ask_int(prompt, default, min_val, max_val):
    while True:
        raw = input(f"{prompt} [{min_val}..{max_val}, Enter={default}]: ").strip()
        if not raw:
            return default
        try:
            val = int(raw)
            if min_val <= val <= max_val:
                return val
        except ValueError:
            pass
        print(f"  Введіть ціле число від {min_val} до {max_val}.")


def generate_database():
    print("\n--- Генерація нової бази Transactions.csv ---")
    noise = ask_int("Звичайних транзакцій", 1000, 0, 100000)
    max_sum = ask_int("Макс. сума звичайної транзакції", 1000000, 100, 10000000)
    n_cycles = ask_int("Кількість схем 'Цикл'", 5, 0, 100)
    n_groups = ask_int("Кількість схем 'Дроблення'", 5, 0, 100)
    n_channels = ask_int("Кількість схем 'Канал A -> B'", 5, 0, 100)

    create_transactions_file(max_amount=max_sum, transacions_number=noise)
    for _ in range(n_cycles):
        add_specail_transacions1(delta=3, amount_of_money=50000, steps=10)
    for _ in range(n_groups):
        add_specail_transacions2(delta=3, amount_of_money=100000, users=4)
    for _ in range(n_channels):
        add_specail_transacions3(delta=3, amount_of_money=90000, paths=3)

    print("Базу Transactions.csv оновлено!")


def main():
    while True:
        print("\n" + "=" * 55)
        print("0 - Згенерувати нову базу (Transactions.csv)")
        print("1 - SCC (сильно зв'язні компоненти)")
        print("2 - Cycles (часові цикли)")
        print("3 - Grouping (дроблення коштів)")
        print("4 - PageRank (рейтинг ризику)")
        print("5 - Запустити ВСІ алгоритми")
        print("q - Вихід")
        print("=" * 55)

        choice = input("Оберіть дію (можна кілька через пробіл, напр. 0 5): ").lower().split()

        if not choice:
            continue
        if "q" in choice:
            break

        if "0" in choice:
            generate_database()
            if choice == ["0"]:
                if input("\nПродовжити? (т/н): ").lower() not in ("т", "так", "y"):
                    break
                continue

        do_all = "5" in choice
        do_scc = do_all or "1" in choice
        do_cycles = do_all or "2" in choice
        do_grouping = do_all or "3" in choice
        do_pagerank = do_all or "4" in choice

        if not (do_scc or do_cycles or do_grouping or do_pagerank):
            print("Невідома команда.")
            continue

        filename = input("Файл бази [Enter = Transactions.csv]: ").strip() or "Transactions.csv"
        details = input("Показувати деталі схем? (т/н): ").lower() in ("т", "так", "y")

        if do_cycles or do_pagerank:
            k = ask_int("Макс. довжина циклу (k)", 15, 1, 50)
            cycle_days = ask_int("Макс. днів у циклі", 50, 0, 365)

        if do_grouping or do_pagerank:
            group_days = ask_int("Макс. днів для дроблення", 5, 1, 365)
            min_m = ask_int("Мін. посередників (m)", 3, 2, 50)

        if do_pagerank:
            top_n = ask_int("Скільки топ-клієнтів вивести (0 = усіх)", 10, 0, 1000)

        vertices, orig_dict, rev_dict, transactions = file_to_graph(filename)
        print(f"\nЗавантажено: {len(vertices)} клієнтів, {len(transactions)} транзакцій.")

        if do_scc:
            all_scc = kosaraju_scc(vertices, orig_dict, rev_dict)
            groups_scc = filter_by_scc(transactions, all_scc)
            print(f"\n[SCC] Знайдено груп: {len(all_scc)}")
            if details:
                for i, comp in enumerate(all_scc, 1):
                    print(f"  #{i} ({len(comp)} осіб, {len(groups_scc[i-1])} транзакцій): {', '.join(sorted(comp))}")

        cycles = find_temporal_cycles(transactions, k, cycle_days) if (do_cycles or do_pagerank) else []
        if do_cycles:
            print(f"\n[Cycles] Знайдено циклів: {len(cycles)}")
            if details:
                for i, c in enumerate(cycles, 1):
                    chain = " -> ".join([e[0] for e in c] + [c[-1][1]])
                    print(f"  #{i}: {chain}")

        schemes = find_grouping(transactions, group_days, min_m) if (do_grouping or do_pagerank) else []
        if do_grouping:
            print(f"\n[Grouping] Знайдено схем дроблення: {len(schemes)}")
            if details:
                for i, (src, dst, mids, _) in enumerate(schemes, 1):
                    print(f"  #{i}: {src} -> [{', '.join(sorted(mids))}] -> {dst}")

        if do_pagerank:
            ranking = risk_pagerank(transactions, cycles, schemes, top_n or None)
            print(f"\n[PageRank] Топ-{len(ranking)} ризикованих рахунків:")
            for i, (acc, score) in enumerate(ranking, 1):
                print(f"  {i:>2}. {acc:<25} | {score:.6f}")

        if input("\nПродовжити роботу? (т/н): ").lower() in ("н", "ні", "n"):
            break

    print("Роботу завершено.")


if __name__ == "__main__":
    main()
