import random
from datetime import datetime, timedelta
from io import BytesIO

import boto3
import numpy as np
import pandas as pd
import psycopg2
from faker import Faker
from sqlalchemy import create_engine

# ==================== НАСТРОЙКИ ====================
fake = Faker("ru_RU")
random.seed(42)

# Количество записей для генерации
NUM_RECORDS = 100000

# S3 (MinIO) настройки
S3_ENDPOINT = "http://localhost:9000"
S3_ACCESS_KEY = "admin"
S3_SECRET_KEY = "password"
BUCKET_NAME = "raw-data"
FILE_KEY = "purchase_data.parquet"

# PostgreSQL настройки
DB_URL = "postgresql://user:123@localhost:5433/data_warehouse"
DB_CONFIG = {
    "host": "localhost",
    "database": "data_warehouse",
    "user": "user",
    "password": "123",
    "port": 5433,
}

# Очистка таблиц перед загрузкой
CLEAR_TABLES_BEFORE_LOAD = True

# Списки для разнообразия данных
manufacturers = [
    "HP",
    "Dell",
    "Lenovo",
    "ASUS",
    "Acer",
    "Apple",
    "Samsung",
    "LG",
    "Sony",
    "Xiaomi",
]
product_names = [
    "Ноутбук",
    "Монитор",
    "Мышь",
    "Клавиатура",
    "Наушники",
    "Веб-камера",
    "Колонки",
    "Принтер",
]
categories = [
    "Компьютеры",
    "Периферия",
    "Электроника",
    "Офисная техника",
    "Мультимедиа",
]
colors = ["Серый", "Чёрный", "Белый", "Серебристый", "Синий", "Красный", "Зелёный"]
discounts = ["0%", "5%", "10%", "15%", "20%", "25%"]
store_names = [
    "Филиал в Центре",
    "Магазин на Ленина",
    "ТЦ Плаза",
    "Электроника-Молл",
    "Техно-Сити",
    "Цифровой мир",
]


# ==================== ГЕНЕРАЦИЯ ДАННЫХ ====================
def generate_data(num_records: int = NUM_RECORDS) -> pd.DataFrame:
    """Генерация синтетических данных с использованием faker"""
    base_date = datetime(2021, 1, 1)

    data = {
        "manufacturer_name": [random.choice(manufacturers) for _ in range(num_records)],
        "date_price_change": [
            (base_date + timedelta(days=random.randint(0, 900))).strftime("%m/%d/%Y")
            for _ in range(num_records)
        ],
        "store_addr": [fake.address() for _ in range(num_records)],
        "customer_id": np.random.randint(10, 1000, num_records),
        "purchase_date": pd.to_datetime(
            [
                base_date + timedelta(days=random.randint(0, 900))
                for _ in range(num_records)
            ]
        ),
        "product_count": np.random.randint(1, 15, num_records),
        "product_name": [random.choice(product_names) for _ in range(num_records)],
        "category_name": [random.choice(categories) for _ in range(num_records)],
        "store_id": np.random.randint(1000, 9999, num_records),
        "purchase_id": np.random.randint(5000, 15000, num_records),
        "category_id": np.random.randint(10000, 99999, num_records),
        "product_price": [
            round(random.uniform(500, 150000), 2) for _ in range(num_records)
        ],
        "customer_addr": [fake.address() for _ in range(num_records)],
        "product_color": [random.choice(colors) for _ in range(num_records)],
        "manufacturer_id": np.random.randint(1000, 9999, num_records),
        "new_price": [
            round(random.uniform(1000, 200000), 2) for _ in range(num_records)
        ],
        "store_name": [random.choice(store_names) for _ in range(num_records)],
        "product_size": np.random.randint(1, 10, num_records),
        "product_id": np.random.randint(1000, 9999, num_records),
        "delivery_date": pd.to_datetime(
            [
                base_date + timedelta(days=random.randint(1, 920))
                for _ in range(num_records)
            ]
        ),
        "customer_name": [
            fake.first_name() + " " + fake.last_name() for _ in range(num_records)
        ],
        "discount": [random.choice(discounts) for _ in range(num_records)],
    }

    return pd.DataFrame(data)


