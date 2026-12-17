SELECT product, CAST(stamp AS DATE) AS day, SUM(quantity)::DOUBLE AS units,
       COUNT(*)::BIGINT AS source_row_count
FROM positive_sales
GROUP BY product, CAST(stamp AS DATE)
ORDER BY product, day
