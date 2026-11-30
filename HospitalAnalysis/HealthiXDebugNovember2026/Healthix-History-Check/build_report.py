"""
Healthix: sources with current data but missing or gappy history.
Outputs go to HospitalAnalysis/HealthiXDebugNovember2026/Healthix-History-Check/.
"""
import csv, os, time, datetime, json
from collections import defaultdict
import boto3

D = datetime.date
base = os.path.join(os.environ['USERPROFILE'], 'OneDrive - New York e-Health Collaborative',
                    'Documents', 'code', 'SQLForS3InventoryOfPDR')
outdir = os.path.join(base, 'HospitalAnalysis', 'HealthiXDebugNovember2026', 'Healthix-History-Check')
os.makedirs(outdir, exist_ok=True)
cache = os.path.join(outdir, 'raw-daily-counts.csv')

FLOOR = D(2026, 3, 11)
GAP_DAYS = 7          # a run of >= 7 consecutive dates with no documents is a gap
CURRENT_DAYS = 14     # "current" = a document dated within the last 14 days of data
LATE_START = FLOOR + datetime.timedelta(days=30)
DTYPES = ['CCD', 'TRN', 'LAB']

# ---- lookup: single source of truth is the S3 file (Athena table pdr_inventory.lookup_aa_by_data_type) ----
import io
_s3 = boto3.Session(profile_name='220065406231_pdr-nyec-program-team-PROD', region_name='us-east-1').client('s3')
_body = _s3.get_object(Bucket='pdr-nyec-local', Key='Lookup-AABydataType/UnifiedHospitalAALookup.csv')['Body'].read().decode('utf-8')
rows = [r for r in csv.DictReader(io.StringIO(_body, newline=''))
        if r['qe'] == 'Healthix']
hosp = {}
for r in rows:
    fid = r['nys_facility_id'].strip()
    h = hosp.setdefault(fid, {'name': r['hospital_name'].strip(), 'aas': defaultdict(set)})
    if len(r['hospital_name'].strip()) > len(h['name']):
        h['name'] = r['hospital_name'].strip()
    # long layout: one row per facility / data type / AA. An AA with an end_date is a legacy AA.
    aa = r['assigning_authority'].strip().upper()
    if aa:
        h['aas'][aa].add(r['data_type'].strip().upper() + (' legacy' if r['end_date'].strip() else ''))
all_aas = sorted({aa for h in hosp.values() for aa in h['aas']})
fac_per_aa = defaultdict(set)
for fid, h in hosp.items():
    for aa in h['aas']:
        fac_per_aa[aa].add(fid)
shared = {aa for aa, f in fac_per_aa.items() if len(f) > 1}
print('facilities', len(hosp), 'AAs', len(all_aas), 'shared AAs', sorted(shared))

# ---- query (cached) ---------------------------------------------------------
session = boto3.Session(profile_name='220065406231_pdr-nyec-program-team-PROD', region_name='us-east-1')
athena = session.client('athena')

def wait(qid):
    while True:
        s = athena.get_query_execution(QueryExecutionId=qid)
        st = s['QueryExecution']['Status']['State']
        if st in ('SUCCEEDED', 'FAILED', 'CANCELLED'):
            if st != 'SUCCEEDED':
                raise SystemExit(st + ' ' + str(s['QueryExecution']['Status'].get('StateChangeReason')))
            return s
        time.sleep(4)

