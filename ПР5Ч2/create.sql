CREATE SCHEMA IF NOT EXISTS core;

-- 1. Измерение: Продукты
CREATE TABLE IF NOT EXISTS core.Dim_Product (
    product_key SERIAL PRIMARY KEY,
    original_product_id INT,
    product_name VARCHAR(200),
    category_name VARCHAR(150),
    manufacturer_name VARCHAR(150),
    product_color VARCHAR(50),
    product_size VARCHAR(50),
    current_price NUMERIC(10,2)
);

-- 2. Измерение: Клиенты
CREATE TABLE IF NOT EXISTS core.Dim_Customer (
    customer_key SERIAL PRIMARY KEY,
    original_customer_id INT,
    full_name TEXT,
    customer_addr VARCHAR(300)
);

-- 3. Измерение: Магазины
CREATE TABLE IF NOT EXISTS core.Dim_Store (
    store_key SERIAL PRIMARY KEY,
    original_store_id INT,
    store_name VARCHAR(150),
    store_addr VARCHAR(300)
);

-- 4. Измерение: Время
CREATE TABLE IF NOT EXISTS core.Dim_Date (
    date_key INT PRIMARY KEY,
    full_date DATE,
    day INT,
    month INT,
    year INT,
    quarter INT,
    is_weekend BOOLEAN
);

-- 5. Таблица Фактов: Продажи
CREATE TABLE IF NOT EXISTS core.Fact_Sales (
    fact_id SERIAL PRIMARY KEY,
    product_key INT REFERENCES core.Dim_Product(product_key),
    customer_key INT REFERENCES core.Dim_Customer(customer_key),
    store_key INT REFERENCES core.Dim_Store(store_key),
    date_key INT REFERENCES core.Dim_Date(date_key),
    quantity INT,
    price_at_purchase NUMERIC(10,2),
    total_amount NUMERIC(12,2)
);