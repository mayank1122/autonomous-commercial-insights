
CREATE OR REPLACE VIEW transactions_validation AS

WITH ranked_transactions AS (
    SELECT
        t.*,
        ROW_NUMBER() OVER (
            PARTITION BY line_id
            ORDER BY raw_row_id
        ) AS row_rank
    FROM transactions_raw t
)

SELECT
    t.*,

    CASE
        WHEN t.line_id IS NULL
            OR TRIM(t.line_id) = ''
            THEN 'Missing transaction line ID'

        WHEN t.row_rank > 1
            THEN 'Duplicate transaction'

        WHEN t.quantity IS NULL
            OR t.quantity <= 0
            THEN 'Invalid quantity'

        WHEN t.selling_price IS NULL
            OR t.selling_price < 0
            THEN 'Invalid selling price'

        WHEN t.unit_cost IS NULL
            OR t.unit_cost < 0
            THEN 'Invalid unit cost'

        WHEN t.transaction_date IS NULL
            THEN 'Missing transaction date'

        WHEN s.store_id IS NULL
            THEN 'Unknown store'

        WHEN p.product_id IS NULL
            THEN 'Unknown product'

        WHEN t.category IS NULL
            OR t.category <> p.category
            THEN 'Category mismatch'

        WHEN t.revenue IS NULL
            OR ABS(
                t.revenue - t.quantity * t.selling_price
            ) > 0.01
            THEN 'Revenue mismatch'

        ELSE 'VALID'

    END AS validation_reason

FROM ranked_transactions t

LEFT JOIN stores s
    ON t.store_id = s.store_id

LEFT JOIN products p
    ON t.product_id = p.product_id;


CREATE OR REPLACE VIEW transactions_clean AS

SELECT *
FROM transactions_validation
WHERE validation_reason = 'VALID';


CREATE OR REPLACE VIEW transactions_rejected AS

SELECT *
FROM transactions_validation
WHERE validation_reason <> 'VALID';

