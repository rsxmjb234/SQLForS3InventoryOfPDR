"""
November 2026 volume SLA follow-up: Hixny and HEALTHeLINK (techbd bucket) CCDs by source and day.
Counts exactly like Monthly-VolumneByQEByDataType.sql:
  - one recent complete snapshot; backload excluded; processed/ and error/ copies counted once
    (prefix removed, DISTINCT on bucket + canonical key); dated by the submission date in the key;
  - every source is returned with an in_verato flag. The memo counts only in_verato = 1.
Output: daily-ccd-by-source.csv in this folder.
"""
import os, sys, csv, time, datetime
import boto3

HERE = os.path.dirname(os.path.abspath(__file__))
athena = boto3.Session(profile_name='220065406231_pdr-nyec-program-team-PROD', region_name='us-east-1').client('athena')

def q(sql):
    qid = athena.start_query_execution(QueryString=sql, QueryExecutionContext={'Database': 'pdr_inventory'},
            ResultConfiguration={'OutputLocation': 's3://pdr-nyec-local/athena-results/'})['QueryExecutionId']
    while True:
        s = athena.get_query_execution(QueryExecutionId=qid)['QueryExecution']
        if s['Status']['State'] in ('SUCCEEDED', 'FAILED', 'CANCELLED'):
            break
        time.sleep(3)
    if s['Status']['State'] != 'SUCCEEDED':
        raise SystemExit('FAILED: ' + str(s['Status'].get('StateChangeReason')))
    out, first = [], True
    for p in athena.get_paginator('get_query_results').paginate(QueryExecutionId=qid):
        for r in p['ResultSet']['Rows']:
            if first:
                first = False
                continue
            out.append([d.get('VarCharValue', '') for d in r['Data']])
    return out, s['Statistics']['DataScannedInBytes']

today = datetime.date.today()
cnt, _ = q("SELECT dt, count(*) FROM pdr_inventory.pdr_inventory_prod_data_all WHERE dt >= '%s' AND bucket LIKE 'nyec-pdr-prod-hixny%%' GROUP BY dt ORDER BY dt"
           % ((today - datetime.timedelta(days=5)).strftime('%Y-%m-%d') + '-01-00'))
cnt = [(a, int(b)) for a, b in cnt]
use = cnt[0][0]
for (d0, n0), (d1, n1) in zip(cnt, cnt[1:]):
    if n1 >= 0.95 * n0:
        use = d1
print('snapshots (hixny objects):', cnt, '| using', use)

SQL = r"""
WITH qe_name_map AS (
    SELECT pdr_name, verato_name FROM (VALUES ('hixny', 'HIXNY'), ('techbd', 'TXD'), ('healthelink', 'HEALTHELINK')) AS t(pdr_name, verato_name)
),
verato_norm AS (
    SELECT DISTINCT lower(m.pdr_name) AS pdr_qe,
           upper(trim(regexp_replace(v.assigning_authority, '\.(DUPLICATE|DUPLICATE1|DUPLICATE2|DUPLICATE3)$', ''))) AS aa_key
    FROM pdr_inventory.lookup_verato_aa v
    JOIN qe_name_map m ON upper(trim(v.qe)) = upper(m.verato_name)
),
docs AS (
    SELECT DISTINCT
        i.bucket,
        regexp_replace(regexp_replace(i.bucket, '^nyec-pdr-prod-', ''), '-part2$', '') AS qe,
        regexp_replace(i.key, '(?i)^(processed|error)/', '') AS canonical_key
    FROM pdr_inventory.pdr_inventory_prod_data_all i
    WHERE i.dt = '@DT@'
      AND (i.bucket LIKE 'nyec-pdr-prod-hixny%' OR i.bucket LIKE 'nyec-pdr-prod-techbd%')
      AND i.is_latest = true AND coalesce(i.is_delete_marker, false) = false
      AND i.last_modified_date >= timestamp '2026-03-11 00:00:00'
      AND NOT regexp_like(lower(i.key), '(^|/)backload/')
      AND regexp_like(lower(i.key), '(^|/)ccd(/|$)')
),
parsed AS (
    SELECT qe,
           upper(trim(split_part(canonical_key, '/', 1))) AS aa,
           CAST(TRY(date_parse(regexp_extract(canonical_key, '(?i)ccd/(\d{4}/[A-Za-z]{3}/\d{2})/', 1), '%Y/%b/%d')) AS date) AS d
    FROM docs
)
SELECT p.qe, p.aa, CASE WHEN v.aa_key IS NULL THEN 0 ELSE 1 END AS in_verato, CAST(p.d AS varchar) AS d, count(*) AS n
FROM parsed p
LEFT JOIN verato_norm v ON p.qe = v.pdr_qe AND p.aa = v.aa_key
WHERE p.d >= DATE '2026-07-01' AND p.d < DATE '2026-12-01'
GROUP BY 1, 2, 3, 4
""".replace('@DT@', use)
rows, scanned = q(SQL)
print('scanned %.1f GB, %d rows' % (scanned / 1e9, len(rows)))
with open(os.path.join(HERE, 'daily-ccd-by-source.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['qe', 'aa', 'in_verato', 'submission_date', 'ccds'])
    w.writerows(rows)
open(os.path.join(HERE, 'snapshot.txt'), 'w').write(use)
print('wrote daily-ccd-by-source.csv')
