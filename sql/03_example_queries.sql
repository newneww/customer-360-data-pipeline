-- Step 9: example questions an analyst can answer with the views. Run one at a time.

-- 1. How many customers buy in each combination of channels?
SELECT channel_mix, customers
FROM customer360.customer_channel_summary
ORDER BY customers DESC;

-- 2. Credit customers in Bangkok who also walk in at a branch: who should sales call first?
SELECT customer_id, name, phone, channel_mix
FROM customer360.dim_customer
WHERE in_erp AND in_pos
  AND province = 'กรุงเทพมหานคร'
ORDER BY last_seen DESC, customer_id
LIMIT 20;

-- 3. Which provinces have the highest share of multi-channel customers?
SELECT province, customers, multi_channel_customers, multi_channel_share
FROM customer360.province_summary
ORDER BY multi_channel_share DESC, customers DESC, province;

-- 4. Duplicate credit accounts to check before approving more credit.
SELECT customer_id, name, tax_id, erp_accounts
FROM customer360.duplicate_erp_accounts
ORDER BY erp_accounts DESC, customer_id;

-- 5. Look up one customer from any system's own ID (here an ERP code).
SELECT x.source, x.source_id, x.name_raw, d.customer_id, d.name, d.phone, d.channel_mix
FROM customer360.customer_xref AS x
JOIN customer360.dim_customer AS d ON d.customer_id = x.customer_id
WHERE x.customer_id = (SELECT customer_id FROM customer360.customer_xref WHERE source_id = 'ERP100000');
