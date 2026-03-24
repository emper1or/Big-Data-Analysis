--1
ALTER TABLE uk.uk_price_paid
    ADD PROJECTION p_aggregates
    (
        SELECT 
            town,
            district,
            toYear(date) as year,
            avg(price),
            uniq(district),
            count()
        GROUP BY town, district, year
    );

--2
ALTER TABLE uk.uk_price_paid
    ADD PROJECTION p_sorted_by_location
    (
        SELECT *
        ORDER BY town, district, date
    );