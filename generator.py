import random
import math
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



def random_date(start= datetime.date(2023, 1, 1), end = datetime.date(2025, 6, 7), delta = None):
    """
    Generates a random date, start and end given, but can be set
    If delta is present, end = start + delta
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

def create_transactions_file(max_amount = 1000000, transacions_number = 10**3, path = 'Transactions.csv'):
    """Creates a file with random transactions"""
    with open (path, 'w', encoding='utf-8') as file:
        for _ in range(transacions_number):
            source = random_person()
            target = random_person()
            amount = random.randint(1, max_amount)
            date = random_date()
            file.write(f'{source},{target},{amount},{date}\n')


def add_specail_transacions1(delta, amount_of_money, steps, path = 'Transactions.csv'):
    scheme = [] # видалити потім
    """Creates transactions viable for the first algorythm"""
    with open (path, 'a', encoding='utf-8') as file:
        first = random_person()
        date1 = random_date(start = random_date())
        someone = random_person()
        file.write(f'{someone},{first},{amount_of_money},{date1}\n')
        scheme.append((someone, first, amount_of_money, date1)) #delete
        #створили відправника, він типу отримав гроші
        poperedyi=first
        for _ in range(steps):
            curent = random_person()
            date1 = random_date(start = date1 + datetime.timedelta(days=1), delta=delta) #переписуємо старт, бо тоді пізніша по запису транзакція може бути раніше по часу
            file.write(f'{poperedyi},{curent},{amount_of_money},{date1}\n')
            scheme.append((poperedyi, curent, amount_of_money, date1))#delete
            poperedyi = curent
        #створили 10 перекидів, кожен від попереднього до наступного
        date1 = random_date(start = date1 + datetime.timedelta(days=1), delta=delta)
        file.write(f'{poperedyi},{first},{amount_of_money},{date1}\n')
        scheme.append((poperedyi, first, amount_of_money, date1))#delete
        #замкнули коло, гроші повернулись до першого чувака
        return scheme #delete

def add_specail_transacions2(delta, amount_of_money, users, path = 'Transactions.csv'):
    """Creates transactions viable for the second algorythm"""
    scheme=[]
    with open (path, 'a', encoding='utf-8') as file:
        source = random_person()
        date1 = random_date()
        someone = random_person()
        file.write(f'{someone},{source},{amount_of_money},{date1}\n')
        scheme.append((someone, source, amount_of_money, date1))
        #створили джерело яке отримало велику суму
        target = random_person()
        #створили приймача, на якому все має зійтись
        part = amount_of_money // users
        for _ in range(users):
            mid = random_person()
            date2 = random_date(start = date1 + datetime.timedelta(days=1), delta=delta) #джерело скидає шматок посереднику
            file.write(f'{source},{mid},{part},{date2}\n')
            scheme.append((source, mid, part, date2))
            date3 = random_date(start = date2 + datetime.timedelta(days=1), delta=delta) #посередник пересилає далі, тому старт від date2
            file.write(f'{mid},{target},{part},{date3}\n')
            scheme.append((mid, target, part, date3))
        #створили users посередників, кожен отримав шматок і переслав приймачу
    return scheme

def add_specail_transacions3(delta, amount_of_money, paths, path = 'Transactions.csv'):
    """Creates transactions viable for the third algorythm"""
    scheme=[]
    with open (path, 'a', encoding='utf-8') as file:
        a = random_person()
        date1 = random_date()
        someone=random_person()
        file.write(f'{someone},{a},{amount_of_money},{date1}\n')
        scheme.append((someone, a, amount_of_money, date1))
        b = random_person()
        #створили A, він типу має гроші і хоче перекинути їх до B
        for _ in range(paths):
            money = amount_of_money // paths
            date2 = date1
            poperedyi = a
            for _ in range(3):
                current = random_person()
                date2 = random_date(start = date2, delta=delta)
                file.write(f'{poperedyi},{current},{money},{date2}\n')
                scheme.append((poperedyi, current, money, date2))
                poperedyi = current
                money = int(money * 0.95) #посередник забрав собі комісію
            #створили ланцюжок з 3 посередників
            date2 = random_date(start = date2, delta=delta)
            file.write(f'{poperedyi},{b},{money},{date2}\n')
            scheme.append((poperedyi, b, money, date2))
            #останній посередник скидає все в B
    return scheme

#DELETE POTIM
def print_scheme(title, scheme):
    """Prints one laundering scheme to console"""
    print(f'=== {title} ===')
    for source, target, amount, date in scheme:
        print(f'{date}  {source} -> {target}  {amount}')
    print()

if __name__ == '__main__':
    create_transactions_file()
    #створили звичайні транзакції, типу шум
    for i in range(5):
        print_scheme(f'Цикл {i+1}', add_specail_transacions1(3, 50000, 10))
    #додали 5 схем з циклом і вивели їх
    for i in range(5):
        print_scheme(f'Дроблення {i+1}', add_specail_transacions2(3, 100000, 4))
    #додали 5 схем з дробленням
    for i in range(5):
        print_scheme(f'Канал A -> B {i+1}', add_specail_transacions3(3, 90000, 3))
    #додали 5 схем з каналом A -> B
