-- Idempotent demo data for MCP Inspector (use customer_id = 1, not 0).
-- Safe to run after Pagila load and Alembic migrations (streaming_subscription exists).

INSERT INTO streaming_subscription
    (customer_id, plan_name, status, start_date, end_date, auto_renew)
SELECT 1, 'Premium Monthly', 'active', CURRENT_DATE,
       CURRENT_DATE + INTERVAL '365 days', true
WHERE EXISTS (SELECT 1 FROM customer WHERE customer_id = 1)
  AND NOT EXISTS (
    SELECT 1 FROM streaming_subscription WHERE customer_id = 1
  );

-- If Pagila rentals are missing for customer 1, insert a few recognizable titles.
INSERT INTO rental (rental_date, inventory_id, customer_id, return_date, staff_id, last_update)
SELECT
    NOW() - (picks.rn || ' days')::interval,
    picks.inventory_id,
    1,
    NULL,
    1,
    NOW()
FROM (
    SELECT i.inventory_id, ROW_NUMBER() OVER (ORDER BY f.film_id) AS rn
    FROM inventory i
    INNER JOIN film f ON f.film_id = i.film_id
    WHERE i.store_id = 1
    ORDER BY f.film_id
    LIMIT 5
) AS picks
WHERE EXISTS (SELECT 1 FROM customer WHERE customer_id = 1)
  AND NOT EXISTS (SELECT 1 FROM rental WHERE customer_id = 1);
