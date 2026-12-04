# Jira ticket (draft)

**Summary:** Hixny HEC* sources sent no CCDs to PDR from Nov 24, 1:03 PM ET to Nov 30, 9:18 AM ET

**Type:** Task  **Priority:** Medium

---

## What happened

The 104 Hixny assigning authorities (AAs) that start with `HEC` sent no documents to PDR from **Tue Nov 24, 1:03 PM ET** until **Mon Nov 30, 9:18 AM ET**. That is almost 6 days. All of their documents are CCDs. They normally send 15,000 to 30,000 CCDs a day, about 12% of Hixny's volume.

The largest are `HECG`, `HECUHS`, `HECMVHS`, `HECAMP`, `HECTSJHHC` and `HECUMU`.

| Submission day | HEC* CCDs |
|---|---|
| Mon Nov 16 | 2,033 |
| Tue Nov 17 | 63,261 |
| Wed Nov 18 to Sun Nov 22 | 7,559 to 23,444 a day |
| Mon Nov 23 | 6,977 (low) |
| Tue Nov 24 | 4,005 (last document landed 1:03 PM ET) |
| Wed Nov 25 to Sun Nov 29 | **0** |
| Mon Nov 30 | 66,905 (restarted 9:18 AM ET) |

## When it started

- **Mon Nov 23:** Volume fell to about a third of a normal Monday.
- **Tue Nov 24, early morning:** About 20 CCDs an hour, compared with about 550 an hour the day before.
- **Tue Nov 24, 1:03 PM ET:** The last document landed. Nothing arrived again until Nov 30.

## Why we think this is a real problem and not the holiday

1. **Every HEC* source stopped at the same moment and stayed at zero.** A holiday lowers volume, but it doesn't take 104 sources to exactly zero for 5 days. Sources stopping together point to a single feed or connection.
2. **It started before Thanksgiving.** Volume was already down Monday and Tuesday, and was zero on Wednesday Nov 25, a normal workday. Other Hixny sources were normal those days.
3. **The same organizations kept sending to PDR through HealtheConnections.** Several HEC* AAs match HealtheConnections AAs by name. The HealtheConnections ones sent normally every day of the gap, so the source systems were working. The break is on the path that brings these documents in through Hixny.

| Hixny AA | HealtheConnections AA | HealtheConnections CCDs, Wed Nov 25 | Hixny CCDs, Wed Nov 25 |
|---|---|---|---|
| `HECG` | `GUTHRIE` | 65,160 | 0 |
| `HECUHS` | `UHS` | 27,243 | 0 |
| `HECMVHS` | `MVHS` | 19,485 | 0 |
| `HECTSJHHC` | `SJHHC` | 17,138 | 0 |
| `HECAMP` | `AMP` | 3,615 | 0 |

4. **This is the longest of several gaps this month.** The HEC* sources also sent nothing on Tue Nov 3, Sat Nov 7, and Sat Nov 14 to Sun Nov 15. Each gap ended with an unusually large day (51,174 on Nov 4 and 63,261 on Nov 17). The same pattern happened again on Nov 30. This looks like a recurring problem, not a one-time event.

## Is it fixed?

**Flowing again, but not confirmed complete.**

- **Sending again:** CCDs resumed on Mon Nov 30 at 9:18 AM ET, and 99 of the 104 sources sent that day.
- **Five sources not back:** They are very small. All five together sent fewer than 125 CCDs in six weeks.
- **Catch-up incomplete:** Nov 30 brought 66,905 CCDs, about 3 to 4 times a normal Monday, so the delayed documents appear to be arriving. A normal Nov 24 to 29 would be roughly 80,000 to 100,000 CCDs. That is a rough estimate from the same weekdays in earlier weeks. The catch-up so far looks smaller, so some documents may still be missing.
- **Today not yet visible:** The newest inventory snapshot (Dec 1, 1 AM) only covers data through Nov 30, 7:41 PM ET.

## What we need

1. Confirm with Hixny what stopped the HEC* feed on Nov 24 and what restarted it on Nov 30.
2. Confirm whether all CCDs from Nov 24 1 PM to Nov 30 9 AM have been resent, or still need to be.
3. Find the cause of the repeated gaps (Nov 3, Nov 7, Nov 14 and 15, Nov 24 to 30) and how to prevent them.
4. Set up an alert when the HEC* sources send nothing for several hours on a weekday, so we catch the next one the same day.

## How we found it

We compared each big source's CCD, TRN and LAB volume for Nov 21 to 27 against Nov 14 to 20, using one inventory snapshot. "Big" means 10,000 or more documents in the earlier week. We flagged sources that fell more than 40% and at least 25 points more than their own QE. That second condition removes the normal Thanksgiving dip. `HECG`, `HECUHS` and `HECAMP` were flagged, and the queries below confirmed the whole HEC* group stopped.

