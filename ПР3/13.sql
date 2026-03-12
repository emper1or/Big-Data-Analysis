SELECT category_name
FROM Category
WHERE category_id NOT IN (
    SELECT DISTINCT category_id
    FROM Product
    WHERE manufacturer_id = (
        SELECT manufacturer_id
        FROM Manufacturer
        WHERE manufacturer_name = 'Samsung'
    )
);
