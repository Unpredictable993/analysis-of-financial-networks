import argparse
import sys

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


def generate_db(noise, max_sum, cycles_n, groups_n, channels_n):
    create_transactions_file(max_amount=max_sum, transacions_number=noise)
    for _ in range(cycles_n):
        add_specail_transacions1(delta=3, amount_of_money=50000, steps=10)
    for _ in range(groups_n):
        add_specail_transacions2(delta=3, amount_of_money=100000, users=4)
    for _ in range(channels_n):
        add_specail_transacions3(delta=3, amount_of_money=90000, paths=3)
    print(f"Базу Transactions.csv оновлено (шум: {noise}, цикли: {cycles_n}, дроблення: {groups_n}, канали: {channels_n}).")


def run_analysis(file_path, algos, k, cycle_days, group_days, min_m, top_n, details):
    run_all = "all" in algos
    do_scc = run_all or "scc" in algos
    do_cycles = run_all or "cycles" in algos
    do_grouping = run_all or "grouping" in algos
    do_pagerank = run_all or "pagerank" in algos

    vertices, orig_dict, rev_dict, transactions = file_to_graph(file_path)
    print(f"\nЗавантажено '{file_path}': {len(vertices)} клієнтів, {len(transactions)} транзакцій.")

    if do_scc:
        all_scc = kosaraju_scc(vertices, orig_dict, rev_dict)
        groups_scc = filter_by_scc(transactions, all_scc)
        print(f"\n[SCC] Сильно зв'язних компонент: {len(all_scc)}")
        if details:
            for i, comp in enumerate(all_scc[:10], 1):
                names = sorted(comp)
                preview = ", ".join(names[:5])
                extra = f" (+ ще {len(names) - 5})" if len(names) > 5 else ""
                print(f"  #{i} ({len(comp)} осіб, {len(groups_scc[i - 1])} транзакцій): {preview}{extra}")
            if len(all_scc) > 10:
                print(f"  ... та ще {len(all_scc) - 10} груп.")

    cycles = find_temporal_cycles(transactions, k, cycle_days) if (do_cycles or do_pagerank) else []
    if do_cycles:
        print(f"\n[Cycles] Знайдено часових циклів: {len(cycles)}")
        if details:
            for i, c in enumerate(cycles[:10], 1):
                chain = " -> ".join([e[0] for e in c] + [c[-1][1]])
                print(f"  #{i}: {chain}")
            if len(cycles) > 10:
                print(f"  ... та ще {len(cycles) - 10} циклів.")

    schemes = find_grouping(transactions, group_days, min_m) if (do_grouping or do_pagerank) else []
    if do_grouping:
        print(f"\n[Grouping] Знайдено схем дроблення: {len(schemes)}")
        if details:
            for i, (src, dst, mids, _) in enumerate(schemes[:10], 1):
                mids_list = sorted(mids)
                preview = ", ".join(mids_list[:4])
                extra = f" (+ ще {len(mids_list) - 4})" if len(mids_list) > 4 else ""
                print(f"  #{i}: {src} -> [{preview}{extra}] -> {dst}")
            if len(schemes) > 10:
                print(f"  ... та ще {len(schemes) - 10} схем.")

    if do_pagerank:
        ranking = risk_pagerank(transactions, cycles, schemes, top_n if top_n > 0 else None)
        print(f"\n[PageRank] Топ-{len(ranking)} ризикованих рахунків:")
        for i, (acc, score) in enumerate(ranking, 1):
            print(f"  {i:>2}. {acc:<25} | {score:.6f}")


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


