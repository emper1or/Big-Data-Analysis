-- ============================================================
-- 1.sql
-- ============================================================
SELECT
	*
FROM
	PRODUCT
WHERE
	PRODUCT_PRICE = (
		SELECT
			MAX(PRODUCT_PRICE)
		FROM
			PRODUCT
	)
	OR PRODUCT_PRICE = (
		SELECT
			MIN(PRODUCT_PRICE)
		FROM
			PRODUCT
	);

-- ============================================================
--  2.sql
-- ============================================================
SELECT
	SUM(PI.PRODUCT_COUNT) AS TOTAL_PRODUCTS_DELIVERED
FROM
	PURCHASE_ITEM PI
	JOIN PURCHASE P ON PI.PURCHASE_ID = P.PURCHASE_ID
WHERE
	P.DELIVERY_DATE BETWEEN DATE '2021-05-05' AND CURRENT_DATE;

-- ============================================================
-- 3.sql
-- ============================================================
SELECT
	MANUFACTURER_NAME
FROM
	MANUFACTURER
WHERE
	UPPER(MANUFACTURER_NAME) LIKE 'S_M%P';

-- ============================================================
-- 4.sql
-- ============================================================
SELECT
	PRODUCT_NAME
FROM
	(
		SELECT
			PRODUCT_NAME
		FROM
			PRODUCT
		ORDER BY
			LENGTH(PRODUCT_NAME) DESC
		LIMIT
			3
	) T
ORDER BY
	PRODUCT_NAME;

-- ============================================================
-- 5.sql
-- ============================================================
SELECT DISTINCT
	P.PRODUCT_NAME
FROM
	PRODUCT P
	JOIN PRICE_HISTORY PH ON P.PRODUCT_ID = PH.PRODUCT_ID
WHERE
	PH.DATE_PRICE_CHANGE >= DATE_TRUNC('year', CURRENT_DATE) + INTERVAL '10 months';

-- ============================================================
-- 6.sql
-- ============================================================
SELECT
	CATEGORY_NAME
FROM
	CATEGORY
WHERE
	CATEGORY_ID IN (
		SELECT DISTINCT
			CATEGORY_ID
		FROM
			PRODUCT
		WHERE
			MANUFACTURER_ID = (
				SELECT
					MANUFACTURER_ID
				FROM
					MANUFACTURER
				WHERE
					MANUFACTURER_NAME = 'Bosh Electronics'
			)
	);

-- ============================================================
-- 7.sql
-- ============================================================
SELECT DISTINCT
	STORE_ADDR
FROM
	STORE
WHERE
	STORE_ID IN (
		SELECT
			P.STORE_ID
		FROM
			PURCHASE P
			JOIN PURCHASE_ITEM PI ON P.PURCHASE_ID = PI.PURCHASE_ID
			JOIN PRODUCT PR ON PI.PRODUCT_ID = PR.PRODUCT_ID
		WHERE
			PR.MANUFACTURER_ID = (
				SELECT
					MANUFACTURER_ID
				FROM
					MANUFACTURER
				WHERE
					MANUFACTURER_NAME = 'Samsung Corp'
			)
	);

-- ============================================================
-- 8.sql
-- ============================================================
SELECT
	C.CUSTOMER_ID,
	PN.LAST_NAME,
	PN.FIRST_NAME,
	PN.MIDDLE_NAME
FROM
	CUSTOMER C
	JOIN PERSON_NAME PN ON C.PERSON_NAME_ID = PN.PERSON_NAME_ID
WHERE
	LENGTH(PN.LAST_NAME) = (
		SELECT
			MAX(LENGTH(LAST_NAME))
		FROM
			PERSON_NAME
	);

-- ============================================================
-- 9.sql
-- ============================================================
WITH
	PURCHASE_SUMS AS (
		SELECT
			P.PURCHASE_ID,
			SUM(PI.PRODUCT_COUNT * PI.PRICE_AT_PURCHASE) AS TOTAL_SUM
		FROM
			PURCHASE P
			JOIN PURCHASE_ITEM PI ON P.PURCHASE_ID = PI.PURCHASE_ID
		GROUP BY
			P.PURCHASE_ID
	)
SELECT
	*
FROM
	PURCHASE_SUMS
WHERE
	TOTAL_SUM = (
		SELECT
			MAX(TOTAL_SUM)
		FROM
			PURCHASE_SUMS
	)
	OR TOTAL_SUM = (
		SELECT
			MIN(TOTAL_SUM)
		FROM
			PURCHASE_SUMS
	);

-- ============================================================
-- 10.sql
-- ============================================================
SELECT
	PN.FIRST_NAME,
	COUNT(*) AS COUNT_CUSTOMERS
