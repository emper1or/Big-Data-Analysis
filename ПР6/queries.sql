--1
SELECT
    toYear(date) AS year,
    round(avg(price), 2) AS avg_price
FROM uk.uk_price_paid
GROUP BY year
ORDER BY year;

--2
SELECT
    district,
    round(avg(price), 2) AS avg_price
FROM uk.uk_price_paid
WHERE town = 'LONDON'
GROUP BY district
ORDER BY avg_price ASC;

--3
SELECT
    street,
    length(street) AS name_length
FROM uk.uk_price_paid
ORDER BY name_length DESC
LIMIT 1;

--4
SELECT
    town,
    uniq(district) AS count_districts
FROM uk.uk_price_paid
GROUP BY town
ORDER BY count_districts DESC;

--5
WITH
    (SELECT max(toYear(date)) FROM uk.uk_price_paid) AS last_year
SELECT
    district,
    price,
    -- Вычисляем среднюю цену по району и вычитаем её из цены конкретной квартиры
    price - avg(price) OVER (PARTITION BY district) AS price_diff_from_avg
FROM uk.uk_price_paid
WHERE toYear(date) = last_year
  AND type = 'flat';

  --6
SELECT DISTINCT
    town
FROM uk.uk_price_paid
ORDER BY town;
