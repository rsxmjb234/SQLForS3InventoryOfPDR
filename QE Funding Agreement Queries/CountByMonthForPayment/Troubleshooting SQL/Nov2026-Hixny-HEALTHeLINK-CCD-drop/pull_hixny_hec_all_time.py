"""
All-time daily document counts for Hixny HEC* sources -> hixny-hec-sources-daily-all-time.csv

Business rules (rules.md):
  - one recent, complete inventory snapshot (the inventory never deletes)
  - latest versions only, no delete markers
  - real-time only: backload/ excluded; processed/ and error/ prefixes excluded
  - date = submission date in the S3 key (<AA>/<type>/YYYY/Mon/DD/...), floor 2026-03-11
  - CCD / TRN / LAB (ORU counted as LAB)
Hixny files CCDs under <AA>DOC; base_source removes that suffix so a source's data types line up.
in_verato = 1 when the AA is in the Verato export (the funding memo counts only those).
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
    cols, out, first = None, [], True
    for p in athena.get_paginator('get_query_results').paginate(QueryExecutionId=qid):
        for r in p['ResultSet']['Rows']:
            v = [d.get('VarCharValue', '') for d in r['Data']]
            if first:
                cols, first = v, False
                continue
            out.append(v)
    return cols, out, s['Statistics']['DataScannedInBytes']

today = datetime.date.today()
_, cnt, _ = q("SELECT dt, count(*) FROM pdr_inventory.pdr_inventory_prod_data_all WHERE dt >= '%s' AND bucket LIKE 'nyec-pdr-prod-hixny%%' GROUP BY dt ORDER BY dt"
              % ((today - datetime.timedelta(days=5)).strftime('%Y-%m-%d') + '-01-00'))
cnt = [(a, int(b)) for a, b in cnt]
use = cnt[0][0]
for (d0, n0), (d1, n1) in zip(cnt, cnt[1:]):
    if n1 >= 0.95 * n0:
        use = d1
print('snapshots:', cnt, '| using', use)

SQL = r"""
WITH verato AS (
    SELECT DISTINCT upper(trim(regexp_replace(assigning_authority, '\.(DUPLICATE|DUPLICATE1|DUPLICATE2|DUPLICATE3)$', ''))) AS aa_key
    FROM pdr_inventory.lookup_verato_aa WHERE upper(trim(qe)) = 'HIXNY'
),
docs AS (
    SELECT
        upper(trim(split_part(key, '/', 1))) AS source_aa,
        CASE WHEN regexp_like(lower(key), '(^|/)ccd(/|$)') THEN 'CCD'
             WHEN regexp_like(lower(key), '(^|/)trn(/|$)') THEN 'TRN'
             WHEN regexp_like(lower(key), '(^|/)(lab|oru)(/|$)') THEN 'LAB' END AS data_type,
        CAST(TRY(date_parse(regexp_extract(key, '(?i)(?:ccd|trn|lab|oru)/(\d{4}/[A-Za-z]{3}/\d{2})/', 1), '%Y/%b/%d')) AS date) AS submission_date,
        size
    FROM pdr_inventory.pdr_inventory_prod_data_all
    WHERE dt = '@DT@'
      AND bucket LIKE 'nyec-pdr-prod-hixny%'
      AND is_latest = true AND coalesce(is_delete_marker, false) = false
      AND last_modified_date >= timestamp '2026-03-11 00:00:00'
      AND NOT regexp_like(lower(key), '^(processed|error|backload)/')
      AND NOT regexp_like(lower(key), '(^|/)backload/')
      AND upper(split_part(key, '/', 1)) LIKE 'HEC%'
      AND regexp_like(lower(key), '(^|/)(ccd|trn|lab|oru)(/|$)')
)
SELECT
    CAST(d.submission_date AS varchar)                               AS submission_date,
    regexp_replace(d.source_aa, 'DOC$', '')                          AS base_source,
    d.source_aa,
    d.data_type,
    CASE WHEN v.aa_key IS NULL THEN 0 ELSE 1 END                     AS in_verato,
    count(*)                                                         AS documents,
    sum(d.size)                                                      AS total_bytes
FROM docs d
LEFT JOIN verato v ON d.source_aa = v.aa_key
WHERE d.submission_date >= DATE '2026-03-11' AND d.data_type IS NOT NULL
GROUP BY 1, 2, 3, 4, 5
ORDER BY 1, 2, 4
""".replace('@DT@', use)
cols, rows, scanned = q(SQL)
out = os.path.join(HERE, 'hixny-hec-sources-daily-all-time.csv')
with open(out, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(cols + ['inventory_snapshot'])
    for r in rows:
        w.writerow(r + [use])
print('scanned %.1f GB | %d rows -> %s' % (scanned / 1e9, len(rows), out))