FROM
	CUSTOMER C
	JOIN PERSON_NAME PN ON C.PERSON_NAME_ID = PN.PERSON_NAME_ID
GROUP BY
	PN.FIRST_NAME
HAVING
	COUNT(*) > 1;

-- ============================================================
-- 11.sql
-- ============================================================
SELECT
	PR.PRODUCT_NAME,
	SUM(PI.PRODUCT_COUNT) AS TOTAL_DELIVERED
FROM
	PURCHASE_ITEM PI
	JOIN PRODUCT PR ON PI.PRODUCT_ID = PR.PRODUCT_ID
GROUP BY
	PR.PRODUCT_NAME
ORDER BY
	PR.PRODUCT_NAME DESC;

-- ============================================================
-- 12.sql
-- ============================================================
SELECT
	PN.LAST_NAME || ' ' || PN.FIRST_NAME || ' ' || COALESCE(PN.MIDDLE_NAME, '') AS FULL_NAME,
	SUM(PI.PRODUCT_COUNT) AS TOTAL_ITEMS
FROM
	CUSTOMER C
	JOIN PERSON_NAME PN ON C.PERSON_NAME_ID = PN.PERSON_NAME_ID
	JOIN PURCHASE P ON C.CUSTOMER_ID = P.CUSTOMER_ID
	JOIN PURCHASE_ITEM PI ON P.PURCHASE_ID = PI.PURCHASE_ID
WHERE
	P.PURCHASE_DATE >= DATE_TRUNC('year', CURRENT_DATE) + INTERVAL '2 months'
GROUP BY
	PN.LAST_NAME,
	PN.FIRST_NAME,
	PN.MIDDLE_NAME
HAVING
	SUM(PI.PRODUCT_COUNT) > 10;

-- ============================================================
-- 13.sql
-- ============================================================
SELECT
	CATEGORY_NAME
FROM
	CATEGORY
WHERE
	CATEGORY_ID NOT IN (
		SELECT DISTINCT
			CATEGORY_ID
		FROM
			PRODUCT
		WHERE
			MANUFACTURER_ID = (
				SELECT
					MANUFACTURER_ID
				FROM
					MANUFACTURER
				WHERE
					MANUFACTURER_NAME = 'Samsung Corp'
			)
	);

-- ============================================================
-- 14.sql
-- ============================================================
SELECT
	PR.PRODUCT_NAME,
	M.MANUFACTURER_NAME
FROM
	PURCHASE P
	JOIN STORE S ON P.STORE_ID = S.STORE_ID
	JOIN PURCHASE_ITEM PI ON P.PURCHASE_ID = PI.PURCHASE_ID
	JOIN PRODUCT PR ON PI.PRODUCT_ID = PR.PRODUCT_ID
	JOIN MANUFACTURER M ON PR.MANUFACTURER_ID = M.MANUFACTURER_ID
WHERE
	S.STORE_ADDR ILIKE '%Мира 25%'
	AND P.DELIVERY_DATE BETWEEN DATE '2021-06-01' AND DATE  '2021-08-31';

-- ============================================================
-- 15.sql
-- ============================================================
SELECT
	PR.PRODUCT_NAME,
	SUM(PI.PRODUCT_COUNT * PI.PRICE_AT_PURCHASE) AS TOTAL_SALES
FROM
	PURCHASE_ITEM PI
	JOIN PRODUCT PR ON PI.PRODUCT_ID = PR.PRODUCT_ID
GROUP BY
	PR.PRODUCT_NAME
ORDER BY
	TOTAL_SALES DESC;

-- ============================================================
-- 16.sql
-- ============================================================
SELECT
	M.MANUFACTURER_NAME,
	SUM(PI.PRODUCT_COUNT) AS TOTAL_SOLD
FROM
	PURCHASE_ITEM PI
	JOIN PRODUCT PR ON PI.PRODUCT_ID = PR.PRODUCT_ID
	JOIN MANUFACTURER M ON PR.MANUFACTURER_ID = M.MANUFACTURER_ID
GROUP BY
	M.MANUFACTURER_NAME
ORDER BY
	TOTAL_SOLD DESC;

-- ============================================================
-- 17.sql
-- ============================================================
SELECT
	S.STORE_NAME,
	SUM(PI.PRODUCT_COUNT) AS TOTAL_SOLD
FROM
	STORE S
	JOIN PURCHASE P ON S.STORE_ID = P.STORE_ID
	JOIN PURCHASE_ITEM PI ON P.PURCHASE_ID = PI.PURCHASE_ID
GROUP BY
	S.STORE_NAME
ORDER BY
	TOTAL_SOLD DESC;