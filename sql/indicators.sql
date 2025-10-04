-- 1. Receita Total de Vendas
SELECT 
    TO_CHAR(SUM(total_due), 'L999,999,999.99') as total_revenue
FROM fact_sales;

-- 2. Quantidade de Pedidos
SELECT 
    COUNT(DISTINCT sales_order_number) as total_orders
FROM fact_sales;

-- 3. Ticket Médio
SELECT 
    TO_CHAR(AVG(total_due), 'L999,999.99') as average_ticket
FROM fact_sales;

-- 4. Crescimento Mensal de Vendas
WITH monthly_sales AS (
    SELECT 
        d.year,
        d.month_number,
        d.month_name,
        SUM(f.total_due) as monthly_revenue,
        LAG(SUM(f.total_due)) OVER (ORDER BY d.year, d.month_number) as previous_month_revenue
    FROM fact_sales f
    JOIN dim_date d ON f.order_date_key = d.date_key
    GROUP BY d.year, d.month_number, d.month_name
)
SELECT 
    year,
    month_name,
    TO_CHAR(monthly_revenue, 'L999,999.99') as revenue,
    CASE 
        WHEN previous_month_revenue IS NOT NULL THEN
            TO_CHAR(((monthly_revenue - previous_month_revenue) / previous_month_revenue * 100), '999.99%')
        ELSE 'N/A'
    END as growth_rate
FROM monthly_sales
ORDER BY year, month_number;

-- 5. Top 10 Produtos Mais Vendidos
SELECT 
    p.product_name,
    SUM(f.order_quantity) as total_quantity,
    TO_CHAR(SUM(f.line_total), 'L999,999.99') as total_revenue
FROM fact_sales f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.product_name
ORDER BY total_quantity DESC
LIMIT 10;

-- 6. Vendas por Categoria de Produto
SELECT 
    p.product_category,
    TO_CHAR(SUM(f.total_due), 'L999,999.99') as category_revenue,
    ROUND((SUM(f.total_due) / (SELECT SUM(total_due) FROM fact_sales)) * 100, 2) as percentage
FROM fact_sales f
JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.product_category
ORDER BY category_revenue DESC;

-- 7. Vendas por Território
SELECT 
    t.territory_name,
    t.region_group,
    TO_CHAR(SUM(f.total_due), 'L999,999.99') as territory_revenue
FROM fact_sales f
JOIN dim_territory t ON f.territory_key = t.territory_key
GROUP BY t.territory_name, t.region_group
ORDER BY territory_revenue DESC;

-- 8. Clientes Mais Valiosos
SELECT 
    c.customer_name,
    c.company_name,
    COUNT(DISTINCT f.sales_order_number) as order_count,
    TO_CHAR(SUM(f.total_due), 'L999,999.99') as total_spent
FROM fact_sales f
JOIN dim_customer c ON f.customer_key = c.customer_key
GROUP BY c.customer_name, c.company_name
ORDER BY total_spent DESC
LIMIT 10;

-- 9. Tempo Médio de Entrega
SELECT 
    TO_CHAR(AVG(ship_date - CAST(d.full_date as DATE)), '999.99') as avg_delivery_days
FROM fact_sales f
JOIN dim_date d ON f.order_date_key = d.date_key
WHERE f.ship_date IS NOT NULL;

-- 10. Taxa de Cancelamento
SELECT 
    COUNT(*) as total_orders,
    SUM(CASE WHEN order_status = 6 THEN 1 ELSE 0 END) as cancelled_orders,
    ROUND((SUM(CASE WHEN order_status = 6 THEN 1 ELSE 0 END)::decimal / COUNT(*)::decimal) * 100, 2) as cancellation_rate
FROM fact_sales;