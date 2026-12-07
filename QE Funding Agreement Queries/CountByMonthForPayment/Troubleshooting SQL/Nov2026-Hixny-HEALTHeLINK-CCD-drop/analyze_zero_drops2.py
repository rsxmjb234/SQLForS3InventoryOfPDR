import os, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
d = pd.read_csv(os.path.join(HERE, 'all-qe-daily-by-source.csv'), parse_dates=['submission_date'])
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 300)
hl = d[(d.qe == 'healthix') & (d.data_type == 'LAB')]
oct_aas = hl[(hl.submission_date >= '2026-10-01') & (hl.submission_date < '2026-11-01')].groupby('aa').documents.sum()
last = hl.groupby('aa').submission_date.max()
stopped = [a for a in oct_aas.index if oct_aas[a] >= 4000 and last[a] <= pd.Timestamp('2026-10-08')]
print('Healthix LAB AAs that stopped by Oct 8 with >=4K in Oct:', len(stopped))
grp = hl.assign(g=hl.aa.isin(stopped).map({True: 'stopped', False: 'others'}))
daily = grp.pivot_table(index='submission_date', columns='g', values='documents', aggfunc='sum').fillna(0)
w = daily.resample('W-SUN').sum()
print('\nHealthix LAB weekly, stopped group vs other AAs:'); print(w.astype(int).to_string())
print('\nHealthix LAB daily Oct 1-14:'); print(daily.loc['2026-10-01':'2026-10-14'].astype(int).to_string())
print('\nSep vs Oct for stopped group:')
s = hl[hl.aa.isin(stopped)]
print(s.assign(m=s.submission_date.dt.strftime('%Y-%m')).groupby('m').documents.sum())
first = hl.groupby('aa').submission_date.min()
new_lab = [a for a in first.index if first[a] >= pd.Timestamp('2026-10-01')]
nl = hl[hl.aa.isin(new_lab)]
print('\nHealthix LAB AAs first seen Oct 1 or later:', len(new_lab), '| their Nov total', nl[(nl.submission_date >= '2026-11-01') & (nl.submission_date < '2026-12-01')].documents.sum())
print(nl.groupby('aa').documents.sum().sort_values(ascending=False).head(15))
# same-day stops elsewhere
for qe, aa, dt in [('hixny', 'WMC', 'TRN'), ('techbd', 'ECMC', 'LAB'), ('techbd', 'ECMC', 'TRN'), ('techbd', 'HRZON2', 'CCD'),
                   ('rochester', 'FMP2', 'CCD'), ('techbd', 'RPCIME', 'CCD'), ('techbd', 'RPCION', 'TRN'),
                   ('healtheconnections', 'COMM-MEM-CLINIC', 'CCD'), ('healtheconnections', 'HOA', 'CCD'),
                   ('healtheconnections', 'ARTHRITIS-HEALTH', 'CCD'), ('healthix', 'BOROPEDS', 'CCD'), ('healthix', 'RBKP', 'CCD'),
                   ('healthix', 'ICOMML', 'CCD'), ('healthix', 'ASTPC', 'CCD'), ('healthix', 'NCMHIX', 'LAB')]:
    x = d[(d.qe == qe) & (d.aa == aa) & (d.data_type == dt)].set_index('submission_date').documents
    wk = x.resample('W-SUN').sum().loc['2026-09-28':]
    print(f'\n{qe} {aa} {dt} weekly from Sep 28:', ' '.join(str(int(v)) for v in wk.values), '| last', x[x > 0].index.max().date())
# other AAs at the same QE that rose (possible replacements) Nov vs Oct
def rise(qe, dt):
    y = d[(d.qe == qe) & (d.data_type == dt)]
    o = y[(y.submission_date >= '2026-10-01') & (y.submission_date < '2026-11-01')].groupby('aa').documents.sum()
    n = y[(y.submission_date >= '2026-11-01') & (y.submission_date < '2026-12-01')].groupby('aa').documents.sum()
    r = pd.concat([o, n], axis=1, keys=['oct', 'nov']).fillna(0); r['diff'] = r.nov - r.oct
    return r.sort_values('diff', ascending=False).head(6)
print('\ntechbd LAB biggest risers:'); print(rise('techbd', 'LAB'))
print('\ntechbd TRN biggest risers:'); print(rise('techbd', 'TRN'))
