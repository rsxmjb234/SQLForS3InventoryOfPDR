"""
Healthix: who is submitting CCDs right now?
Snapshot = the inventory partition from 3 days ago. "Right now" = real-time CCDs dated in the
7 days ending the day before that snapshot (backload is never counted as current).
Denominator = distinct HIFSS (NYS facility) IDs for Healthix hospitals in Salesforce.
AAs per hospital = Athena table pdr_inventory.lookup_aa_by_data_type (the shared lookup).
"""
import boto3, csv, os, time, datetime
from collections import defaultdict, Counter

D = datetime.date
outdir = os.path.dirname(os.path.abspath(__file__))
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
    rows, first = [], True
    for p in athena.get_paginator('get_query_results').paginate(QueryExecutionId=qid):
        for r in p['ResultSet']['Rows']:
            if first:
                first = False
                continue
            rows.append([d.get('VarCharValue', '') for d in r['Data']])
    return rows, s['Statistics']['DataScannedInBytes']

today = D.today()
snap_date = today - datetime.timedelta(days=3)
dt = snap_date.strftime('%Y-%m-%d') + '-01-00'
prev_dt = (snap_date - datetime.timedelta(days=1)).strftime('%Y-%m-%d') + '-01-00'
last_full = snap_date - datetime.timedelta(days=1)
win7 = [last_full - datetime.timedelta(days=i) for i in range(6, -1, -1)]
win3 = win7[-3:]
win14_start = last_full - datetime.timedelta(days=13)
start60 = last_full - datetime.timedelta(days=59)
print('today', today, '| snapshot dt', dt, '| data through', last_full, '| 7-day window', win7[0], 'to', win7[-1])

# ---- snapshot completeness ---------------------------------------------------------------
cnt, _ = q("SELECT dt, count(*) FROM pdr_inventory.pdr_inventory_prod_data_all WHERE dt IN ('%s','%s') AND bucket LIKE 'nyec-pdr-prod-healthix%%' GROUP BY dt" % (prev_dt, dt))
cnt = {a: int(b) for a, b in cnt}
if dt not in cnt:
    raise SystemExit('Snapshot %s has no Healthix objects yet' % dt)
ratio = cnt[dt] / cnt[prev_dt] if cnt.get(prev_dt) else 1
print('Healthix objects: %s = %s | previous day %s = %s | ratio %.3f' % (dt, '{:,}'.format(cnt[dt]), prev_dt, '{:,}'.format(cnt.get(prev_dt, 0)), ratio))
if ratio < 0.95:
    raise SystemExit('Snapshot looks incomplete (ratio < 0.95)')

# ---- Salesforce roster (the denominator) -------------------------------------------------
sf, _ = q("""SELECT DISTINCT trim(nys_facility_id), trim(organization_name), trim(code), trim(organization_description),
       trim(organization_status), trim(participating)
FROM pdr_inventory.lookup_hospital_assigning_authorities
WHERE trim(qe_name) = 'Healthix' AND trim(organization_type) = 'Article 28 - Hospital'
  AND trim(record_type) = 'Assigning Authority' AND trim(nys_facility_id) <> ''""")
sfdc_all = {}
for fid, name, code, desc, org, partic in sf:
    v = sfdc_all.setdefault(fid, {'name': name, 'desc': desc, 'org': org, 'partic': partic, 'codes': set()})
    if len(name) > len(v['name']):
        v['name'] = name
    v['codes'].add(code)
print('Salesforce Healthix IDs, organization type "Article 28 - Hospital":', len(sfdc_all),
      '| of those description = Hospital, active, participating:',
      sum(1 for v in sfdc_all.values() if v['desc'] == 'Hospital' and v['org'] == 'Active' and v['partic'] == '1'))

# ---- shared AA lookup -----------------------------------------------------------------
lk, _ = q("""SELECT nys_facility_id, hospital_name, data_type, assigning_authority, start_date, end_date
FROM pdr_inventory.lookup_aa_by_data_type WHERE qe = 'Healthix'""")
cur_ccd, leg_ccd, other = defaultdict(set), defaultdict(set), defaultdict(set)
lk_names = {}
for fid, name, dtp, aa, sd, ed in lk:
    lk_names[fid] = name
    aa = aa.upper()
    if dtp == 'CCD':
        (leg_ccd if ed else cur_ccd)[fid].add(aa)
    else:
        other[fid].add(aa)
