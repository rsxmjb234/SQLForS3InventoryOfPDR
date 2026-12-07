"""Break down the November CCD shortfall by source and by day (reads daily-ccd-by-source.csv)."""
import csv, os, datetime
from collections import defaultdict
D = datetime.date
HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, 'daily-ccd-by-source.csv'), newline='', encoding='utf-8')))
MEMO = {'hixny': {'2026-09': 4905283, '2026-10': 3268084, '2026-11': 2895741},
        'techbd': {'2026-09': 1052679, '2026-10': 1128524, '2026-11': 971442}}
MONTHS = ['2026-07', '2026-08', '2026-09', '2026-10', '2026-11']

src = defaultdict(lambda: defaultdict(int))      # (qe, aa, verato) -> month -> n
day = defaultdict(lambda: defaultdict(int))      # (qe, verato) -> date -> n
sday = defaultdict(lambda: defaultdict(int))     # (qe, aa) -> date -> n   (verato only)
for r in rows:
    m, n, v = r['submission_date'][:7], int(r['ccds']), r['in_verato'] == '1'
    src[(r['qe'], r['aa'], v)][m] += n
    day[(r['qe'], v)][D.fromisoformat(r['submission_date'])] += n
    if v: sday[(r['qe'], r['aa'])][D.fromisoformat(r['submission_date'])] += n

def mt(qe, v=True):
    t = defaultdict(int)
    for (q, a, vv), ms in src.items():
        if q == qe and vv == v:
            for m, n in ms.items(): t[m] += n
    return t