# ==================== S3 (MINIO) ====================
def save_to_s3(df: pd.DataFrame) -> None:
    """Сохранение DataFrame в Parquet и загрузка в S3"""
    # Сохранение в Parquet
    parquet_buffer = BytesIO()
    df.to_parquet(parquet_buffer, index=False, engine="pyarrow")

    # Подключение к S3
    s3 = boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
    )

    # Создание бакета (если не существует)
    try:
        s3.create_bucket(Bucket=BUCKET_NAME)
        print(f"✅ Бакет '{BUCKET_NAME}' создан")
    except Exception:
        print(f"ℹ️ Бакет '{BUCKET_NAME}' уже существует")

    # Загрузка файла в S3
    s3.put_object(Bucket=BUCKET_NAME, Key=FILE_KEY, Body=parquet_buffer.getvalue())
    print(f"✅ Файл '{FILE_KEY}' загружен в S3")


def load_from_s3() -> pd.DataFrame:
    """Чтение Parquet-файла из S3 и преобразование в DataFrame"""
    s3 = boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
    )

    response = s3.get_object(Bucket=BUCKET_NAME, Key=FILE_KEY)
    parquet_buffer = BytesIO(response["Body"].read())

    return pd.read_parquet(parquet_buffer, engine="pyarrow")


# ==================== POSTGRESQL ====================
def clear_raw_table(conn) -> None:
    """Очистка raw таблицы перед загрузкой"""
    with conn.cursor() as cur:
        cur.execute("TRUNCATE TABLE raw.purchases RESTART IDENTITY CASCADE;")
    conn.commit()
    print("✅ Таблица raw.purchases очищена")


def load_to_raw(clear_table: bool = CLEAR_TABLES_BEFORE_LOAD) -> None:
    """Загрузка данных в raw слой PostgreSQL из S3"""
    engine = create_engine(DB_URL)
    conn = psycopg2.connect(**DB_CONFIG)

    try:
        if clear_table:
            clear_raw_table(conn)

        df = load_from_s3()

        # Загрузка данных в raw.purchases
        df.to_sql(
            name="purchases",
            con=engine,
            schema="raw",
            if_exists="append",
            index=False,
        )
        print(f"✅ Загружено {len(df)} записей в raw.purchases")
    finally:
        conn.close()
        engine.dispose()


def call_transform_procedure() -> None:
    """Вызов процедуры трансформации данных из raw в core"""
    conn = psycopg2.connect(**DB_CONFIG)
    # ВКЛЮЧАЕМ АВТОКОММИТ
    conn.autocommit = True

    try:
        with conn.cursor() as cur:
            print("🔄 Вызов процедуры трансформации...")
            # Теперь COMMIT внутри процедуры не вызовет ошибку
            cur.execute("CALL core.transform_raw_to_star();")

        # conn.commit() больше не нужен, так как autocommit=True
        print("✅ Процедура трансформации выполнена успешно")

        # Для проверок можно использовать тот же курсор
        with conn.cursor() as cur:
            tables = [
                "core.Dim_Product",
                "core.Dim_Customer",
                "core.Dim_Store",
                "core.Dim_Date",
                "core.Fact_Sales",
            ]
            print("\n📊 Статистика по таблицам:")
            for table in tables:
                cur.execute(f"SELECT COUNT(*) FROM {table};")
                count = cur.fetchone()[0]
                print(f"  {table}: {count} записей")
    except Exception as e:
        print(f"❌ Ошибка при трансформации: {e}")
    finally:
        conn.close()


# ==================== ОСНОВНОЙ ПАЙПЛАЙН ====================
def run_pipeline():
    """Запуск полного пайплайна: генерация → Parquet → S3 → Raw → Transform"""
    print("=" * 60)
    print("🚀 Запуск пайплайна загрузки данных")
    print("=" * 60)

    # Шаг 1: Генерация данных
    print("\n📝 Шаг 1: Генерация данных...")
    df = generate_data(NUM_RECORDS)
    print(f"✅ Сгенерировано {len(df)} записей")

    # Шаг 2: Сохранение в Parquet и загрузка в S3
    print("\n📦 Шаг 2: Сохранение в Parquet и загрузка в S3...")
    save_to_s3(df)

    # Шаг 3: Загрузка в raw слой
    print("\n💾 Шаг 3: Загрузка в raw слой PostgreSQL...")
    load_to_raw()

    # Шаг 4: Трансформация данных
    print("\n🔄 Шаг 4: Трансформация данных (raw → core)...")
    call_transform_procedure()

    print("\n" + "=" * 60)
    print("✅ Пайплайн завершен успешно!")
    print("=" * 60)


if __name__ == "__main__":
    run_pipeline()
