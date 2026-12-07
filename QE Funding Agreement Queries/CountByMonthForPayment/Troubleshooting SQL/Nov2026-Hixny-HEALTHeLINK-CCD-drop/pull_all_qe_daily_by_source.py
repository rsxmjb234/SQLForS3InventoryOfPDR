"""
All QEs: daily document counts by source (AA) and data type (CCD, TRN, LAB), Sep 1 to latest.
Normal business rules (rules.md): newest complete snapshot, is_latest, no delete markers,
processed/ error/ and backload/ excluded, submission date from the key, floor 2026-03-11.
Output: all-qe-daily-by-source.csv in this folder.
"""
import os, csv, time, datetime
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
cnt, _ = q("SELECT dt, count(*) FROM pdr_inventory.pdr_inventory_prod_data_all WHERE dt >= '%s' GROUP BY dt ORDER BY dt"
           % ((today - datetime.timedelta(days=5)).strftime('%Y-%m-%d') + '-01-00'))
cnt = [(a, int(b)) for a, b in cnt]
use = cnt[0][0]
for (d0, n0), (d1, n1) in zip(cnt, cnt[1:]):
    if n1 >= 0.95 * n0:
        use = d1
print('snapshots:', cnt, '| using', use, flush=True)

SQL = r"""
WITH docs AS (
    SELECT regexp_replace(regexp_replace(bucket, '^nyec-pdr-prod-', ''), '-part2$', '') AS qe,
           upper(trim(split_part(key, '/', 1))) AS aa,
           CASE WHEN regexp_like(lower(key), '(^|/)ccd(/|$)') THEN 'CCD'
                WHEN regexp_like(lower(key), '(^|/)trn(/|$)') THEN 'TRN'
                WHEN regexp_like(lower(key), '(^|/)(lab|oru)(/|$)') THEN 'LAB' END AS data_type,
           CAST(TRY(date_parse(regexp_extract(key, '(?i)(?:ccd|trn|lab|oru)/(\d{4}/[A-Za-z]{3}/\d{2})/', 1), '%Y/%b/%d')) AS date) AS d
    FROM pdr_inventory.pdr_inventory_prod_data_all
    WHERE dt = '@DT@'
      AND bucket LIKE 'nyec-pdr-prod-%'
      AND is_latest = true AND coalesce(is_delete_marker, false) = false
      AND last_modified_date >= timestamp '2026-08-01 00:00:00'
      AND NOT regexp_like(lower(key), '^(processed|error)/')
      AND NOT regexp_like(lower(key), '(^|/)backload/')
)
SELECT qe, aa, data_type, CAST(d AS varchar) AS d, count(*) AS n
FROM docs
WHERE data_type IS NOT NULL AND d >= DATE '2026-09-01'
GROUP BY 1, 2, 3, 4
""".replace('@DT@', use)
rows, scanned = q(SQL)
print('scanned %.1f GB, %d rows' % (scanned / 1e9, len(rows)), flush=True)
with open(os.path.join(HERE, 'all-qe-daily-by-source.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['qe', 'aa', 'data_type', 'submission_date', 'documents'])
    w.writerows(rows)
print('done', use, flush=True)
