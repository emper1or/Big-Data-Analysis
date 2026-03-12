import clickhouse_connect
from clickhouse_connect.driver.exceptions import ClickHouseError

def test_connection():
    try:
        # Ваши учетные данные
        client = clickhouse_connect.get_client(
            host='localhost',
            port=8123,
            username='student',
            password='12345',
            database='uk'
        )

        # Проверка связи
        server_version = client.command('SELECT version()')
        print("✅ Подключение успешно!")
        print(f"Версия сервера ClickHouse: {server_version}")

        # Проверка наличия таблицы
        table_exists = client.command("EXISTS TABLE uk.uk_price_paid")
        if table_exists:
            print("✅ Таблица 'uk_price_paid' найдена.")
        else:
            print("⚠️ База доступна, но таблица 'uk_price_paid' не найдена.")

    except ClickHouseError as e:
        print(f"❌ Ошибка подключения: {e}")
    except Exception as e:
        print(f"❌ Произошла непредвиденная ошибка: {e}")
    finally:
        if 'client' in locals():
            client.close()

if __name__ == "__main__":
    test_connection()