today = datetime.date.today()
dt_floor = (today - datetime.timedelta(days=6)).strftime('%Y-%m-%d') + '-01-00'
if not os.path.exists(cache):
    # choose the newest COMPLETE snapshot: newest dt whose object count is >= 95% of the previous dt
    cq = athena.start_query_execution(
        QueryString="SELECT dt, count(*) AS n FROM pdr_inventory.pdr_inventory_prod_data_all WHERE dt >= '%s' AND bucket LIKE 'nyec-pdr-prod-healthix%%' GROUP BY dt ORDER BY dt" % dt_floor,
        QueryExecutionContext={'Database': 'pdr_inventory'}, ResultConfiguration={'OutputLocation': 's3://pdr-nyec-local/athena-results/'})['QueryExecutionId']
    wait(cq)
    cnt = [(r['Data'][0]['VarCharValue'], int(r['Data'][1]['VarCharValue'])) for r in athena.get_query_results(QueryExecutionId=cq)['ResultSet']['Rows'][1:]]
    print('Healthix object counts per snapshot:', cnt)
    use_dt = cnt[0][0]
    for (d0, n0), (d1, n1) in zip(cnt, cnt[1:]):
        if n1 >= 0.95 * n0:
            use_dt = d1
    print('Using snapshot', use_dt)
    open(os.path.join(outdir, 'snapshot.txt'), 'w').write(use_dt)
    aa_in = ', '.join("'%s'" % a.replace("'", "''") for a in all_aas)
    SQL = r"""
SELECT aa, dtype, lt, d, count(*) AS n FROM (
  SELECT upper(CASE WHEN lower(split_part(key,'/',1)) IN ('processed','error','backload')
                    THEN split_part(key,'/',2) ELSE split_part(key,'/',1) END) AS aa,
         CASE WHEN regexp_like(lower(key),'(^|/)ccd(/|$)') THEN 'CCD'
              WHEN regexp_like(lower(key),'(^|/)trn(/|$)') THEN 'TRN'
              WHEN regexp_like(lower(key),'(^|/)lab(/|$)') THEN 'LAB' END AS dtype,
         CASE WHEN regexp_like(lower(key),'(^|/)backload/') THEN 'B' ELSE 'R' END AS lt,
         date_format(TRY(date_parse(regexp_extract(key, '(?i)(?:ccd|trn|lab)/(\d{4}/[A-Za-z]{3}/\d{2})/', 1), '%Y/%b/%d')), '%Y-%m-%d') AS d
  FROM pdr_inventory.pdr_inventory_prod_data_all
  WHERE dt = '@USEDT@'
    AND bucket LIKE 'nyec-pdr-prod-healthix%'
    AND is_latest = true AND coalesce(is_delete_marker, false) = false
    AND last_modified_date >= timestamp '2026-03-11 00:00:00'
    AND NOT regexp_like(lower(key), '^(processed|error)/')
    AND regexp_like(lower(key), '(^|/)(ccd|trn|lab)(/|$)')
) t
WHERE aa IN (@AAS@) AND (d IS NULL OR d >= '2026-03-11')
GROUP BY 1, 2, 3, 4
""".replace('@USEDT@', use_dt).replace('@AAS@', aa_in)
    qid = athena.start_query_execution(QueryString=SQL, QueryExecutionContext={'Database': 'pdr_inventory'},
            ResultConfiguration={'OutputLocation': 's3://pdr-nyec-local/athena-results/'})['QueryExecutionId']
    s = wait(qid)
    print('Scanned GB: %.1f' % (s['QueryExecution']['Statistics']['DataScannedInBytes'] / 1e9))
    first = True
    with open(cache, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['aa', 'data_type', 'load_type', 'submission_date', 'docs'])
        for page in athena.get_paginator('get_query_results').paginate(QueryExecutionId=qid):
            for row in page['ResultSet']['Rows']:
                if first:
                    first = False
                    continue
                w.writerow([d.get('VarCharValue', '') for d in row['Data']])
snapshot = open(os.path.join(outdir, 'snapshot.txt')).read().strip()

# ---- load daily -------------------------------------------------------------
days = defaultdict(lambda: defaultdict(lambda: [0, 0]))   # (aa,dtype) -> date -> [R,B]
unparsed = defaultdict(int)
for r in csv.DictReader(open(cache, newline='', encoding='utf-8')):
    if not r['submission_date']:
        unparsed[(r['aa'], r['data_type'])] += int(r['docs'])
        continue
    d = D.fromisoformat(r['submission_date'])
    days[(r['aa'], r['data_type'])][d][0 if r['load_type'] == 'R' else 1] += int(r['docs'])

snap_date = D.fromisoformat(snapshot[:10])
DATA_END = snap_date - datetime.timedelta(days=1)          # last full day in the snapshot
WINDOW_START = DATA_END - datetime.timedelta(days=CURRENT_DAYS - 1)
print('snapshot', snapshot, 'data_end', DATA_END, 'current window starts', WINDOW_START)

def merge(keys):
    out = defaultdict(lambda: [0, 0])
    for k in keys:
        for d, (r, b) in days.get(k, {}).items():
            out[d][0] += r
            out[d][1] += b
    return out

def gaps_of(ser):
    ds = sorted(ser)
    out = []
    for a, b in zip(ds, ds[1:]):
        g = (b - a).days - 1
        if g >= GAP_DAYS:
            out.append((a + datetime.timedelta(days=1), b - datetime.timedelta(days=1), g))
    return out

