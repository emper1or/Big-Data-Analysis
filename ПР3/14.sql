SELECT pr.product_name, m.manufacturer_name
FROM Purchase p
JOIN Store s ON p.store_id = s.store_id
JOIN Purchase_Item pi ON p.purchase_id = pi.purchase_id
JOIN Product pr ON pi.product_id = pr.product_id
JOIN Manufacturer m ON pr.manufacturer_id = m.manufacturer_id
WHERE s.store_addr ILIKE '%Мира 25%'
  AND p.delivery_date BETWEEN DATE '2021-06-01' AND DATE '2021-08-31';
