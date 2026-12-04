"""
Big sources that dropped sharply: last full week vs the week before.
- Inventory snapshot from 3 days ago (checked for completeness against the day before).
- Real-time documents only (CCD, TRN, LAB), dated by the submission date in the S3 key.
- Week 0 = the 7 days ending the day before the snapshot; Week 1 = the 7 days before that; Week 2 = before that.
"""
import boto3, csv, os, time, datetime
from collections import defaultdict

D = datetime.date
outdir = os.path.dirname(os.path.abspath(__file__))
athena = boto3.Session(profile_name='220065406231_pdr-nyec-program-team-PROD', region_name='us-east-1').client('athena')
BIG_WEEK = 10000        # a source is "big" if it had at least this many docs in the week before
DROP = -0.40            # flag drops worse than 40%
REL = -0.25             # ...and at least 25 points worse than its own QE (removes the holiday dip)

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

today = D.today()
snap = today - datetime.timedelta(days=3)
dt, prev_dt = snap.strftime('%Y-%m-%d') + '-01-00', (snap - datetime.timedelta(days=1)).strftime('%Y-%m-%d') + '-01-00'
end = snap - datetime.timedelta(days=1)
weeks = [[end - datetime.timedelta(days=7 * k + i) for i in range(6, -1, -1)] for k in range(3)]   # weeks[0] latest
start = weeks[2][0]
cache = os.path.join(outdir, 'daily-counts-by-source.csv')

cnt, _ = q("SELECT dt, count(*) FROM pdr_inventory.pdr_inventory_prod_data_all WHERE dt IN ('%s','%s') AND bucket LIKE 'nyec-pdr-prod-%%' GROUP BY dt" % (prev_dt, dt))
cnt = {a: int(b) for a, b in cnt}
ratio = cnt.get(dt, 0) / cnt[prev_dt] if cnt.get(prev_dt) else 0
print('snapshot %s objects %s | day before %s | ratio %.3f' % (dt, '{:,}'.format(cnt.get(dt, 0)), '{:,}'.format(cnt.get(prev_dt, 0)), ratio))
if ratio < 0.95:
    raise SystemExit('snapshot looks incomplete')

if not os.path.exists(cache) or open(os.path.join(outdir, 'snapshot.txt')).read().strip() != dt if os.path.exists(os.path.join(outdir, 'snapshot.txt')) else True:
    SQL = r"""
SELECT qe, aa, dtype, d, count(*) AS n FROM (
  SELECT regexp_replace(regexp_replace(bucket, '^nyec-pdr-prod-', ''), '-part2$', '') AS qe,
         upper(split_part(key, '/', 1)) AS aa,
         CASE WHEN regexp_like(lower(key),'(^|/)ccd(/|$)') THEN 'CCD'
              WHEN regexp_like(lower(key),'(^|/)trn(/|$)') THEN 'TRN'
              WHEN regexp_like(lower(key),'(^|/)lab(/|$)') THEN 'LAB' END AS dtype,
         date_format(TRY(date_parse(regexp_extract(key, '(?i)(?:ccd|trn|lab)/(\d{4}/[A-Za-z]{3}/\d{2})/', 1), '%Y/%b/%d')), '%Y-%m-%d') AS d
  FROM pdr_inventory.pdr_inventory_prod_data_all
  WHERE dt = '@DT@' AND bucket LIKE 'nyec-pdr-prod-%'
    AND is_latest = true AND coalesce(is_delete_marker, false) = false
    AND last_modified_date >= timestamp '@START@ 00:00:00'
    AND NOT regexp_like(lower(key), '^(processed|error|backload)/')
    AND regexp_like(lower(key), '(^|/)(ccd|trn|lab)(/|$)')
) WHERE d >= '@START@' AND d <= '@END@'
GROUP BY 1, 2, 3, 4
""".replace('@DT@', dt).replace('@START@', start.isoformat()).replace('@END@', end.isoformat())
    rows, sc = q(SQL)
    print('scanned %.1f GB, %d rows' % (sc / 1e9, len(rows)))
    with open(cache, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['qe', 'aa', 'data_type', 'date', 'docs']); w.writerows(rows)
    open(os.path.join(outdir, 'snapshot.txt'), 'w').write(dt)

ser = defaultdict(lambda: defaultdict(int))     # (qe, aa) -> date -> n
sty = defaultdict(lambda: defaultdict(int))     # (qe, aa, type) -> date -> n
qe_ser = defaultdict(lambda: defaultdict(int))
for r in csv.DictReader(open(cache, newline='', encoding='utf-8')):
    qe = 'healthelink' if r['qe'] == 'techbd' else r['qe']
    aa = r['aa']
    if qe == 'hixny' and aa.endswith('DOC') and len(aa) > 3:
        aa = aa[:-3]
    d, n = D.fromisoformat(r['date']), int(r['docs'])
    ser[(qe, aa)][d] += n; sty[(qe, aa, r['data_type'])][d] += n; qe_ser[qe][d] += n

wk = lambda s, w: sum(s.get(d, 0) for d in w)
qe_chg = {qe: (wk(s, weeks[0]) / wk(s, weeks[1]) - 1) if wk(s, weeks[1]) else 0 for qe, s in qe_ser.items()}

