"""Command line interface: detection of money laundering schemes"""
import argparse
import sys

from scc import file_to_graph, kosaraju_scc, filter_by_scc
from DFS_temporal import find_temporal_cycles
from grouping import find_grouping
from pagerank import risk_pagerank
from Edmonds_Carp import build_capacities, edmonds_karp
from generator import (
    create_transactions_file,
    add_specail_transacions1,
    add_specail_transacions2,
    add_specail_transacions3,
)

DEFAULT_FILE = "Transactions.csv"


def generate_db(noise, max_sum, cycles_n, groups_n, channels_n, path=DEFAULT_FILE):
    """Writes a synthetic transactions file with built-in laundering schemes"""
    create_transactions_file(max_amount=max_sum, transacions_number=noise, path=path)
    for _ in range(cycles_n):
        add_specail_transacions1(delta=3, amount_of_money=50000, steps=10, path=path)
    for _ in range(groups_n):
        add_specail_transacions2(delta=3, amount_of_money=100000, users=4, path=path)

    # перший переказ схеми приходить на A, останній іде на B
    channels = []
    for _ in range(channels_n):
        scheme = add_specail_transacions3(delta=3, amount_of_money=90000, paths=3, path=path)
        channels.append((scheme[0][1], scheme[-1][1]))

    print(f"Базу {path} оновлено (шум: {noise}, цикли: {cycles_n}, дроблення: {groups_n}, канали: {channels_n}).")

    if channels:
        print("\nКанали A -> B (їх можна ввести в пункті 6 або в --flow):")
        for source, sink in channels:
            print(f"  {source}  ->  {sink}")


def find_cycles_in_scc(transactions, all_scc, k, cycle_days):
    """
    Temporal cycles searched only inside strongly connected components:
    every cycle lies within one SCC, so transfers between components are dropped.
    """
    cycles = []
    for group in filter_by_scc(transactions, all_scc):
        cycles.extend(find_temporal_cycles(group, k, cycle_days))
    return cycles


def print_flow(transactions, vertices, source, sink):
    """Max flow and min cut between two accounts (Edmonds-Karp)."""
    if not source or not sink:
        print("\n[Flow] Пропущено: не вказано джерело або приймач.")
        return

    missing = [name for name in (source, sink) if name not in vertices]
    if missing:
        print(f"\n[Flow] Рахунку немає в базі: {', '.join(missing)}")
        return

    try:
        flow, cut = edmonds_karp(build_capacities(transactions), source, sink)
    except ValueError as err:
        print(f"\n[Flow] {err}")
        return

    print(f"\n[Flow] Максимальний потік {source} -> {sink}: {flow:.2f}")
    if flow <= 0:
        print("  Шляху між цими рахунками немає.")
        return

    total = sum(c for _, _, c in cut)
    print(f"  Мінімальний розріз: {len(cut)} ребер, разом {total:.2f}")
    for a, b, c in cut:
        print(f"    {a} -> {b} | {c:.2f}")


def run_analysis(file_path, algos, k, cycle_days, group_days, min_m, top_n, details,
                 flow_source="", flow_sink=""):
    """Runs the selected algorithms on the transactions file and prints the results"""
    run_all = "all" in algos
    do_scc = run_all or "scc" in algos
    do_cycles = run_all or "cycles" in algos
    do_grouping = run_all or "grouping" in algos
    do_pagerank = run_all or "pagerank" in algos
    # with "all" the flow runs only if the accounts were given
    do_flow = "flow" in algos or (run_all and bool(flow_source or flow_sink))

    vertices, orig_dict, rev_dict, transactions = file_to_graph(file_path)
    print(f"\nЗавантажено '{file_path}': {len(vertices)} клієнтів, {len(transactions)} транзакцій.")

    # cycles are searched inside the SCCs, so the components are needed for them too
    all_scc = []
    if do_scc or do_cycles or do_pagerank:
        all_scc = kosaraju_scc(vertices, orig_dict, rev_dict)

    if do_scc:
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

    cycles = find_cycles_in_scc(transactions, all_scc, k, cycle_days) if (do_cycles or do_pagerank) else []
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

    if do_flow:
        print_flow(transactions, vertices, flow_source, flow_sink)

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
        print("6 - Flow (макс. потік і мін. розріз A -> B)")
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
            gen_path = input(f"Файл [Enter = {DEFAULT_FILE}]: ").strip() or DEFAULT_FILE
            generate_db(noise, max_sum, c_n, g_n, ch_n, gen_path)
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
            if "6" in choice:
                algos.append("flow")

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

        flow_source = flow_sink = ""
        if "all" in algos or "flow" in algos:
            flow_source = input("Рахунок-джерело A [Enter = пропустити]: ").strip()
            flow_sink = input("Рахунок-приймач B [Enter = пропустити]: ").strip()

        try:
            run_analysis(file_path, algos, k, c_days, g_days, min_m, top_n, details,
                         flow_source, flow_sink)
        except (OSError, ValueError) as error:
            print(f"Помилка: {error}")

        if input("\nПродовжити роботу? (Т/н): ").lower() in ("н", "ні", "n"):
            break

    print("Роботу завершено.")


