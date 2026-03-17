from io import BytesIO

import boto3
import pandas as pd
from sqlalchemy import create_engine

# 1. Настройки подключений
S3_ENDPOINT = "http://localhost:9000"
S3_ACCESS_KEY = "admin"
S3_SECRET_KEY = "password"
BUCKET_NAME = "raw-data"
FILE_KEY = "purchase_data.parquet"

DB_URL = "postgresql://user:123@localhost:5433/data_warehouse"


def run_pipeline():
    try:
        # 2. Подключение к S3 и получение объекта
        print("Подключение к S3...")
        s3 = boto3.client(
            "s3",
            endpoint_url=S3_ENDPOINT,
            aws_access_key_id=S3_ACCESS_KEY,
            aws_secret_access_key=S3_SECRET_KEY,
        )

        response = s3.get_object(Bucket=BUCKET_NAME, Key=FILE_KEY)
        parquet_data = response["Body"].read()

        # 3. Чтение Parquet в Pandas DataFrame
        print("Чтение Parquet файла...")
        df = pd.read_parquet(BytesIO(parquet_data))

        # 4. Подключение к PostgreSQL и загрузка в схему RAW
        print("Загрузка данных в PostgreSQL (схема raw)...")
        engine = create_engine(DB_URL)

        # if_exists='append' добавит данные в существующую таблицу
        # schema='raw' указывает на целевую схему
        df.to_sql(
            name="purchases", con=engine, schema="raw", if_exists="append", index=False
        )

        print(f"Успех! Загружено строк: {len(df)}")

    except Exception as e:
        print(f"Ошибка в пайплайне: {e}")


if __name__ == "__main__":
    run_pipeline()