lk_ids = set(lk_names)
# Denominator = the Healthix-attributed hospital list in the AA lookup (every one of these IDs is also in Salesforce)
sfdc = {fid: sfdc_all[fid]['name'] for fid in lk_ids if fid in sfdc_all}
extras = {fid: v for fid, v in sfdc_all.items() if fid not in lk_ids}
print('Lookup Healthix IDs:', len(lk_ids), '| of those found in Salesforce:', len(sfdc), '| not found in Salesforce:', sorted(lk_ids - set(sfdc_all)))
print('Salesforce Healthix IDs not in the lookup:', len(extras))
ccd_users = defaultdict(set)
for fid, aas in cur_ccd.items():
    for a in aas:
        ccd_users[a].add(fid)

# ---- CCD counts by AA and day from the inventory ---------------------------------------
SQL = r"""
SELECT aa, d, lt, count(*) AS n FROM (
  SELECT upper(CASE WHEN lower(split_part(key,'/',1)) IN ('processed','error','backload')
                    THEN split_part(key,'/',2) ELSE split_part(key,'/',1) END) AS aa,
         CASE WHEN regexp_like(lower(key),'(^|/)backload/') THEN 'B' ELSE 'R' END AS lt,
         date_format(TRY(date_parse(regexp_extract(key, '(?i)ccd/(\d{4}/[A-Za-z]{3}/\d{2})/', 1), '%Y/%b/%d')), '%Y-%m-%d') AS d
  FROM pdr_inventory.pdr_inventory_prod_data_all
  WHERE dt = '@DT@' AND bucket LIKE 'nyec-pdr-prod-healthix%'
    AND is_latest = true AND coalesce(is_delete_marker, false) = false
    AND last_modified_date >= timestamp '@START@ 00:00:00'
    AND NOT regexp_like(lower(key), '^(processed|error)/')
    AND regexp_like(lower(key), '(^|/)ccd(/|$)')
) WHERE d >= '@START@' AND d <= '@END@'
GROUP BY 1, 2, 3
""".replace('@DT@', dt).replace('@START@', start60.isoformat()).replace('@END@', last_full.isoformat())
rows, scanned = q(SQL)
print('Athena scanned %.1f GB, %d AA/day rows' % (scanned / 1e9, len(rows)))
ser = defaultdict(lambda: defaultdict(lambda: [0, 0]))      # aa -> date -> [real-time, backload]
for aa, d, lt, n in rows:
    ser[aa][D.fromisoformat(d)][0 if lt == 'R' else 1] += int(n)