def interactive_mode():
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

        choice = input("Оберіть дію (напр. 5 або 0 5): ").lower().split()
        if not choice:
            continue
        if "q" in choice:
            break

        if "0" in choice:
            noise = ask_int("Звичайних транзакцій", 1000, 0, 100000)
            max_sum = ask_int("Макс. сума транзакції", 1000000, 100, 10000000)
            c_n = ask_int("Кількість схем 'Цикл'", 5, 0, 100)
            g_n = ask_int("Кількість схем 'Дроблення'", 5, 0, 100)
            ch_n = ask_int("Кількість схем 'Канал A -> B'", 5, 0, 100)
            generate_db(noise, max_sum, c_n, g_n, ch_n)
            if choice == ["0"]:
                if input("\nПродовжити? (Т/н): ").lower() in ("н", "ні", "n"):
                    break
                continue

        algos = []
        if "5" in choice:
            algos = ["all"]
        else:
            if "1" in choice:
                algos.append("scc")
            if "2" in choice:
                algos.append("cycles")
            if "3" in choice:
                algos.append("grouping")
            if "4" in choice:
                algos.append("pagerank")

        if not algos:
            print("Невідома команда.")
            continue

        file_path = input("Файл бази [Enter = Transactions.csv]: ").strip() or "Transactions.csv"
        details = input("Показувати деталі схем? (т/Н): ").lower() in ("т", "так", "y")

        k = ask_int("Макс. довжина циклу (k)", 15, 1, 50) if ("all" in algos or "cycles" in algos or "pagerank" in algos) else 15
        c_days = ask_int("Макс. днів у циклі", 50, 0, 365) if ("all" in algos or "cycles" in algos or "pagerank" in algos) else 50
        g_days = ask_int("Макс. днів для дроблення", 5, 1, 365) if ("all" in algos or "grouping" in algos or "pagerank" in algos) else 5
        min_m = ask_int("Мін. посередників (m)", 3, 2, 50) if ("all" in algos or "grouping" in algos or "pagerank" in algos) else 3
        top_n = ask_int("Скільки топ-клієнтів вивести (0 = усіх)", 10, 0, 1000) if ("all" in algos or "pagerank" in algos) else 10

        run_analysis(file_path, algos, k, c_days, g_days, min_m, top_n, details)

        if input("\nПродовжити роботу? (Т/н): ").lower() in ("н", "ні", "n"):
            break


def build_parser():
    parser = argparse.ArgumentParser(
        description="Аналіз фінансових транзакцій для виявлення схем відмивання коштів (AML)"
    )
    parser.add_argument(
        "-a", "--algorithms",
        nargs="+",
        choices=["all", "scc", "cycles", "grouping", "pagerank"],
        default=["all"],
        help="Алгоритми для запуску (за замовчуванням: all)"
    )
    parser.add_argument("-f", "--file", default="Transactions.csv", help="Шлях до CSV-файлу")
    parser.add_argument("-k", "--cycle-len", type=int, default=15, help="Макс. довжина циклу k (за замовчуванням: 15)")
    parser.add_argument("--cycle-days", type=int, default=50, help="Макс. днів для циклу (за замовчуванням: 50)")
    parser.add_argument("--group-days", type=int, default=5, help="Макс. днів для дроблення (за замовчуванням: 5)")
    parser.add_argument("-m", "--min-m", type=int, default=3, help="Мін. кількість посередників m (за замовчуванням: 3)")
    parser.add_argument("--top-n", type=int, default=10, help="Кількість топ-клієнтів у PageRank, 0 = усі (за замовчуванням: 10)")
    parser.add_argument("--details", action="store_true", help="Виводити приклади знайдених груп і схем")

    # Опції генерації бази через CLI
    parser.add_argument("--gen", action="store_true", help="Згенерувати нову базу Transactions.csv перед аналізом")
    parser.add_argument("--noise", type=int, default=1000, help="Кількість звичайних транзакцій при --gen")
    parser.add_argument("--gen-cycles", type=int, default=5, help="Кількість циклів при --gen")
    parser.add_argument("--gen-groups", type=int, default=5, help="Кількість схем дроблення при --gen")
    parser.add_argument("--gen-channels", type=int, default=5, help="Кількість каналів A->B при --gen")
    parser.add_argument("-i", "--interactive", action="store_true", help="Запустити інтерактивне меню")
    return parser


def main():
    parser = build_parser()

    # Якщо запущено без прапорців (просто `python main.py`) або з `-i` -> відкриваємо меню
    if len(sys.argv) == 1 or "-i" in sys.argv or "--interactive" in sys.argv:
        interactive_mode()
        return

    args = parser.parse_args()
    if args.gen:
        generate_db(args.noise, 1000000, args.gen_cycles, args.gen_groups, args.gen_channels)

    run_analysis(
        file_path=args.file,
        algos=args.algorithms,
        k=args.cycle_len,
        cycle_days=args.cycle_days,
        group_days=args.group_days,
        min_m=args.min_m,
        top_n=args.top_n,
        details=args.details,
    )


if __name__ == "__main__":
    main()
