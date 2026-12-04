/*
Hixny HEC* sources: when did each source last send a real-time document?

Same rules as hec_daily_by_source.sql: one snapshot, real-time only, DOC suffix removed.
Sources whose last_submission_day is well before the snapshot have stopped.
Cost: about 10 GB scanned.
*/
SELECT
    regexp_replace(upper(split_part(key, '/', 1)), 'DOC$', '')                AS source_aa,
    count(*)                                                                   AS documents_since_nov_1,
    max(TRY(date_parse(regexp_extract(key, '(?i)(?:ccd|trn|lab)/(\d{4}/[A-Za-z]{3}/\d{2})/', 1), '%Y/%b/%d'))) AS last_submission_day,
    max(last_modified_date)                                                    AS last_landed_utc
FROM pdr_inventory.pdr_inventory_prod_data_all
WHERE dt = '2026-12-01-01-00'                           -- << a recent, complete snapshot
  AND bucket LIKE 'nyec-pdr-prod-hixny%'
  AND is_latest = true
  AND coalesce(is_delete_marker, false) = false
  AND last_modified_date >= timestamp '2026-11-01 00:00:00'
  AND NOT regexp_like(lower(key), '^(processed|error|backload)/')
  AND upper(split_part(key, '/', 1)) LIKE 'HEC%'
  AND regexp_like(lower(key), '(^|/)(ccd|trn|lab)(/|$)')
GROUP BY 1
ORDER BY documents_since_nov_1 DESC;