def int_at_least(min_val):
    """argparse type: integer not less than min_val"""
    def parse(raw):
        try:
            val = int(raw)
        except ValueError:
            raise argparse.ArgumentTypeError(f"'{raw}' не є цілим числом") from None
        if val < min_val:
            raise argparse.ArgumentTypeError(f"значення має бути не менше {min_val}")
        return val
    return parse


def build_parser():
    parser = argparse.ArgumentParser(
        description="Аналіз фінансових транзакцій для виявлення схем відмивання коштів (AML)"
    )
    parser.add_argument(
        "-a", "--algorithms",
        nargs="+",
        choices=["all", "scc", "cycles", "grouping", "pagerank", "flow"],
        default=["all"],
        help="Алгоритми для запуску (за замовчуванням: all)"
    )
    parser.add_argument("-f", "--file", default="Transactions.csv", help="Шлях до CSV-файлу")
    parser.add_argument("-k", "--cycle-len", type=int_at_least(1), default=15, help="Макс. довжина циклу k (за замовчуванням: 15)")
    parser.add_argument("--cycle-days", type=int_at_least(0), default=50, help="Макс. днів для циклу (за замовчуванням: 50)")
    parser.add_argument("--group-days", type=int_at_least(1), default=5, help="Макс. днів для дроблення (за замовчуванням: 5)")
    parser.add_argument("-m", "--min-m", type=int_at_least(1), default=3, help="Мін. кількість посередників m (за замовчуванням: 3)")
    parser.add_argument("--top-n", type=int_at_least(0), default=10, help="Кількість топ-клієнтів у PageRank, 0 = усі (за замовчуванням: 10)")
    parser.add_argument("--details", action="store_true", help="Виводити приклади знайдених груп і схем")
    parser.add_argument("--flow", nargs=2, metavar=("A", "B"),
                        help="Рахунки, між якими шукати максимальний потік (Едмондс-Карп)")

    # Опції генерації бази через CLI
    parser.add_argument("--gen", action="store_true", help="Згенерувати нову базу у файл -f перед аналізом")
    parser.add_argument("--noise", type=int_at_least(0), default=1000, help="Кількість звичайних транзакцій при --gen")
    parser.add_argument("--gen-cycles", type=int_at_least(0), default=5, help="Кількість циклів при --gen")
    parser.add_argument("--gen-groups", type=int_at_least(0), default=5, help="Кількість схем дроблення при --gen")
    parser.add_argument("--gen-channels", type=int_at_least(0), default=5, help="Кількість каналів A->B при --gen")
    parser.add_argument("-i", "--interactive", action="store_true", help="Запустити інтерактивне меню")
    return parser


def main():
    """Entry point: menu without arguments or with -i, otherwise the command line mode"""
    parser = build_parser()
    args = parser.parse_args()

    if len(sys.argv) == 1 or args.interactive:
        interactive_mode()
        return 0

    if "flow" in args.algorithms and not args.flow:
        parser.error("для -a flow потрібно вказати --flow A B")
    flow_source, flow_sink = args.flow or ("", "")

    try:
        if args.gen:
            generate_db(args.noise, 1000000, args.gen_cycles, args.gen_groups,
                        args.gen_channels, args.file)

        run_analysis(
            file_path=args.file,
            algos=args.algorithms,
            k=args.cycle_len,
            cycle_days=args.cycle_days,
            group_days=args.group_days,
            min_m=args.min_m,
            top_n=args.top_n,
            details=args.details,
            flow_source=flow_source,
            flow_sink=flow_sink,
        )
    except (OSError, ValueError) as error:
        print(f"Помилка: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
