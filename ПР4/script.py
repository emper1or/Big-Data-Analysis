import random
import re
import statistics
import time
from datetime import datetime, timedelta
from pathlib import Path

import psycopg2
from faker import Faker

# ==================== НАСТРОЙКИ ====================
BASE_DIR = Path(r"D:\3 курс\Анализ больших данных")
PR3_DIR = BASE_DIR / "ПР3"
PR4_DIR = BASE_DIR / "ПР4"
PR4_DIR.mkdir(exist_ok=True)

# Подключение к БД
DB_CONFIG = {
    "host": "localhost",
    "database": "mydb",
    "user": "postgres",
    "password": "Vanya59936",
    "port": 5432,
}


DATA_VOLUMES = {
    "category": 100,
    "manufacturer": 300,
    "person_name": 350,
    "customer": 300,
    "store": 50,
    "product": 1000,
    "purchase": 100000,
    "price_history": 100000,
}

fake = Faker("ru_RU")
random.seed(42)


# ==================== УТИЛИТЫ ====================
def get_connection():
    return psycopg2.connect(**DB_CONFIG)


def read_sql_files(directory: Path) -> dict:
    """Читает все .sql файлы из директории, возвращает dict {номер: (имя, запрос)}"""
    queries = {}
    for file in sorted(directory.glob("*.sql")):
        if file.name.lower() == "summery.sql":
            continue
        match = re.match(r"^(\d+)\.sql$", file.name)
        if match:
            num = int(match.group(1))
            with open(file, "r", encoding="utf-8") as f:
                sql = f.read().strip()
                sql = re.sub(r";\s*$", "", sql)
                queries[num] = (file.stem, sql)
                print(f"📄 Загружен запрос #{num}: {file.name}")
    return queries


def clear_tables(conn):
    """Очистка таблиц в правильном порядке (из-за FK)"""
    with conn.cursor() as cur:
        cur.execute("""
            TRUNCATE TABLE
                purchase_item, price_history, purchase,
                product, customer, store,
                person_name, manufacturer, category
            RESTART IDENTITY CASCADE;
        """)
    conn.commit()
    print("✅ Таблицы очищены")


# ==================== ГЕНЕРАЦИЯ ДАННЫХ ====================
def generate_reference_data(conn):
    """Генерация справочников: category, manufacturer, person_name, store"""
    with conn.cursor() as cur:
        # Category
        for i in range(1, DATA_VOLUMES["category"] + 1):
            cur.execute(
                "INSERT INTO category (category_id, category_name) VALUES (%s, %s)",
                (i, f"{fake.word().title()} {fake.word().title()}"),
            )

        # Manufacturer
        manufacturers = []
        for i in range(1, DATA_VOLUMES["manufacturer"] + 1):
            name = fake.company()
            # Гарантируем наличие "Bosh" и "Samsung" для запросов ПР3
            if i == 1:
                name = "Bosh Electronics"
            elif i == 2:
                name = "Samsung Corp"
            manufacturers.append(name)
            cur.execute(
                "INSERT INTO manufacturer (manufacturer_id, manufacturer_name) VALUES (%s, %s)",
                (i, name),
            )

        # Person_name
        for _ in range(DATA_VOLUMES["person_name"]):
            cur.execute(
                "INSERT INTO person_name (last_name, first_name, middle_name) VALUES (%s, %s, %s)",
                (fake.last_name(), fake.first_name(), fake.middle_name()),
            )

        # Store
        for i in range(1, DATA_VOLUMES["store"] + 1):
            addr = "Мира 25" if i == 1 else fake.address()  # для запроса #14
            cur.execute(
                "INSERT INTO store (store_id, store_name, store_addr) VALUES (%s, %s, %s)",
                (i, f"Магазин #{i}", addr),
            )

    conn.commit()
    print("✅ Справочники заполнены")
    return manufacturers


def generate_customers(conn):
    """Генерация клиентов с привязкой к person_name"""
    with conn.cursor() as cur:
        cur.execute("SELECT person_name_id FROM person_name ORDER BY person_name_id")
        person_ids = [row[0] for row in cur.fetchall()]

        for i in range(1, DATA_VOLUMES["customer"] + 1):
            cur.execute(
                "INSERT INTO customer (customer_id, customer_addr, person_name_id) VALUES (%s, %s, %s)",
                (i, fake.address(), random.choice(person_ids)),
            )
    conn.commit()
    print(f"✅ Customer: {DATA_VOLUMES['customer']} записей")


