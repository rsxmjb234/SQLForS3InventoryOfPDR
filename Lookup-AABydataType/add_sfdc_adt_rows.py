"""Add Salesforce hospital AAs that the global lookup does not have yet. Deletes and changes nothing.
Usage: python _add_sfdc_aas.py            (dry run)
       python _add_sfdc_aas.py --apply    (back up, write, verify)
Rules for the data types of an added AA:
  - Healthix: the Salesforce code is the hospital's own AA -> ADT; also CCD if the facility has no CCD AA in the lookup.
  - Hixny:    ADT, TRN, LAB on the code and CCD on <code>DOC (Hixny files CCDs under <AA>DOC).
  - Others:   CCD, TRN, LAB and ADT on the code (same AA for every type).
  - Active code -> no end_date. Inactive code -> end_date = Salesforce Code Deactivation Date.
"""
import boto3, csv, io, sys, hashlib, time, datetime
from collections import Counter, defaultdict
APPLY = '--apply' in sys.argv
sess = boto3.Session(profile_name='220065406231_pdr-nyec-program-team-PROD', region_name='us-east-1')
s3, athena = sess.client('s3'), sess.client('athena')
B = 'pdr-nyec-local'
LK = 'Lookup-AABydataType/UnifiedHospitalAALookup.csv'
SF = 'Lookup-Hospital assigning Authorities/AA Code Report_with_SCALER_SIZE.csv'
BACKUP = 'Lookup-AABydataType-BACKUPS/UnifiedHospitalAALookup.BEFORE-SFDC-20261203-ADDS-%s.csv' % datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
FIELDS = ['qe', 'hospital_name', 'nys_facility_id', 'data_type', 'assigning_authority', 'start_date', 'end_date']

obj = s3.get_object(Bucket=B, Key=LK)
cur, ETAG0 = obj['Body'].read(), obj['ETag']
# end dates worked out from the data (last document seen under an old AA), from the Nov 30 version
data_end, nov30_aas = {}, set()
for r in csv.DictReader(io.StringIO(s3.get_object(Bucket=B, Key='Lookup-AABydataType-BACKUPS/UnifiedHospitalAALookup_backup_2026-11-30.csv')['Body'].read().decode('utf-8-sig'), newline='')):
    a = r['assigning_authority'].upper()
    nov30_aas.add((r['qe'], r['nys_facility_id'], a[:-3] if r['qe'] == 'Hixny' and a.endswith('DOC') else a))
    if r['end_date']:
        data_end[(r['qe'], r['nys_facility_id'], r['data_type'], r['assigning_authority'].upper())] = r['end_date']
lk = list(csv.DictReader(io.StringIO(cur.decode('utf-8'), newline='')))
sf = list(csv.DictReader(io.StringIO(s3.get_object(Bucket=B, Key=SF)['Body'].read().decode('utf-8-sig'), newline='')))
print('lookup rows %d | Salesforce rows %d' % (len(lk), len(sf)))

have = defaultdict(set); has_ccd = set(); names = {}
for r in lk:
    k = (r['qe'], r['nys_facility_id'].strip())
    a = r['assigning_authority'].strip().upper()
    if r['data_type'] == 'ADT':          # Salesforce only describes the ADT relationship to a HIFSS ID
        have[k].add(a)
    if r['data_type'] == 'CCD': has_ccd.add(k)
    names.setdefault(k, r['hospital_name'])

def to_iso(d):
    try:
        m, dd, y = d.strip().split('/'); return '%04d-%02d-%02d' % (int(y), int(m), int(dd))
    except Exception:
        return ''

new, skipped = [], Counter()
seen = set()
for r in sf:
    if r['Organization Type'].strip() != 'Article 28 - Hospital' or r['Record Type'].strip() != 'Assigning Authority':
        continue
    qe, fid, code = r['QE Name'].strip(), r['NYS-Facility ID'].strip(), r['Code'].strip()
    if not (qe and fid and code):
        skipped['blank qe/facility/code'] += 1; continue
    k = (qe, fid)
    if code.upper() in have[k] or (qe, fid, code.upper()) in seen:
        continue
    seen.add((qe, fid, code.upper()))
    status = r['Code Status'].strip().lower()
    end = '' if status == 'active' else to_iso(r['Code Deactivation Date'])
    if status != 'active' and not end:
        skipped['inactive code with no deactivation date'] += 1
        continue
    types = [('ADT', code)]              # ADT only: Salesforce does not know which AA carries CCD, TRN or LAB
    nm = names.get(k, r['Organization Name'].strip())
    for t, a in types:
        e = data_end.get((qe, fid, t, a.upper()), end) if end else end   # prefer the data-based end date
        new.append({'qe': qe, 'hospital_name': nm, 'nys_facility_id': fid, 'data_type': t, 'assigning_authority': a, 'start_date': '', 'end_date': e})

