-- ============================================================
-- 7.sql
-- ============================================================
SELECT DISTINCT
	S.STORE_ADDR
FROM
	FACT_SALES F
	JOIN DIM_STORE S ON F.STORE_KEY = S.STORE_KEY
	JOIN DIM_PRODUCT P ON F.PRODUCT_KEY = P.PRODUCT_KEY
WHERE
	P.MANUFACTURER_NAME = 'Samsung';

-- ===========================================================
-- 11.sql
-- ============================================================
SELECT
	P.PRODUCT_NAME,
	SUM(F.QUANTITY) AS TOTAL_DELIVERED
FROM
	FACT_SALES F
	JOIN DIM_PRODUCT P ON F.PRODUCT_KEY = P.PRODUCT_KEY
GROUP BY
	P.PRODUCT_NAME
ORDER BY
	P.PRODUCT_NAME DESC;

-- ============================================================
-- 14.sql
-- ============================================================
SELECT
	P.PRODUCT_NAME,
	P.MANUFACTURER_NAME
FROM
	FACT_SALES F
	JOIN DIM_PRODUCT P ON F.PRODUCT_KEY = P.PRODUCT_KEY
	JOIN DIM_STORE S ON F.STORE_KEY = S.STORE_KEY
	JOIN DIM_DATE D ON F.DATE_KEY = D.DATE_KEY
WHERE
	S.STORE_ADDR ILIKE '%Оптиков%'
	AND D.FULL_DATE BETWEEN '2021-06-01' AND '2021-08-31';

-- ============================================================
-- 16.sql
-- ============================================================
SELECT
	P.MANUFACTURER_NAME,
	SUM(F.QUANTITY) AS TOTAL_SOLD
FROM
	FACT_SALES F
	JOIN DIM_PRODUCT P ON F.PRODUCT_KEY = P.PRODUCT_KEY
GROUP BY
	P.MANUFACTURER_NAME
ORDER BY
	TOTAL_SOLD DESC;