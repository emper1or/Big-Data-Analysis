CREATE OR REPLACE PROCEDURE core.transform_raw_to_star()
LANGUAGE plpgsql
AS $$
BEGIN
    -- 1. Заполнение Dim_Date (извлечение уникальных дат из покупок)
    INSERT INTO core.Dim_Date (date_key, full_date, day, month, year, quarter, is_weekend)
    SELECT DISTINCT
        CAST(TO_CHAR(purchase_date, 'YYYYMMDD') AS INT),
        purchase_date::DATE,
        EXTRACT(DAY FROM purchase_date),
        EXTRACT(MONTH FROM purchase_date),
        EXTRACT(YEAR FROM purchase_date),
        EXTRACT(QUARTER FROM purchase_date),
        CASE WHEN EXTRACT(ISODOW FROM purchase_date) IN (6, 7) THEN TRUE ELSE FALSE END
    FROM raw.purchases
    ON CONFLICT (date_key) DO NOTHING;

    -- 2. Заполнение Dim_Product
    INSERT INTO core.Dim_Product (original_product_id, product_name, category_name, manufacturer_name, product_color, product_size, current_price)
    SELECT DISTINCT
        product_id, product_name, category_name, manufacturer_name, product_color, CAST(product_size AS VARCHAR), product_price
    FROM raw.purchases
    WHERE NOT EXISTS (
        SELECT 1 FROM core.Dim_Product p WHERE p.original_product_id = raw.purchases.product_id
    );

    -- 3. Заполнение Dim_Customer
    INSERT INTO core.Dim_Customer (original_customer_id, full_name, customer_addr)
    SELECT DISTINCT customer_id, customer_name, customer_addr
    FROM raw.purchases
    WHERE NOT EXISTS (
        SELECT 1 FROM core.Dim_Customer c WHERE c.original_customer_id = raw.purchases.customer_id
    );

    -- 4. Заполнение Dim_Store
    INSERT INTO core.Dim_Store (original_store_id, store_name, store_addr)
    SELECT DISTINCT store_id, store_name, store_addr
    FROM raw.purchases
    WHERE NOT EXISTS (
        SELECT 1 FROM core.Dim_Store s WHERE s.original_store_id = raw.purchases.store_id
    );

    -- 5. Заполнение Fact_Sales (сопоставление с измерениями через ключи)
    INSERT INTO core.Fact_Sales (product_key, customer_key, store_key, date_key, quantity, price_at_purchase, total_amount)
    SELECT
        p.product_key,
        c.customer_key,
        s.store_key,
        CAST(TO_CHAR(src.purchase_date, 'YYYYMMDD') AS INT),
        src.product_count,
        src.product_price,
        (src.product_count * src.product_price)
    FROM raw.purchases src
    JOIN core.Dim_Product p ON p.original_product_id = src.product_id
    JOIN core.Dim_Customer c ON c.original_customer_id = src.customer_id
    JOIN core.Dim_Store s ON s.original_store_id = src.store_id;

    COMMIT;
END;
$$;

CALL core.transform_raw_to_star();