aa_added = {(r['qe'], r['nys_facility_id'], r['assigning_authority'].upper()) for r in new}
print('data types being added:', dict(Counter(r['data_type'] for r in new)))
print('\nSalesforce hospital AAs not in the lookup: %d (on %d facilities) -> %d rows to add' % (len(aa_added), len({(a, b) for a, b, c in aa_added}), len(new)))
print('skipped:', dict(skipped))
print('by QE (AAs):', dict(Counter(q for q, f, a in aa_added)))
print('by QE (rows):', dict(Counter(r['qe'] for r in new)), '| ended (inactive) rows:', sum(1 for r in new if r['end_date']),
      '| of those using the data-based end date:', sum(1 for r in new if r['end_date'] and (r['qe'], r['nys_facility_id'], r['data_type'], r['assigning_authority'].upper()) in data_end))
print('added AAs that were in the Nov 30 version (removed since by the other project): %d of %d'
      % (sum(1 for x in aa_added if x in nov30_aas), len(aa_added)))
print('genuinely new AAs (never in the lookup):', sorted(x for x in aa_added if x not in nov30_aas))
print('new facilities (not in the lookup at all):', sorted({(q, f) for q, f, a in aa_added if (q, f) not in have or not have[(q, f)]})[:20])
for q in sorted({x[0] for x in aa_added}):
    ex = sorted((f, a) for qq, f, a in aa_added if qq == q)
    print('  %-20s %s%s' % (q, ex[:14], ' ...' if len(ex) > 14 else ''))

if not APPLY:
    print('\nDRY RUN - nothing written. Re-run with --apply.')
    sys.exit(0)

if s3.head_object(Bucket=B, Key=LK)['ETag'] != ETAG0:
    sys.exit('STOP: the lookup changed in S3 while this ran (the other project?). Nothing written. Re-run.')
s3.put_object(Bucket=B, Key=BACKUP, Body=cur)
print('\nbackup:', BACKUP, len(cur), 'bytes')
allrows = lk + new
allrows.sort(key=lambda r: (r['qe'], r['hospital_name'].upper(), r['nys_facility_id'], r['data_type'], r['assigning_authority'].upper()))
buf = io.StringIO(newline='')
w = csv.DictWriter(buf, fieldnames=FIELDS); w.writeheader(); w.writerows(allrows)
body = buf.getvalue().encode('utf-8')
if s3.head_object(Bucket=B, Key=LK)['ETag'] != ETAG0:
    sys.exit('STOP: the lookup changed in S3 just before writing. Nothing written (backup was kept). Re-run.')
s3.put_object(Bucket=B, Key=LK, Body=body, ContentType='text/csv')
h = s3.head_object(Bucket=B, Key=LK)
print('uploaded %d bytes -> %s' % (h['ContentLength'], 'verified' if h['ETag'].strip('"') == hashlib.md5(body).hexdigest() else 'VERIFY FAILED'))
print('files in table folder:', [o['Key'] for o in s3.list_objects_v2(Bucket=B, Prefix='Lookup-AABydataType/').get('Contents', []) if o['Size'] > 0])
# nothing deleted or changed
back = list(csv.DictReader(io.StringIO(s3.get_object(Bucket=B, Key=LK)['Body'].read().decode('utf-8'), newline='')))
kk = lambda r: tuple(r[f] for f in FIELDS)
print('every original row still present:', not (Counter(kk(r) for r in lk) - Counter(kk(r) for r in back)))
def q(sql):
    qid = athena.start_query_execution(QueryString=sql, QueryExecutionContext={'Database': 'pdr_inventory'},
            ResultConfiguration={'OutputLocation': 's3://pdr-nyec-local/athena-results/'})['QueryExecutionId']
    while True:
        s = athena.get_query_execution(QueryExecutionId=qid)['QueryExecution']
        if s['Status']['State'] in ('SUCCEEDED', 'FAILED', 'CANCELLED'): break
        time.sleep(2)
    return athena.get_query_results(QueryExecutionId=qid)['ResultSet']['Rows'][1]['Data'][0]['VarCharValue']
n = int(q('SELECT count(*) FROM pdr_inventory.lookup_aa_by_data_type'))
print('Athena rows %d | expected %d | %s' % (n, len(allrows), 'MATCH' if n == len(allrows) else 'MISMATCH'))