def metrics(ser):
    if not ser:
        return None
    ds = sorted(ser)
    docs_r = sum(v[0] for v in ser.values()); docs_b = sum(v[1] for v in ser.values())
    hist = [d for d in ds if d < WINDOW_START]
    hist_r = sum(ser[d][0] for d in hist)
    hist_b = sum(ser[d][1] for d in hist)
    span = (ds[-1] - ds[0]).days + 1
    g = gaps_of(ser)
    rd = sorted(d for d, v in ser.items() if v[0] > 0)
    bd = sorted(d for d, v in ser.items() if v[1] > 0)
    return dict(first_r=rd[0] if rd else '', last_r=rd[-1] if rd else '', first_b=bd[0] if bd else '', last_b=bd[-1] if bd else '',
                first=ds[0], last=ds[-1], active_days=len(ds), span=span, docs=docs_r + docs_b, docs_r=docs_r, docs_b=docs_b,
                hist_docs=hist_r + hist_b, hist_r=hist_r, hist_b=hist_b,
                avg=round((docs_r + docs_b) / len(ds), 1), gaps=g,
                longest=max((x[2] for x in g), default=0),
                current=ds[-1] >= WINDOW_START)

def category(m):
    if m is None:
        return 'NO DATA FOUND'
    if not m['current']:
        return 'NOT CURRENT'
    if m['hist_docs'] == 0:
        return 'NEVER HISTORICAL'
    if m['first'] > LATE_START:
        return 'LATE START'
    if m['gaps']:
        return 'GAPS'
    return 'CONTINUOUS'

def gap_text(g, n=5):
    g = sorted(g, key=lambda x: -x[2])[:n]
    return '; '.join('%s to %s (%dd)' % (a, b, c) for a, b, c in g)

def fmt(m, pre):
    if m is None:
        return {pre + k: '' for k in ('first', 'last', 'docs', 'hist_docs', 'longest_gap_days', 'real-time first', 'real-time last', 'backload first', 'backload last')}
    return {pre + 'first': m['first'], pre + 'last': m['last'], pre + 'docs': m['docs'],
            pre + 'hist_docs': m['hist_docs'], pre + 'longest_gap_days': m['longest'],
            pre + 'real-time first': m['first_r'], pre + 'real-time last': m['last_r'],
            pre + 'backload first': m['first_b'], pre + 'backload last': m['last_b']}

# ---- source level (AA x data type) -----------------------------------------
src_rows = []
for aa in all_aas:
    for dt_ in DTYPES:
        ser = days.get((aa, dt_))
        if not ser:
            continue
        m = metrics(ser)
        users = sorted(fac_per_aa[aa])
        src_rows.append({
            'AA': aa, 'Data type': dt_, 'Category': category(m),
            'Shared AA': 'YES (%d facilities)' % len(users) if aa in shared else 'no',
            'Facilities using AA': '; '.join('%s %s' % (fid, hosp[fid]['name'][:40]) for fid in users[:6]) + (' ...' if len(users) > 6 else ''),
            'First dated': m['first'], 'Last dated': m['last'], 'Real-time first dated': m['first_r'], 'Real-time last dated': m['last_r'],
            'Backload first dated': m['first_b'], 'Backload last dated': m['last_b'], 'Active days': m['active_days'], 'Days in span': m['span'],
            'Docs total': m['docs'], 'Docs real-time': m['docs_r'], 'Docs backload': m['docs_b'],
            'Docs before current window': m['hist_docs'], 'Avg docs per active day': m['avg'],
            'Gaps >= %d days' % GAP_DAYS: len(m['gaps']), 'Longest gap (days)': m['longest'], 'Gap detail (longest 5)': gap_text(m['gaps']),
            'Undated docs (no date in key)': unparsed.get((aa, dt_), 0)})
src_rows.sort(key=lambda r: (['NEVER HISTORICAL', 'LATE START', 'GAPS', 'NOT CURRENT', 'CONTINUOUS'].index(r['Category']), r['AA'], r['Data type']))