for qe in ('hixny', 'techbd'):
    name = 'HIXNY' if qe == 'hixny' else 'HEALTHeLINK (techbd bucket)'
    t, o = mt(qe), mt(qe, False)
    print('=' * 100); print(name); print('=' * 100)
    print('monthly CCDs, Verato sources (memo basis) vs memo:')
    for m in MONTHS:
        print('   %s  %10s   memo %10s   not-in-Verato %9s' % (m, '{:,}'.format(t[m]), '{:,}'.format(MEMO[qe].get(m, 0)) if m in MEMO[qe] else '', '{:,}'.format(o[m])))
    base = (t['2026-09'] + t['2026-10']) / 2
    print('   baseline (Sep+Oct)/2 = {:,.0f} | Nov = {:,} = {:.0f}% | Nov vs Jul-Aug avg = {:.0f}%'.format(base, t['2026-11'], 100 * t['2026-11'] / base, 100 * t['2026-11'] / ((t['2026-07'] + t['2026-08']) / 2)))
    short = base - t['2026-11']
    print('   shortfall vs baseline: {:,.0f} CCDs ({:,.0f} needed to reach 90%)'.format(short, 0.9 * base - t['2026-11']))

    # per-source contribution to the shortfall
    per = []
    for (q, a, v), ms in src.items():
        if q != qe or not v: continue
        b = (ms['2026-09'] + ms['2026-10']) / 2
        per.append((b - ms['2026-11'], a, [ms[m] for m in MONTHS], b))
    per.sort(reverse=True)
    print('\n   sources driving the shortfall (baseline - Nov), top 15 of %d:' % len(per))
    print('   %-16s %10s %10s %10s %10s %10s %10s %10s' % ('AA', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'baseline', 'Nov-base'))
    for d, a, v, b in per[:15]:
        print('   %-16s %10s %10s %10s %10s %10s %10s %10s' % (a[:16], *('{:,}'.format(x) for x in v), '{:,.0f}'.format(b), '{:,.0f}'.format(-d)))
    gain = sum(-d for d, a, v, b in per if d < 0); loss = sum(d for d, a, v, b in per if d > 0)
    top5 = sum(d for d, a, v, b in per[:5])
    print('   total loss on falling sources {:,.0f} | gains on rising sources {:,.0f} | top 5 sources = {:.0f}% of the gross loss'.format(loss, gain, 100 * top5 / loss if loss else 0))
    print('   biggest gainers:', [(a, '{:,.0f}'.format(-d)) for d, a, v, b in sorted(per)[:5]])
    stopped = [(a, v) for d, a, v, b in per if v[3] > 5000 and v[4] < 0.05 * v[3]]
    print('   sources with >5K CCDs in Oct that nearly stopped in Nov:', stopped[:10])
    # spike check: Sep vs Jul-Aug by source
    spk = sorted([(ms['2026-09'] - (ms['2026-07'] + ms['2026-08']) / 2, a, ms['2026-09'], (ms['2026-07'] + ms['2026-08']) / 2) for (q, a, v), ms in src.items() if q == qe and v], reverse=True)[:6]
    print('   biggest Sep jumps over Jul-Aug avg:', [(a, '{:,}'.format(s9), 'JulAug avg {:,.0f}'.format(ja)) for dd, a, s9, ja in spk])
    # orphan growth: did volume move to sources not in Verato?
    ob = (o['2026-09'] + o['2026-10']) / 2
    print('   not-in-Verato CCDs: baseline {:,.0f} -> Nov {:,}'.format(ob, o['2026-11']))
    onew = sorted([(ms['2026-11'] - (ms['2026-09'] + ms['2026-10']) / 2, a, ms['2026-11']) for (q, a, v), ms in src.items() if q == qe and not v], reverse=True)[:6]
    print('   biggest not-in-Verato growth Nov vs baseline:', [(a, '{:,}'.format(n), '+{:,.0f}'.format(g)) for g, a, n in onew])

    # daily shape, weekday averages per month (Verato basis)
    s = day[(qe, True)]
    print('\n   average CCDs per day by month (weekdays / weekends):')
    for m in MONTHS:
        y, mo = map(int, m.split('-'))
        ds = [d for d in s if d.year == y and d.month == mo]
        wd = [s[d] for d in ds if d.weekday() < 5]; we = [s[d] for d in ds if d.weekday() >= 5]
        print('     %s  weekday %9s (%d days)   weekend %9s (%d days)' % (m, '{:,.0f}'.format(sum(wd) / len(wd)) if wd else '-', len(wd), '{:,.0f}'.format(sum(we) / len(we)) if we else '-', len(we)))
    print('   daily CCDs, Oct 26 - Nov 30:')
    d0 = D(2026, 10, 26)
    line = []
    for i in range(36):
        d = d0 + datetime.timedelta(days=i)
        line.append('%s %s %s' % (d.strftime('%m-%d'), d.strftime('%a')[:2], '{:,}'.format(s.get(d, 0))))
        if len(line) == 7:
            print('     ' + ' | '.join(line)); line = []
    if line: print('     ' + ' | '.join(line))
    # top shortfall sources: daily in Nov to see few days vs all month
    print('\n   November by week for the top 5 shortfall sources (vs same weeks in Oct):')
    weeks = [(D(2026, 11, 1) + datetime.timedelta(days=7 * k), D(2026, 11, 1) + datetime.timedelta(days=7 * k + 6)) for k in range(5)]
    for d, a, v, b in per[:5]:
        ss = sday[(qe, a)]
        nov = [sum(ss.get(x, 0) for x in (s0 + datetime.timedelta(days=j) for j in range((min(e0, D(2026, 11, 30)) - s0).days + 1))) for s0, e0 in weeks]
        octw = [sum(ss.get(x - datetime.timedelta(days=35), 0) for x in (s0 + datetime.timedelta(days=j) for j in range((min(e0, D(2026, 11, 30)) - s0).days + 1))) for s0, e0 in weeks]
        zero = [x.strftime('%m-%d') for x in (D(2026, 11, 1) + datetime.timedelta(days=j) for j in range(30)) if ss.get(x, 0) == 0]
        print('     %-14s Nov weeks %s  | same weekdays 5 wks earlier %s | zero days in Nov: %d %s' % (a[:14], ['{:,}'.format(x) for x in nov], ['{:,}'.format(x) for x in octw], len(zero), zero[:12]))
    print()
