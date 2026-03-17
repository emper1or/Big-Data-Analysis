from io import BytesIO

import boto3
import numpy as np
import pandas as pd

# 1. Формируем структуру данных на основе вашего примера
data = {
    "manufacturer_name": ["HP"] * 100,
    "date_price_change": ["7/25/2021"] * 100,
    "store_addr": ["Красноярск, ул. Мира 25 д.4 вход слева"] * 100,
    "customer_id": np.random.randint(10, 100, 100),
    "purchase_date": pd.to_datetime(["2021-08-01"] * 100),
    "product_count": np.random.randint(1, 10, 100),
    "product_name": np.random.choice(["Ноутбук", "Монитор", "Мышь"], 100),
    "category_name": ["Компьютеры"] * 100,
    "store_id": [1237890] * 100,
    "purchase_id": np.random.randint(5000, 6000, 100),
    "category_id": [65212] * 100,
    "product_price": [34859.23] * 100,
    "customer_addr": ["Красноярск, ул. Матросова д.2, кв.4"] * 100,
    "product_color": ["Серый"] * 100,
    "manufacturer_id": [7002] * 100,
    "new_price": [569349.7] * 100,
    "store_name": ["Филиал в Центре"] * 100,
    "product_size": [3] * 100,
    "product_id": [1002] * 100,
    "delivery_date": pd.to_datetime(["2021-08-10"] * 100),
    "customer_name": ["Иванов Иван Иванович"] * 100,
    "discount": ["0%"] * 100,
}

df = pd.DataFrame(data)

# 2. Сохранение в Parquet
parquet_buffer = BytesIO()
df.to_parquet(parquet_buffer, index=False, engine="pyarrow")

# 3. Загрузка в MinIO (S3)
s3 = boto3.client(
    "s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id="admin",
    aws_secret_access_key="password",
)

bucket_name = "raw-data"
try:
    s3.create_bucket(Bucket=bucket_name)
except:
    pass

s3.put_object(
    Bucket=bucket_name, Key="purchase_data.parquet", Body=parquet_buffer.getvalue()
)

print("Шаг 1 завершен: Файл с вашей структурой загружен в MinIO")
