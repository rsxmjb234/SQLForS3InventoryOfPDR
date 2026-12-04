/*
Hixny HEC* sources: documents per day, per source, per data type.

Why: the HEC* sources in the Hixny bucket stopped sending around 2026-11-24.
This query shows each HEC* assigning authority (AA) by submission day.

How it works
- Reads ONE inventory snapshot (the inventory never deletes, so one recent snapshot
  holds every document). Set the dt value below to a recent, complete snapshot.
- Real-time documents only: backload/, processed/ and error/ prefixes are excluded.
- The day is the submission date in the S3 key (<AA>/<type>/YYYY/Mon/DD/HH/...),
  not last_modified_date, which S3 rewrites can reset.
- Hixny files CCDs under <AA>DOC, so the DOC suffix is removed to group CCDs with
  the source's TRN and LAB.

Cost: about 10 GB scanned for one snapshot.
*/
WITH docs AS (
    SELECT
        regexp_replace(upper(split_part(key, '/', 1)), 'DOC$', '')            AS source_aa,
        CASE
            WHEN regexp_like(lower(key), '(^|/)ccd(/|$)') THEN 'CCD'
            WHEN regexp_like(lower(key), '(^|/)trn(/|$)') THEN 'TRN'
            WHEN regexp_like(lower(key), '(^|/)lab(/|$)') THEN 'LAB'
            ELSE 'OTHER'
        END                                                                    AS data_type,
        TRY(date_parse(regexp_extract(key, '(?i)(?:ccd|trn|lab)/(\d{4}/[A-Za-z]{3}/\d{2})/', 1), '%Y/%b/%d')) AS submission_date,
        last_modified_date
    FROM pdr_inventory.pdr_inventory_prod_data_all
    WHERE dt = '2026-12-01-01-00'                       -- << a recent, complete snapshot
      AND bucket LIKE 'nyec-pdr-prod-hixny%'
      AND is_latest = true
      AND coalesce(is_delete_marker, false) = false
      AND last_modified_date >= timestamp '2026-11-01 00:00:00'   -- scan reducer
      AND NOT regexp_like(lower(key), '^(processed|error|backload)/')
      AND upper(split_part(key, '/', 1)) LIKE 'HEC%'
)
SELECT
    date(submission_date)          AS submission_day,
    source_aa,
    data_type,
    count(*)                       AS documents,
    max(last_modified_date)        AS last_landed_utc
FROM docs
WHERE submission_date >= DATE '2026-11-09'
GROUP BY 1, 2, 3
ORDER BY 1, 4 DESC;
