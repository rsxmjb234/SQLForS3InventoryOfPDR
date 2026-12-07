import os, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
d = pd.read_csv(os.path.join(HERE, 'all-qe-daily-by-source.csv'), parse_dates=['submission_date'])
hl = d[(d.qe == 'healthix') & (d.data_type == 'LAB')]
last = hl.groupby('aa').submission_date.max()
o = hl[(hl.submission_date >= '2026-10-01') & (hl.submission_date < '2026-11-01')].groupby('aa').documents.sum()
stopped = [a for a in o.index if o[a] >= 4000 and last[a] <= pd.Timestamp('2026-10-08')]
g = hl.assign(g=hl.aa.isin(stopped).map({True: 'stopped', False: 'others'}))
daily = g.pivot_table(index='submission_date', columns='g', values='documents', aggfunc='sum').fillna(0)
print(daily.loc[:'2026-09-30'].resample('W-SUN').sum().astype(int).to_string())
first = hl[hl.aa.isin(stopped)].groupby('aa').submission_date.min()
print('first day seen (stopped group):', first.value_counts().sort_index().to_string())
