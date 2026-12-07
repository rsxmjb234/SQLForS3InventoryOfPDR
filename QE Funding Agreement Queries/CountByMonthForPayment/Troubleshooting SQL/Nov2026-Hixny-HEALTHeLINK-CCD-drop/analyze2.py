import csv, os, datetime
from collections import defaultdict
D = datetime.date
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
rows = [r for r in csv.DictReader(open(os.path.join(HERE, 'daily-ccd-by-source.csv'), newline='', encoding='utf-8')) if r['in_verato'] == '1']
ser = defaultdict(lambda: defaultdict(int))
for r in rows:
    ser[(r['qe'], r['aa'])][D.fromisoformat(r['submission_date'])] += int(r['ccds'])
names = defaultdict(set)
for r in csv.DictReader(open(os.path.join(ROOT, 'PDRHospitalDataVolumneAnalaysisIncludingSparcsForSize', '1-Input-Data', 'AA Code Report_with_SCALER_SIZE.csv'), newline='', encoding='utf-8-sig')):
    names[(r['QE Name'], r['Code'].strip().upper())].add(r['Organization Name'].strip())
def month(s, m): return sum(n for d, n in s.items() if d.strftime('%Y-%m') == m)
M = ['2026-07', '2026-08', '2026-09', '2026-10', '2026-11']

print('HIXNY: HEC* group vs everything else (CCDs by month)')
for grp, test in (('HEC* sources', lambda a: a.startswith('HEC')), ('all other Hixny sources', lambda a: not a.startswith('HEC'))):
    t = {m: sum(month(s, m) for (q, a), s in ser.items() if q == 'hixny' and test(a)) for m in M}
    b = (t['2026-09'] + t['2026-10']) / 2
    print('  %-24s %s | baseline %s | Nov %.0f%% of baseline | Nov %.0f%% of Oct' % (grp, ' '.join('%s=%s' % (m[5:], '{:,}'.format(t[m])) for m in M), '{:,.0f}'.format(b), 100 * t['2026-11'] / b, 100 * t['2026-11'] / t['2026-10']))
hec = defaultdict(int)
for (q, a), s in ser.items():
    if q == 'hixny' and a.startswith('HEC'):
        for d, n in s.items(): hec[d] += n
print('  HEC* first big day:', min((d for d, n in hec.items() if n > 20000), default=None))
print('  HEC* daily, Sep 1-30:', ' '.join('%s=%s' % (d.strftime('%d'), '{:,}'.format(hec.get(d, 0))) for d in (D(2026, 9, 1) + datetime.timedelta(days=i) for i in range(30))))
print('  HEC* daily, Nov 1-30:', ' '.join('%s=%s' % (d.strftime('%d'), '{:,}'.format(hec.get(d, 0))) for d in (D(2026, 11, 1) + datetime.timedelta(days=i) for i in range(30))))
nov = [hec.get(D(2026, 11, 1) + datetime.timedelta(days=i), 0) for i in range(30)]
zero = [i + 1 for i, n in enumerate(nov) if n == 0]
wk = [n for i, n in enumerate(nov) if n > 0 and (D(2026, 11, 1) + datetime.timedelta(days=i)).weekday() < 5]
print('  HEC* Nov zero days:', zero, '| Nov total {:,} | avg on weekdays with data {:,.0f}'.format(sum(nov), sum(wk) / len(wk)))
print('  HEC* Dec 1+ in this snapshot:', sum(n for d, n in hec.items() if d >= D(2026, 12, 1)))
oth = defaultdict(int)
for (q, a), s in ser.items():
    if q == 'hixny' and not a.startswith('HEC'):
        for d, n in s.items(): oth[d] += n
print('  other Hixny, Nov daily:', ' '.join('%s=%s' % (d.strftime('%d'), '{:,}'.format(oth.get(d, 0))) for d in (D(2026, 11, 1) + datetime.timedelta(days=i) for i in range(30))))

print('\nHEALTHeLINK: stopped sources, last dates and names')
for a in ('UBMD', 'ECMCCL', 'UBORTH', 'UBNEUR', 'WNYURO', 'ECMC', 'KHSEPI', 'SENNAT2PART2'):
    s = ser[('techbd', a)]
    last = max((d for d, n in s.items() if n > 0), default=None)
    oct_w = [sum(s.get(D(2026, 10, 1) + datetime.timedelta(days=7 * k + j), 0) for j in range(7)) for k in range(5)]
    nm = names.get(('HEALTHeLINK', a), set())
    print('  %-13s last CCD %s | Oct weekly %s | Nov %s | Salesforce: %s' % (a, last, oct_w, '{:,}'.format(month(s, '2026-11')), '; '.join(sorted(nm))[:90] or '(not in Salesforce roster)'))
for a in ('UBMD',):
    s = ser[('techbd', a)]
    print('  UBMD daily Oct 20 - Nov 10:', ' '.join('%s=%s' % (d.strftime('%m-%d'), s.get(d, 0)) for d in (D(2026, 10, 20) + datetime.timedelta(days=i) for i in range(22))))
stopped = ['UBMD', 'ECMCCL', 'UBORTH', 'UBNEUR']
t = {m: sum(month(s, m) for (q, a), s in ser.items() if q == 'techbd') for m in M}
x = {m: sum(month(ser[('techbd', a)], m) for a in stopped) for m in M}
b, bx = (t['2026-09'] + t['2026-10']) / 2, (x['2026-09'] + x['2026-10']) / 2
print('  HEALTHeLINK without the 4 stopped sources: baseline {:,.0f} Nov {:,} = {:.0f}%'.format(b - bx, t['2026-11'] - x['2026-11'], 100 * (t['2026-11'] - x['2026-11']) / (b - bx)))
new = sorted(((month(s, '2026-11'), a) for (q, a), s in ser.items() if q == 'techbd' and month(s, '2026-10') + month(s, '2026-09') < 100 and month(s, '2026-11') > 500), reverse=True)
print('  HEALTHeLINK sources that started in Nov (<100 in Sep+Oct, >500 in Nov):', [(a, '{:,}'.format(n)) for n, a in new[:8]])