with open(os.path.join(outdir, 'daily-ccd-by-aa.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['aa', 'submission_date', 'realtime_ccds', 'backload_ccds'])
    for aa in sorted(ser):
        for d in sorted(ser[aa]):
            w.writerow([aa, d, ser[aa][d][0], ser[aa][d][1]])

def stats(aa):
    s = ser.get(aa, {})
    r7 = sum(s.get(d, [0, 0])[0] for d in win7)
    r3 = sum(s.get(d, [0, 0])[0] for d in win3)
    r14 = sum(v[0] for d, v in s.items() if d >= win14_start)
    b7 = sum(s.get(d, [0, 0])[1] for d in win7)
    days7 = sum(1 for d in win7 if s.get(d, [0, 0])[0] > 0)
    rd = [d for d, v in s.items() if v[0] > 0]
    return dict(r7=r7, r3=r3, r14=r14, b7=b7, days7=days7, last=max(rd) if rd else None)

# ---- per hospital status --------------------------------------------------------------
ST_OWN = 'A. Sending on its own AA'
ST_SHARED = 'B. Sending via a shared AA (system total, not provable per hospital)'
ST_NONE7 = 'D. CCD AA listed, no CCDs in the last 7 days'
ST_NOAA = 'E. No CCD AA listed in the lookup'
ST_NOLK = 'F. In Salesforce but not in the AA lookup'
mapping_ids = {r['nys_facility_id'].strip() for r in csv.DictReader(open(os.path.join(os.path.dirname(outdir), 'Healthix11232026.csv'), newline='', encoding='utf-8-sig')) if r['nys_facility_id'].strip()}
out = []
for fid, sname in sorted(sfdc.items(), key=lambda kv: kv[1].upper()):
    ccd_aas = sorted(cur_ccd.get(fid, []))
    legacy = sorted(leg_ccd.get(fid, []))
    active = [a for a in ccd_aas if stats(a)['r7'] > 0]
    note = ''
    if fid not in lk_ids:
        status, used = ST_NOLK, []
    elif ccd_aas:
        if active:
            status = ST_OWN if any(len(ccd_users[a]) == 1 for a in active) else ST_SHARED
            used = active
        else:
            status, used = ST_NONE7, ccd_aas
    else:
        status, used = ST_NOAA, []
    st = [stats(a) for a in used] if used else []
    r7 = sum(x['r7'] for x in st); r3 = sum(x['r3'] for x in st); r14 = sum(x['r14'] for x in st)
    lasts = [x['last'] for x in st if x['last']]
    shared_n = max((len(ccd_users[a]) for a in used if a in ccd_users), default=0)
    best_days = max((x['days7'] for x in st), default=0)
    weak = status in (ST_OWN, ST_SHARED) and best_days <= 1 and r7 < 100
    if weak:
        note = (note + '; ' if note else '') + 'WEAK EVIDENCE: only %d CCDs on %d day' % (r7, best_days)
    if status in (ST_OWN, ST_SHARED) and r3 == 0:
        note = (note + ' ' if note else '') + 'NO CCDs in the last 3 days'
    if status == ST_NONE7 and lasts:
        note = 'last real-time CCD %s' % max(lasts)
    if status == ST_NONE7 and not lasts:
        note = 'no real-time CCD in the last 60 days'
    if legacy:
        note = (note + '; ' if note else '') + 'old CCD AA(s) retired: %s' % ', '.join(legacy)
    out.append({'Hospital (Salesforce)': sname, 'HIFSS ID': fid, 'Status': status,
                'AA(s) examined': ', '.join(used) if used else (', '.join(ccd_aas) if ccd_aas else ''),
                'AA shared by (HIFSS IDs)': shared_n if shared_n > 1 else '',
                'CCDs last 7 days': r7 if used else '', 'CCDs last 3 days': r3 if used else '',
                'CCDs last 14 days': r14 if used else '',
                'Days with CCDs (of 7, best AA)': max((x['days7'] for x in st), default='') if used else '',
                'Weak evidence': 'yes' if weak else '',
                'Source of AA list': 'Healthix mapping' if fid in mapping_ids else 'Added from Salesforce',
                'Last real-time CCD date': max(lasts) if lasts else '', 'Notes': note})

fields = list(out[0].keys())
with open(os.path.join(outdir, 'hospital-status.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(out)

# ---- AA level + unmapped sources -----------------------------------------------------
known = set(cur_ccd_aa for v in cur_ccd.values() for cur_ccd_aa in v) | {a for v in leg_ccd.values() for a in v} | {a for v in other.values() for a in v}
aa_rows = []
for aa in sorted(set(ser) | known):
    s = stats(aa)
    if aa not in known and s['r7'] == 0:
        continue
    aa_rows.append({'AA': aa, 'In AA lookup': 'yes' if aa in known else 'NO - unmapped',
                    'Current CCD AA for (HIFSS IDs)': len(ccd_users.get(aa, [])) or '',
                    'CCDs last 7 days': s['r7'], 'CCDs last 3 days': s['r3'], 'CCDs last 14 days': s['r14'],
                    'Backload CCDs last 7 days (not counted)': s['b7'], 'Days with CCDs (of 7)': s['days7'],
                    'Last real-time CCD date': s['last'] or ''})
aa_rows.sort(key=lambda r: (r['In AA lookup'] == 'yes', -r['CCDs last 7 days']))
with open(os.path.join(outdir, 'ccd-aa-activity.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(aa_rows[0].keys())); w.writeheader(); w.writerows(aa_rows)
unm = [r for r in aa_rows if r['In AA lookup'] != 'yes' and r['CCDs last 7 days'] > 0]
unm_tot = sum(r['CCDs last 7 days'] for r in unm)
all_tot = sum(r['CCDs last 7 days'] for r in aa_rows)

# ---- report -------------------------------------------------------------------------------
N = len(sfdc)
by = defaultdict(list)
for r in out:
    by[r['Status']].append(r)
sending = [r for r in out if r['Status'] in (ST_OWN, ST_SHARED)]
no3 = [r for r in sending if 'NO CCDs in the last 3 days' in r['Notes']]
def pct(n): return '%.0f%%' % (100.0 * n / N)
L = []
L.append('# Healthix CCDs right now\n')
L.append('**Inventory snapshot:** `%s` (3 days before %s). **Data through:** %s. **"Right now" window:** %s to %s (7 days).\n' % (dt, today, last_full, win7[0], win7[-1]))
L.append('## Answer\n')
L.append('Of the **%d** distinct HIFSS IDs that Salesforce lists for Healthix hospitals (each counted once), **%d (%s)** show evidence of CCDs in the last 7 days. **%d (%s)** do not.\n' % (N, len(sending), pct(len(sending)), N - len(sending), pct(N - len(sending))))
L.append('| Status | HIFSS IDs | %% of %d |\n|---|---|---|' % N)
for k in (ST_OWN, ST_SHARED, ST_NONE7, ST_NOAA, ST_NOLK):
    if by.get(k):
        L.append('| %s | %d | %s |' % (k, len(by[k]), pct(len(by[k]))))
L.append('')
weak_rows = [r for r in sending if r['Weak evidence'] == 'yes']
solid = len(sending) - len(weak_rows)
L.append('**Solid evidence:** %d of %d (%s). %d more are counted above on weak evidence (one day and under 100 CCDs): %s.\n' % (solid, N, pct(solid), len(weak_rows), '; '.join('%s (%s)' % (r['Hospital (Salesforce)'], r['HIFSS ID']) for r in weak_rows) or 'none'))
L.append('**How strong the evidence is.** Only status A can be shown hospital by hospital, because that AA belongs to one hospital. In B, the CCDs arrive under an AA that several hospitals share (a health system AA such as NYCHH or MSMC), and PDR cannot tell which hospital produced a document. The AA is active, but one hospital could be sending nothing and the total would look the same.\n')
if no3:
    L.append('**Watch list:** %d of the sending hospitals had no CCDs in the last 3 days: %s.\n' % (len(no3), '; '.join('%s (%s)' % (r['Hospital (Salesforce)'], r['HIFSS ID']) for r in no3)))
L.append('**Unmapped CCD sources:** %d Healthix AAs sent CCDs in the window but are not in the AA lookup at all (%s of all Healthix real-time CCDs). The largest: %s.\n' % (
    len(unm), '{:.1%}'.format(unm_tot / all_tot) if all_tot else '0%', ', '.join('%s (%s)' % (r['AA'], '{:,}'.format(r['CCDs last 7 days'])) for r in unm[:6])))
L.append('## Hospital lists by status\n')
for k in (ST_OWN, ST_SHARED, ST_NONE7, ST_NOAA, ST_NOLK):
    rs = by.get(k)
    if not rs:
        continue
    L.append('### %s (%d)\n' % (k, len(rs)))
    L.append('| Hospital | HIFSS ID | AA(s) examined | CCDs 7d | CCDs 3d | Days with CCDs (of 7) | Notes |\n|---|---|---|---|---|---|---|')
    for r in sorted(rs, key=lambda x: (x['AA(s) examined'], x['Hospital (Salesforce)'].upper())):
        L.append('| %s | %s | %s%s | %s | %s | %s | %s |' % (r['Hospital (Salesforce)'], r['HIFSS ID'], r['AA(s) examined'],
                 (' (shared by %s)' % r['AA shared by (HIFSS IDs)']) if r['AA shared by (HIFSS IDs)'] else '',
                 '{:,}'.format(r['CCDs last 7 days']) if r['CCDs last 7 days'] != '' else '', '{:,}'.format(r['CCDs last 3 days']) if r['CCDs last 3 days'] != '' else '',
                 r['Days with CCDs (of 7, best AA)'], r['Notes']))
    L.append('')
grp = defaultdict(list)
for r in out:
    grp[r['Source of AA list']].append(r)
L.append('## Result by where the hospital\'s AAs came from\n')
L.append('| Source of AA list | HIFSS IDs | Sending | % sending |\n|---|---|---|---|')
for g in ('Healthix mapping', 'Added from Salesforce'):
    rs = grp.get(g, [])
    if rs:
        n_s = sum(1 for r in rs if r['Status'] in (ST_OWN, ST_SHARED))
        L.append('| %s | %d | %d | %.0f%% |' % (g, len(rs), n_s, 100.0 * n_s / len(rs)))
L.append('')
L.append('"Healthix mapping" hospitals have the CCD AA Healthix gave us. "Added from Salesforce" are IDs that Salesforce lists for Healthix but Healthix\'s mapping does not include (mostly Northwell and Wyckoff extension clinics). For those, the only AA known is the Salesforce code, so it is used as the ADT AA and the CCD AA. Many of them share one code (for example LIJMC), so their result is the same shared-AA total, not proof for each clinic.\n')
L.append('## How this was calculated\n')
L.append('1. **The list of hospitals.** Every distinct HIFSS (NYS facility) ID in the Salesforce AA table (`lookup_hospital_assigning_authorities`) with QE Healthix, organization type "Article 28 - Hospital" and record type "Assigning Authority". An ID that appears on several rows counts once. That is %d IDs, and it is the denominator.' % N)
L.append('2. **Which AA to look at.** Only the AAs the shared lookup `pdr_inventory.lookup_aa_by_data_type` lists for CCDs (`data_type = CCD`, no `end_date`). Retired AAs are ignored for "right now". Where no CCD AA was known, the CCD AA was set to the ADT AA. On 2026-11-30 that added 22 CCD rows for hospitals in Healthix\'s mapping (Northwell, HSS, Calvary) and 96 rows (ADT and CCD) for the 28 IDs that only Salesforce lists, using their Salesforce AA code.')
L.append('3. **What counts as a CCD.** An object in the Healthix buckets whose S3 path has a `ccd` segment, from the latest inventory version with no delete marker. Paths starting with `processed/` or `error/` are excluded. Objects under `backload/` are excluded, so only real-time submissions count.')
L.append('4. **Which day a CCD belongs to.** The submission date in the S3 path (`<AA>/ccd/YYYY/Mon/DD/...`), not the file\'s last-modified time, which S3 rewrites reset.')
L.append('5. **Evidence rule.** A hospital is "sending" if at least one of its listed CCD AAs has one or more real-time CCDs dated in the 7-day window. No other AA is searched.')
L.append('6. **Shared AAs.** An AA is shared if it is the current CCD AA for more than one HIFSS ID. Its volume is a system total and is never added across hospitals.')
L.append('7. **Snapshot check.** The snapshot holds %s Healthix objects against %s the day before (ratio %.3f), so it is complete.\n' % ('{:,}'.format(cnt[dt]), '{:,}'.format(cnt.get(prev_dt, 0)), ratio))
L.append('## Limits\n')
L.append('- The snapshot lags real time, so anything sent after %s is not counted.' % last_full)
L.append('- "Sending" means at least one CCD in 7 days. It says nothing about whether the volume is normal. Small hospitals can have quiet days.')
L.append('- Salesforce and the AA lookup are only as current as their last update. Sources not in the lookup (the unmapped list in `ccd-aa-activity.csv`) can\'t be matched to a hospital.')
L.append('- Northwell sources `NPP` and `NSLIJHS` are system-level AAs. They can\'t be matched to a hospital.')
L.append('\nFiles in this folder: `hospital-status.csv` (one row per HIFSS ID), `ccd-aa-activity.csv` (one row per AA), `daily-ccd-by-aa.csv` (raw daily counts for the last 60 days), `build_report.py` (rerun it to refresh).')
open(os.path.join(outdir, 'Healthix-CCD-Right-Now.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

print('\nRESULT: %d of %d sending (%s)' % (len(sending), N, pct(len(sending))))
for k in (ST_OWN, ST_SHARED, ST_NONE7, ST_NOAA, ST_NOLK):
    print('  %-80s %3d' % (k, len(by.get(k, []))))
print('no CCDs in last 3 days among sending:', [(r['Hospital (Salesforce)'], r['HIFSS ID']) for r in no3])
print('unmapped AAs with CCDs in window: %d, %.1f%% of volume; top:' % (len(unm), 100.0 * unm_tot / all_tot if all_tot else 0), [(r['AA'], r['CCDs last 7 days']) for r in unm[:8]])