# ---- hospital level ---------------------------------------------------------
hp_rows = []
for fid, h in sorted(hosp.items(), key=lambda kv: kv[1]['name'].upper()):
    aas = sorted(h['aas'])
    excl = [a for a in aas if a not in shared]
    shr = [a for a in aas if a in shared]
    for dt_ in DTYPES:
        expected = [a for a in aas if any(t.startswith(dt_) for t in h['aas'][a])]
        ser_all = merge([(a, dt_) for a in aas])
        if not expected and not ser_all:
            continue
        ser_x = merge([(a, dt_) for a in excl])
        ser_s = merge([(a, dt_) for a in shr])
        mx, ms, ma = metrics(ser_x), metrics(ser_s), metrics(ser_all)
        if ma is None:
            cat, ev = 'NO DATA FOUND', ''
        elif mx and mx['current']:
            cat, ev = category(mx), 'Hospital-specific AA'
        elif ms and ms['current']:
            cat = 'MIGRATED TO SHARED AA' if mx else 'SHARED AA ONLY (cannot verify hospital)'
            ev = 'Shared AA only (system-level data)'
        else:
            cat, ev = 'NOT CURRENT', 'Hospital-specific AA' if mx else 'Shared AA'
        note = ''
        if mx and mx['current'] and mx['hist_docs'] > 0 and mx['hist_r'] == 0 and mx['hist_b'] > 0:
            note = 'Historical docs are ALL backload (no real-time history). '
        if mx and mx['hist_docs'] == 0 and mx['current']:
            note += 'No docs dated before %s on hospital AAs. ' % WINDOW_START
        rec = {'Hospital': h['name'], 'NYS Facility ID': fid, 'Data type': dt_, 'Category': cat, 'Evidence': ev,
               'Expected per lookup': 'yes' if expected else 'no (found anyway)',
               'AAs examined (role)': '; '.join('%s%s [%s]' % (a, '*' if a in shared else '', '/'.join(sorted(h['aas'][a]))) for a in aas),
               'Hospital-specific AAs with data': ', '.join(a for a in excl if days.get((a, dt_))),
               'Shared AAs with data': ', '.join(a for a in shr if days.get((a, dt_)))}
        rec.update(fmt(mx, 'Specific: '))
        rec.update(fmt(ms, 'Shared: '))
        rec['Specific: gaps >=%dd' % GAP_DAYS] = len(mx['gaps']) if mx else ''
        rec['Specific: gap detail'] = gap_text(mx['gaps']) if mx else ''
        rec['Specific: avg docs/active day'] = mx['avg'] if mx else ''
        rec['Notes'] = note.strip()
        hp_rows.append(rec)
order = ['NEVER HISTORICAL', 'LATE START', 'GAPS', 'MIGRATED TO SHARED AA', 'SHARED AA ONLY (cannot verify hospital)',
         'NOT CURRENT', 'NO DATA FOUND', 'CONTINUOUS']
hp_rows.sort(key=lambda r: (order.index(r['Category']), r['Data type'], r['Hospital'].upper()))

def write(name, data):
    with open(os.path.join(outdir, name), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
        w.writeheader(); w.writerows(data)

write('hospital-level-findings.csv', hp_rows)
write('source-level-findings.csv', src_rows)

# monthly matrix by source
months = []
y, m = 2026, 3
while (y, m) <= (DATA_END.year, DATA_END.month):
    months.append('%04d-%02d' % (y, m)); m += 1
    if m == 13: y, m = y + 1, 1
mrows = []
for (aa, dt_), ser in sorted(days.items()):
    c = defaultdict(int)
    for d, (r_, b_) in ser.items():
        c[d.strftime('%Y-%m')] += r_ + b_
    rec = {'AA': aa, 'Data type': dt_, 'Shared AA': 'YES' if aa in shared else 'no'}
    rec.update({k: c.get(k, 0) for k in months})
    mrows.append(rec)
write('source-monthly-counts.csv', mrows)

# ---- console summary --------------------------------------------------------
from collections import Counter
print('\nSOURCE LEVEL (AA x type):', len(src_rows))
for k, v in Counter(r['Category'] for r in src_rows).most_common(): print('  %-18s %d' % (k, v))
print('\nHOSPITAL LEVEL (hospital x type):', len(hp_rows))
for dt_ in DTYPES:
    print(' ', dt_, dict(Counter(r['Category'] for r in hp_rows if r['Data type'] == dt_)))
for cat in ('NEVER HISTORICAL', 'LATE START', 'GAPS'):
    print('\n== %s (hospital level) ==' % cat)
    for r in hp_rows:
        if r['Category'] == cat:
            print('  %-40s %-4s %-5s first %s last %s docs %s hist %s gaps %s | %s %s' % (r['Hospital'][:40], r['Data type'], r['NYS Facility ID'],
                  r['Specific: first'], r['Specific: last'], r['Specific: docs'], r['Specific: hist_docs'], r['Specific: gaps >=%dd' % GAP_DAYS], r['Specific: gap detail'][:90], r['Notes']))
print('\n== SOURCE level non-continuous current ==')
for r in src_rows:
    if r['Category'] in ('NEVER HISTORICAL', 'LATE START', 'GAPS'):
        print('  %-14s %-4s %-17s shared=%-5s first %s last %s docs %s longest gap %s' % (r['AA'], r['Data type'], r['Category'], r['Shared AA'][:3], r['First dated'], r['Last dated'], r['Docs total'], r['Longest gap (days)']))
print('\n== MIGRATED / SHARED ONLY / NOT CURRENT / NO DATA (hospital level) ==')
for r in hp_rows:
    if r['Category'] in ('MIGRATED TO SHARED AA', 'SHARED AA ONLY (cannot verify hospital)', 'NOT CURRENT', 'NO DATA FOUND'):
        print('  %-40s %-4s %-38s own %s..%s | shared %s' % (r['Hospital'][:40], r['Data type'], r['Category'][:38], r['Specific: first'], r['Specific: last'], r['Shared AAs with data']))
