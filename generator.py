"""Synthetic transactions with built-in laundering schemes.

The file contains random "noise" transfers plus three kinds of schemes:
    1. cycle    - money goes through a chain of accounts and comes back;
    2. splitting - a source splits money between intermediaries that
                   forward it to one final account;
    3. channel  - several chains of intermediaries (each takes a 5% fee)
                   lead from account A to account B.
Every add_* function appends one scheme to the file and returns its transfers.
"""
import random
import datetime

names = [
    "Olena", "Maria", "Anna", "Natalia", "Iryna",
    "Oksana", "Tetiana", "Sofia", "Kateryna", "Yulia",
    "Viktoria", "Daryna", "Liudmyla", "Svitlana", "Olha",
    "Nadia", "Khrystyna", "Bohdana", "Solomia", "Uliana",
    "Oleksandr", "Andrii", "Ivan", "Mykhailo", "Bohdan",
    "Taras", "Vasyl", "Dmytro", "Serhii", "Volodymyr",
    "Maksym", "Nazar", "Yurii", "Darth", "Roman", "Ostap",
    "Artem", "Petro", "Yevhen", "Mykola", "Danylo",
    "Marko", "Demian", "Mykhailo", "Roman", "Andrii",
    "Halyna", "Larysa", "Valentyna", "Lesia", "Zoriana",
    "Marta", "Orysia", "Yaryna", "Vira", "Alina",
    "Diana", "Karina", "Polina", "Veronika", "Zlata",
    "Myroslava", "Yeva", "Anastasiia", "Alisa", "Kira",
    "Milana", "Oleksandra", "Ruslana", "Stefaniia", "Taisiia",
    "Vlada", "Zhanna", "Lilia", "Nina", "Raisa",
    "Zinaida", "Ivanna", "Roksolana", "Mariana", "Lidiia",
    "Yevheniia", "Kseniia", "Valeriia", "Vasylyna", "Yelyzaveta",
    "Oleh", "Ihor", "Pavlo", "Viktor", "Anatolii",
    "Hryhorii", "Stepan", "Yaroslav", "Zenovii", "Orest",
    "Lev", "Kyrylo", "Denys", "Vitalii", "Valerii",
    "Vadym", "Ruslan", "Stanislav", "Mykyta", "Oleksii",
    "Heorhii", "Illia", "Anton", "Borys", "Vladyslav",
    "Yakiv", "Semen", "Fedir", "Zakhar", "Lukian",
    "Nestor", "Myron", "Rostyslav", "Sviatoslav", "Vsevolod",
    "Yosyp", "Kostiantyn", "Leonid", "Makar", "Tymofii"
]


surnames = [
    "Shevchenko", "Kovalenko", "Bondarenko", "Tkachenko", "Kravchenko",
    "Savchenko", "Melnychenko", "Lysenko", "Marchenko", "Rudenko",
    "Honcharenko", "Petrenko", "Ivanenko", "Pavlenko", "Klymenko",
    "Tymoshenko", "Kharchenko", "Vader", "Yarmolenko", "Vasylenko", "Danylenko",
    "Hryhorenko", "Semenenko", "Fedorenko", "Panchenko", "Dovzhenko",
    "Zinchenko", "Romanenko", "Kuzmenko", "Hrytsenko", "Lytvynenko",
    "Mykhailenko", "Ponomarenko", "Stepanenko", "Pylypenko", "Moskalenko",
    "Antonenko", "Tarasenko", "Yakovenko", "Denysenko", "Nazarenko",
    "Sydorenko", "Prokopenko", "Kyrylenko", "Maksymenko", "Andriienko",
    "Oleksiienko", "Yushchenko", "Kovalchuk", "Bondarchuk", "Tkachuk",
    "Kravchuk", "Savchuk", "Petruk", "Ivanchuk", "Pavliuk",
    "Hrynchuk", "Antoniuk", "Hnatiuk", "Dmytruk", "Yaroshchuk",
    "Fedoruk", "Havryliuk", "Romaniuk", "Stasiuk", "Vasyliuk",
    "Hryhoruk", "Maksymchuk", "Tymchuk", "Zinchuk", "Danyliuk",
    "Kharchuk", "Oliinyk", "Melnyk", "Kolisnyk", "Kushnir",
    "Bilyk", "Moroz", "Chumak", "Kucher", "Boyko",
    "Koval", "Kozak", "Shapoval", "Mazur", "Rybak",
    "Tkach", "Zhuk", "Bobko", "Hrechko", "Shkurat",
    "Zaporozhets", "Bilous", "Lutsenko", "Honchar", "Hnatyshyn",
    "Kovtun", "Pasichnyk", "Stelmakh", "Kravets", "Rusnak",
    "Rushchak", "Zaiats", "Hlushyk", "Tverdokhlib", "Chupa"
]