# names from the shared lookup
names = defaultdict(set)
QEMAP = {'healthix': 'Healthix', 'hixny': 'Hixny', 'bronx': 'Bronx RHIO', 'healtheconnections': 'HealtheConnections', 'healthelink': 'HEALTHeLINK', 'rochester': 'Rochester RHIO'}
for qe_, nm, aa_ in q("SELECT qe, hospital_name, upper(assigning_authority) FROM pdr_inventory.lookup_aa_by_data_type WHERE nullif(end_date, '') IS NULL")[0]:
    a = aa_[:-3] if qe_ == 'Hixny' and aa_.endswith('DOC') else aa_
    names[(qe_, a)].add(nm)
def name(qe, aa):
    n = names.get((QEMAP.get(qe, qe), aa), set())
    return '' if not n else (sorted(n)[0] if len(n) == 1 else '%s (+%d more)' % (sorted(n)[0], len(n) - 1))

def assess(key_ser, label_fn, rows_out):
    for key, s in key_ser.items():
        w0, w1, w2 = (wk(s, w) for w in weeks)
        if w1 < BIG_WEEK:
            continue
        chg = w0 / w1 - 1
        rel = (1 + chg) / (1 + qe_chg[key[0]]) - 1
        last4 = [s.get(d, 0) for d in weeks[0][-4:]]
        base4 = [sum(s.get(d - datetime.timedelta(days=7 * k), 0) for k in (1, 2)) / 2 for d in weeks[0][-4:]]
        zero_days = [d.strftime('%a %m-%d') for d in weeks[0] if s.get(d, 0) == 0]
        last_doc = max((d for d, n in s.items() if n > 0), default=None)
        if chg <= DROP and rel <= REL:
            rows_out.append(dict(label_fn(key), **{
                'Prior week (docs)': w1, 'Latest week (docs)': w0, 'Week before prior': w2,
                'Change vs prior week': '%+.0f%%' % (chg * 100), 'Its QE changed': '%+.0f%%' % (qe_chg[key[0]] * 100),
                'Worse than its QE by': '%+.0f pts' % (rel * 100),
                'Last 4 days (docs)': ' / '.join('{:,}'.format(x) for x in last4),
                'Same days, avg of 2 prior weeks': ' / '.join('{:,.0f}'.format(x) for x in base4),
                'Zero days in latest week': ', '.join(zero_days), 'Last dated doc': last_doc or ''}))

src_rows, type_rows = [], []
assess(ser, lambda k: {'QE': k[0], 'Source (AA)': k[1], 'Name in lookup': name(k[0], k[1])}, src_rows)
assess(sty, lambda k: {'QE': k[0], 'Source (AA)': k[1], 'Data type': k[2], 'Name in lookup': name(k[0], k[1])}, type_rows)
# drop type rows already explained by a source-level drop
src_keys = {(r['QE'], r['Source (AA)']) for r in src_rows}
type_only = [r for r in type_rows if (r['QE'], r['Source (AA)']) not in src_keys]
key = lambda r: -(r['Prior week (docs)'] - r['Latest week (docs)'])
src_rows.sort(key=key); type_only.sort(key=key)
for nm, data in (('dropped-sources.csv', src_rows), ('dropped-data-types.csv', type_only)):
    if data:
        with open(os.path.join(outdir, nm), 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys())); w.writeheader(); w.writerows(data)

big = sum(1 for s in ser.values() if wk(s, weeks[1]) >= BIG_WEEK)
print('\nweeks: latest %s..%s | prior %s..%s | before %s..%s' % (weeks[0][0], weeks[0][-1], weeks[1][0], weeks[1][-1], weeks[2][0], weeks[2][-1]))
print('QE change latest vs prior week:', {k: '%+.1f%%' % (v * 100) for k, v in sorted(qe_chg.items())})
print('big sources (>= %s docs in prior week): %d' % ('{:,}'.format(BIG_WEEK), big))
print('\nSOURCE-LEVEL DROPS (%d):' % len(src_rows))
for r in src_rows:
    print('  %-18s %-22s %-38s %9s -> %9s  %5s (QE %4s)  last4 %s | base %s | zero: %s | last %s' % (r['QE'], r['Source (AA)'][:22], r['Name in lookup'][:38],
          '{:,}'.format(r['Prior week (docs)']), '{:,}'.format(r['Latest week (docs)']), r['Change vs prior week'], r['Its QE changed'],
          r['Last 4 days (docs)'], r['Same days, avg of 2 prior weeks'], r['Zero days in latest week'], r['Last dated doc']))
print('\nDATA-TYPE-ONLY DROPS (%d):' % len(type_only))
for r in type_only:
    print('  %-18s %-22s %-4s %-30s %9s -> %9s  %5s (QE %4s)  last4 %s | base %s | last %s' % (r['QE'], r['Source (AA)'][:22], r['Data type'], r['Name in lookup'][:30],
          '{:,}'.format(r['Prior week (docs)']), '{:,}'.format(r['Latest week (docs)']), r['Change vs prior week'], r['Its QE changed'],
          r['Last 4 days (docs)'], r['Same days, avg of 2 prior weeks'], r['Last dated doc']))