def generate_products(conn, manufacturers):
    """Генерация товаров"""
    with conn.cursor() as cur:
        cur.execute("SELECT MIN(category_id), MAX(category_id) FROM category")
        cat_min, cat_max = cur.fetchone()

        colors = ["Красный", "Синий", "Зелёный", "Чёрный", "Белый", "Серый"]
        sizes = ["S", "M", "L", "XL", "Универсальный"]

        # Длинные названия для запроса #4
        long_names = [
            "Супермегаоченьдлинноенаименованиетоваракотороеиспользуетсядлятестирования",
            "Ещёоднооченьдлинноеназваниепродуктадляпроверкисортировкипоразмерустроки",
            "Третийтоварсэкстремальнодлиннымименемдлятестовыхцелейпрактическойработы",
        ]

        for i in range(1, DATA_VOLUMES["product"] + 1):
            name = (
                long_names[i - 1]
                if i <= 3
                else f"{fake.word().title()} {fake.word().title()}"
            )
            cur.execute(
                """INSERT INTO product
                   (product_id, product_name, category_id, manufacturer_id,
                    product_color, product_size, product_price)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (
                    i,
                    name,
                    random.randint(cat_min, cat_max),
                    random.randint(1, len(manufacturers)),
                    random.choice(colors),
                    random.choice(sizes),
                    round(random.uniform(100, 50000), 2),
                ),
            )
    conn.commit()
    print(f"✅ Product: {DATA_VOLUMES['product']} записей")


def generate_purchases(conn):
    """Генерация покупок и purchase_item"""
    with conn.cursor() as cur:
        cur.execute("SELECT MIN(customer_id), MAX(customer_id) FROM customer")
        cust_min, cust_max = cur.fetchone()
        cur.execute("SELECT MIN(store_id), MAX(store_id) FROM store")
        store_min, store_max = cur.fetchone()
        cur.execute("SELECT MIN(product_id), MAX(product_id) FROM product")
        prod_min, prod_max = cur.fetchone()

        base_date = datetime(2021, 1, 1)
        batch_size = 2000

        item_id_counter = 1

        for batch_start in range(1, DATA_VOLUMES["purchase"] + 1, batch_size):
            purchase_data = []
            item_data = []

            for _ in range(min(batch_size, DATA_VOLUMES["purchase"] - batch_start + 1)):
                purchase_id = batch_start + len(purchase_data)
                purchase_date = base_date + timedelta(days=random.randint(0, 900))
                delivery_date = purchase_date + timedelta(days=random.randint(1, 21))

                purchase_data.append(
                    (
                        purchase_id,
                        random.randint(cust_min, cust_max),
                        random.randint(store_min, store_max),
                        purchase_date.date(),
                        delivery_date.date(),
                        random.choice(["0%", "5%", "10%", "15%", "20%", None]),
                    )
                )

                # 1-7 товаров в покупке
                for _ in range(random.randint(1, 7)):
                    item_data.append(
                        (
                            item_id_counter,
                            purchase_id,
                            random.randint(prod_min, prod_max),
                            random.randint(1, 15),
                            round(random.uniform(100, 50000), 2),
                        )
                    )
                    item_id_counter += 1

            if purchase_data:
                cur.executemany(
                    """INSERT INTO purchase
                       (purchase_id, customer_id, store_id, purchase_date, delivery_date, discount)
                       VALUES (%s, %s, %s, %s, %s, %s)""",
                    purchase_data,
                )
            if item_data:
                cur.executemany(
                    """INSERT INTO purchase_item
                       (purchase_item_id, purchase_id, product_id, product_count, price_at_purchase)
                       VALUES (%s, %s, %s, %s, %s)""",
                    item_data,
                )
            conn.commit()
            if batch_start % 10000 == 0:
                print(
                    f"  🔄 Обработано покупок: {min(batch_start + batch_size - 1, DATA_VOLUMES['purchase'])}"
                )

    print(f"✅ Purchase: {DATA_VOLUMES['purchase']} записей")
    print(f"✅ Purchase_item: {item_id_counter - 1} записей")


def generate_price_history(conn):
    """Генерация истории цен (Cost_change)"""
    with conn.cursor() as cur:
        cur.execute("SELECT MIN(product_id), MAX(product_id) FROM product")
        prod_min, prod_max = cur.fetchone()

        base_date = datetime(2021, 1, 1)
        batch_size = 5000

        # ✅ Счетчик для price_history_id (т.к. поле не SERIAL)
        history_id_counter = 1

        for batch_start in range(1, DATA_VOLUMES["price_history"] + 1, batch_size):
            data = []
            for _ in range(
                min(batch_size, DATA_VOLUMES["price_history"] - batch_start + 1)
            ):
                # Гарантируем изменения в ноябре для запроса #5
                if random.random() < 0.1:
                    date_change = datetime(2024, 11, random.randint(1, 30)).date()
                else:
                    date_change = (
                        base_date + timedelta(days=random.randint(0, 1100))
                    ).date()

                # ✅ ИСПРАВЛЕНИЕ: передаем history_id_counter вместо None
                data.append(
                    (
                        history_id_counter,  # price_history_id
                        random.randint(prod_min, prod_max),
                        date_change,
                        round(random.uniform(100, 50000), 2),
                    )
                )
                history_id_counter += 1  # увеличиваем счетчик

            cur.executemany(
                """INSERT INTO price_history
                   (price_history_id, product_id, date_price_change, new_price)
                   VALUES (%s, %s, %s, %s)""",
                data,
            )
            conn.commit()
            if batch_start % 20000 == 0:
                print(
                    f"  🔄 Обработано записей цены: {min(batch_start + batch_size - 1, DATA_VOLUMES['price_history'])}"
                )

    print(f"✅ Price_history: {history_id_counter - 1} записей")


# ==================== ТЕСТирование ЗАПРОСОВ ====================
def run_query_with_timing(conn, sql: str, query_name: str):
    """Выполняет запрос, возвращает время и план выполнения"""
    with conn.cursor() as cur:
        # Замер времени
        start = time.perf_counter()
        try:
            cur.execute(sql)
            _ = cur.fetchall()
            duration = time.perf_counter() - start
        except Exception as e:
            print(f"⚠️ Ошибка в запросе '{query_name}': {e}")
            return None, None

        # План выполнения
        try:
            cur.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) {sql}")
            plan = cur.fetchall()
        except:
            plan = []

        return duration, plan


def create_indexes(conn):
    """Создание индексов для оптимизации"""
    indexes = [
        (
            "idx_purchase_customer",
            "CREATE INDEX IF NOT EXISTS idx_purchase_customer ON purchase(customer_id)",
        ),
        (
            "idx_purchase_store",
            "CREATE INDEX IF NOT EXISTS idx_purchase_store ON purchase(store_id)",
        ),
        (
            "idx_purchase_purchase_date",
            "CREATE INDEX IF NOT EXISTS idx_purchase_purchase_date ON purchase(purchase_date)",
        ),
        (
            "idx_purchase_delivery_date",
            "CREATE INDEX IF NOT EXISTS idx_purchase_delivery_date ON purchase(delivery_date)",
        ),
        (
            "idx_product_category",
            "CREATE INDEX IF NOT EXISTS idx_product_category ON product(category_id)",
        ),
        (
            "idx_product_manufacturer",
            "CREATE INDEX IF NOT EXISTS idx_product_manufacturer ON product(manufacturer_id)",
        ),
        (
            "idx_product_price",
            "CREATE INDEX IF NOT EXISTS idx_product_price ON product(product_price)",
        ),
        (
            "idx_product_name",
            "CREATE INDEX IF NOT EXISTS idx_product_name ON product(product_name)",
        ),
        (
            "idx_price_history_product",
            "CREATE INDEX IF NOT EXISTS idx_price_history_product ON price_history(product_id)",
        ),
        (
            "idx_price_history_date",
            "CREATE INDEX IF NOT EXISTS idx_price_history_date ON price_history(date_price_change)",
        ),
        (
            "idx_purchase_item_purchase",
            "CREATE INDEX IF NOT EXISTS idx_purchase_item_purchase ON purchase_item(purchase_id)",
        ),
        (
            "idx_purchase_item_product",
            "CREATE INDEX IF NOT EXISTS idx_purchase_item_product ON purchase_item(product_id)",
        ),
        (
            "idx_customer_person",
            "CREATE INDEX IF NOT EXISTS idx_customer_person ON customer(person_name_id)",
        ),
        # Составные индексы под запросы ПР3
        (
            "idx_product_cat_price",
            "CREATE INDEX IF NOT EXISTS idx_product_cat_price ON product(category_id, product_price)",
        ),
        (
            "idx_purchase_cust_date",
            "CREATE INDEX IF NOT EXISTS idx_purchase_cust_date ON purchase(customer_id, purchase_date)",
        ),
        (
            "idx_manufacturer_name",
            "CREATE INDEX IF NOT EXISTS idx_manufacturer_name ON manufacturer(manufacturer_name)",
        ),
        (
            "idx_person_last_name",
            "CREATE INDEX IF NOT EXISTS idx_person_last_name ON person_name(last_name)",
        ),
    ]

    with conn.cursor() as cur:
        for name, sql in indexes:
            cur.execute(sql)
    conn.commit()
    print(f"✅ Создано {len(indexes)} индексов")


def drop_test_indexes(conn):
    """Удаление тестовых индексов"""
    index_names = [
        "idx_purchase_customer",
        "idx_purchase_store",
        "idx_purchase_purchase_date",
        "idx_purchase_delivery_date",
        "idx_product_category",
        "idx_product_manufacturer",
        "idx_product_price",
        "idx_product_name",
        "idx_price_history_product",
        "idx_price_history_date",
        "idx_purchase_item_purchase",
        "idx_purchase_item_product",
        "idx_customer_person",
        "idx_product_cat_price",
        "idx_purchase_cust_date",
        "idx_manufacturer_name",
        "idx_person_last_name",
    ]
    with conn.cursor() as cur:
        for name in index_names:
            cur.execute(f"DROP INDEX IF EXISTS {name}")
    conn.commit()


def save_report(results: list, pr4_dir: Path):
    """Сохранение отчёта в Markdown и CSV"""
    # Markdown
    md_path = pr4_dir / "report.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# Отчёт по практической работе №4\n\n")
        f.write("## Сравнение времени выполнения запросов\n\n")
        f.write("| № | Запрос | Без индексов (мс) | С индексами (мс) | Ускорение |\n")
        f.write("|---|--------|------------------|-----------------|-----------|\n")
        for num, name, t_no_idx, t_idx in results:
            if t_no_idx and t_idx:
                speedup = t_no_idx / t_idx if t_idx > 0 else float("inf")
                f.write(
                    f"| {num} | {name} | {t_no_idx * 1000:.2f} | {t_idx * 1000:.2f} | {speedup:.2f}x |\n"
                )
            else:
                f.write(f"| {num} | {name} | ❌ Ошибка | ❌ Ошибка | - |\n")

    # CSV
    csv_path = pr4_dir / "report.csv"
    with open(csv_path, "w", encoding="utf-8") as f:
        f.write("№,Запрос,Без_индексов_мс,С_индексами_мс,Ускорение\n")
        for num, name, t_no_idx, t_idx in results:
            if t_no_idx and t_idx:
                speedup = t_no_idx / t_idx if t_idx > 0 else 0
                f.write(
                    f'{num},"{name}",{t_no_idx * 1000:.2f},{t_idx * 1000:.2f},{speedup:.2f}\n'
                )
            else:
                f.write(f'{num},"{name}",ERROR,ERROR,0\n')

    print(f"📄 Отчёт сохранён: {md_path}")
    print(f"📊 CSV: {csv_path}")


# ==================== ОСНОВНАЯ ФУНКЦИЯ ====================
def main():
    print("🚀 Практическая работа №4: Генерация данных + оптимизация")
    print(f"📁 ПР3: {PR3_DIR}")
    print(f"📁 ПР4: {PR4_DIR}")

    # Чтение запросов из ПР3
    queries = read_sql_files(PR3_DIR)
    if not queries:
        print("❌ Не найдено SQL-файлов в ПР3!")
        return

    conn = get_connection()

    # 1. Генерация данных
    print("\n🔄 Генерация данных...")
    clear_tables(conn)
    manufacturers = generate_reference_data(conn)
    generate_customers(conn)
    generate_products(conn, manufacturers)
    generate_purchases(conn)
    generate_price_history(conn)

    # Обновление статистики
    with conn.cursor() as cur:
        cur.execute("ANALYZE")
    conn.commit()

    # 2. Тестирование БЕЗ индексов
    print("\n📊 Тестирование БЕЗ индексов...")
    drop_test_indexes(conn)
    results = []

    # Берём первые 10+ запросов
    selected_queries = list(queries.items())[:12]

    for num, (name, sql) in selected_queries:
        print(f"  ▶ Запрос #{num}: {name}")
        # Прогрев + 3 замера
        times = []
        for i in range(4):
            duration, _ = run_query_with_timing(conn, sql, name)
            if duration:
                times.append(duration)
                if i == 0:
                    print(f"    (прогрев: {duration * 1000:.2f} мс)")
                else:
                    print(f"    замер {i}: {duration * 1000:.2f} мс")

        if len(times) >= 2:
            avg_time = statistics.mean(times[1:])  # без первого замера
            results.append((num, name, avg_time, None))
            print(f"  ✅ Среднее: {avg_time * 1000:.2f} мс\n")
        else:
            results.append((num, name, None, None))
            print("  ❌ Не удалось выполнить\n")

    # 3. Создание индексов и повторное тестирование
    print("\n🔧 Создание индексов...")
    create_indexes(conn)

    with conn.cursor() as cur:
        cur.execute("ANALYZE")
    conn.commit()

    print("\n📊 Тестирование С индексами...")
    for i, (num, (name, sql)) in enumerate(selected_queries):
        if results[i][2] is None:  # если была ошибка ранее
            continue
        print(f"  ▶ Запрос #{num}: {name}")
        times = []
        plans = []
        for _ in range(3):
            duration, plan = run_query_with_timing(conn, sql, name)
            if duration:
                times.append(duration)
                if not plans:
                    plans = plan

        if times:
            avg_time = statistics.mean(times)
            results[i] = (num, name, results[i][2], avg_time)  # обновляем с индексами
            print(f"  ✅ Среднее: {avg_time * 1000:.2f} мс")

            # Сохраняем план для 1-2 запросов в файл
            if num in [1, 5] and plans:
                plan_path = PR4_DIR / f"plan_query_{num}.txt"
                with open(plan_path, "w", encoding="utf-8") as f:
                    f.write(f"План выполнения запроса #{num}: {name}\n")
                    f.write("=" * 60 + "\n\n")
                    for row in plans:
                        f.write(row[0] + "\n")
                print(f"  📄 План сохранён: {plan_path}")
        print()

    # 4. Сохранение отчёта
    save_report(results, PR4_DIR)

    # 5. Вывод сводной таблицы в консоль
    print("\n" + "=" * 90)
    print("📋 ИТОГОВАЯ ТАБЛИЦА")
    print("=" * 90)
    print(
        f"{'№':<3} {'Запрос':<35} {'Без индексов':<15} {'С индексами':<15} {'Ускорение':<10}"
    )
    print("-" * 90)
    for num, name, t1, t2 in results:
        if t1 and t2:
            speedup = t1 / t2 if t2 > 0 else float("inf")
            print(
                f"{num:<3} {name:<35} {t1 * 1000:<15.2f} {t2 * 1000:<15.2f} {speedup:>8.2f}x"
            )
        elif t1:
            print(f"{num:<3} {name:<35} {t1 * 1000:<15.2f} {'-':<15} {'-':>8}")
        else:
            print(f"{num:<3} {name:<35} {'ERROR':<15} {'ERROR':<15} {'-':>8}")

    conn.close()
    print(f"\n✅ Готово! Отчёты в: {PR4_DIR}")


if __name__ == "__main__":
    main()