All queries follow the PDR rules:
- They read one inventory snapshot. The inventory never deletes, so one snapshot holds everything.
- They count real-time documents only. `backload/`, `processed/` and `error/` are excluded.
- They date each document by the submission date in the S3 key, not `last_modified_date`.

About 10 GB scanned each.

### Query 1: big sources by day (how we found it)
```sql
SELECT qe, aa, dtype, d, count(*) AS n FROM (
  SELECT regexp_replace(regexp_replace(bucket, '^nyec-pdr-prod-', ''), '-part2$', '') AS qe,
         upper(split_part(key, '/', 1)) AS aa,
         CASE WHEN regexp_like(lower(key),'(^|/)ccd(/|$)') THEN 'CCD'
              WHEN regexp_like(lower(key),'(^|/)trn(/|$)') THEN 'TRN'
              WHEN regexp_like(lower(key),'(^|/)lab(/|$)') THEN 'LAB' END AS dtype,
         date_format(TRY(date_parse(regexp_extract(key, '(?i)(?:ccd|trn|lab)/(\d{4}/[A-Za-z]{3}/\d{2})/', 1), '%Y/%b/%d')), '%Y-%m-%d') AS d
  FROM pdr_inventory.pdr_inventory_prod_data_all
  WHERE dt = '2026-11-28-01-00'
    AND bucket LIKE 'nyec-pdr-prod-%'
    AND is_latest = true AND coalesce(is_delete_marker, false) = false
    AND last_modified_date >= timestamp '2026-11-07 00:00:00'
    AND NOT regexp_like(lower(key), '^(processed|error|backload)/')
    AND regexp_like(lower(key), '(^|/)(ccd|trn|lab)(/|$)')
) WHERE d BETWEEN '2026-11-07' AND '2026-11-27'
GROUP BY 1, 2, 3, 4;
```
The week-over-week comparison was then done on these daily counts.

### Query 2: HEC* CCDs per day, per source
```sql
WITH docs AS (
    SELECT
        regexp_replace(upper(split_part(key, '/', 1)), 'DOC$', '') AS source_aa,
        TRY(date_parse(regexp_extract(key, '(?i)(?:ccd|trn|lab)/(\d{4}/[A-Za-z]{3}/\d{2})/', 1), '%Y/%b/%d')) AS submission_date,
        last_modified_date
    FROM pdr_inventory.pdr_inventory_prod_data_all
    WHERE dt = '2026-12-01-01-00'
      AND bucket LIKE 'nyec-pdr-prod-hixny%'
      AND is_latest = true AND coalesce(is_delete_marker, false) = false
      AND last_modified_date >= timestamp '2026-11-01 00:00:00'
      AND NOT regexp_like(lower(key), '^(processed|error|backload)/')
      AND upper(split_part(key, '/', 1)) LIKE 'HEC%'
)
SELECT date(submission_date) AS submission_day, source_aa,
       count(*) AS documents, max(last_modified_date) AS last_landed_utc
FROM docs
WHERE submission_date >= DATE '2026-11-09'
GROUP BY 1, 2
ORDER BY 1, 3 DESC;
```

### Query 3: when each HEC* source last sent
```sql
SELECT
    regexp_replace(upper(split_part(key, '/', 1)), 'DOC$', '') AS source_aa,
    count(*) AS documents_since_nov_1,
    max(TRY(date_parse(regexp_extract(key, '(?i)(?:ccd|trn|lab)/(\d{4}/[A-Za-z]{3}/\d{2})/', 1), '%Y/%b/%d'))) AS last_submission_day,
    max(last_modified_date) AS last_landed_utc
FROM pdr_inventory.pdr_inventory_prod_data_all
WHERE dt = '2026-12-01-01-00'
  AND bucket LIKE 'nyec-pdr-prod-hixny%'
  AND is_latest = true AND coalesce(is_delete_marker, false) = false
  AND last_modified_date >= timestamp '2026-11-01 00:00:00'
  AND NOT regexp_like(lower(key), '^(processed|error|backload)/')
  AND upper(split_part(key, '/', 1)) LIKE 'HEC%'
  AND regexp_like(lower(key), '(^|/)(ccd|trn|lab)(/|$)')
GROUP BY 1
ORDER BY documents_since_nov_1 DESC;
```

To recheck later, change `dt` to a newer snapshot. Queries 2 and 3 are also saved as `hec_daily_by_source.sql` and `hec_last_document_per_source.sql`. Times in this ticket are Eastern. The `last_landed_utc` column is UTC, so subtract 5 hours.
