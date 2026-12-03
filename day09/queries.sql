-- Запрос 1: выручка по категориям за одну точную дату.
-- Ожидаемый индекс: idx_sales_sale_date.
SELECT category, SUM(revenue) AS revenue
FROM sales
WHERE sale_date = '2025-12-31'
GROUP BY category
ORDER BY revenue DESC;

-- Запрос 2: выручка по каналу и региону Алматы.
-- Ожидаемые индексы: idx_sales_region и idx_sales_region_channel.
SELECT channel, SUM(revenue) AS revenue
FROM sales
WHERE region = 'Алматы' AND channel = 'Онлайн'
GROUP BY channel
ORDER BY revenue DESC;