def random_date(start=datetime.date(2023, 1, 1), end=datetime.date(2025, 6, 7), delta=None):
    """
    Random date between start and end (inclusive).
    If delta is given, the range is [start, start + delta days].
    """
    if delta is not None:
        end = start + datetime.timedelta(days=delta)
    days = (end - start).days
    return start + datetime.timedelta(days=random.randint(0, days))


def random_person():
    """Creates a random 'name surname' string"""
    name = random.choice(names)
    surname = random.choice(surnames)
    return f'{name} {surname}'


def create_transactions_file(max_amount=1000000, transacions_number=10**3, path='Transactions.csv'):
    """Creates the file with transacions_number random transfers (noise)"""
    with open(path, 'w', encoding='utf-8') as file:
        for _ in range(transacions_number):
            source = random_person()
            target = random_person()
            amount = random.randint(1, max_amount)
            date = random_date()
            file.write(f'{source},{target},{amount},{date}\n')


def add_specail_transacions1(delta, amount_of_money, steps, path='Transactions.csv'):
    """
    Cycle scheme: someone -> first -> 1 -> 2 -> ... -> steps -> first.
    Every next transfer happens 1..delta+1 days after the previous one.
    """
    scheme = []
    with open(path, 'a', encoding='utf-8') as file:
        # the first account receives the money from someone
        first = random_person()
        date = random_date(start=random_date())
        someone = random_person()
        file.write(f'{someone},{first},{amount_of_money},{date}\n')
        scheme.append((someone, first, amount_of_money, date))

        # a chain of `steps` transfers, each to a new account
        previous = first
        for _ in range(steps):
            current = random_person()
            date = random_date(start=date + datetime.timedelta(days=1), delta=delta)
            file.write(f'{previous},{current},{amount_of_money},{date}\n')
            scheme.append((previous, current, amount_of_money, date))
            previous = current

        # the last account sends the money back to the first one
        date = random_date(start=date + datetime.timedelta(days=1), delta=delta)
        file.write(f'{previous},{first},{amount_of_money},{date}\n')
        scheme.append((previous, first, amount_of_money, date))
    return scheme


def add_specail_transacions2(delta, amount_of_money, users, path='Transactions.csv'):
    """
    Splitting scheme: someone -> source -> {users intermediaries} -> target.
    Every intermediary gets amount_of_money // users and forwards it.
    """
    scheme = []
    with open(path, 'a', encoding='utf-8') as file:
        # the source receives a large amount
        source = random_person()
        date = random_date()
        someone = random_person()
        file.write(f'{someone},{source},{amount_of_money},{date}\n')
        scheme.append((someone, source, amount_of_money, date))

        target = random_person()
        part = amount_of_money // users
        for _ in range(users):
            middle = random_person()
            # source -> middle, then middle -> target a bit later
            to_middle = random_date(start=date + datetime.timedelta(days=1), delta=delta)
            file.write(f'{source},{middle},{part},{to_middle}\n')
            scheme.append((source, middle, part, to_middle))

            to_target = random_date(start=to_middle + datetime.timedelta(days=1), delta=delta)
            file.write(f'{middle},{target},{part},{to_target}\n')
            scheme.append((middle, target, part, to_target))
    return scheme


def add_specail_transacions3(delta, amount_of_money, paths, path='Transactions.csv'):
    """
    Channel scheme: someone -> A, then `paths` chains A -> 3 intermediaries -> B.
    Every intermediary keeps a 5% fee, so less money reaches B.
    """
    scheme = []
    with open(path, 'a', encoding='utf-8') as file:
        a = random_person()
        start_date = random_date()
        someone = random_person()
        file.write(f'{someone},{a},{amount_of_money},{start_date}\n')
        scheme.append((someone, a, amount_of_money, start_date))

        b = random_person()
        for _ in range(paths):
            money = amount_of_money // paths
            date = start_date
            previous = a
            for _ in range(3):
                current = random_person()
                date = random_date(start=date, delta=delta)
                file.write(f'{previous},{current},{money},{date}\n')
                scheme.append((previous, current, money, date))
                previous = current
                money = int(money * 0.95)  # the intermediary keeps a fee

            # the last intermediary sends the rest to B
            date = random_date(start=date, delta=delta)
            file.write(f'{previous},{b},{money},{date}\n')
            scheme.append((previous, b, money, date))
    return scheme


def print_scheme(title, scheme):
    """Prints one scheme to the console"""
    print(f'=== {title} ===')
    for source, target, amount, date in scheme:
        print(f'{date}  {source} -> {target}  {amount}')
    print()


if __name__ == '__main__':
    # noise, then 5 schemes of every kind, printed to the console
    create_transactions_file()
    for i in range(5):
        print_scheme(f'Цикл {i + 1}', add_specail_transacions1(3, 50000, 10))
    for i in range(5):
        print_scheme(f'Дроблення {i + 1}', add_specail_transacions2(3, 100000, 4))
    for i in range(5):
        print_scheme(f'Канал A -> B {i + 1}', add_specail_transacions3(3, 90000, 3))
