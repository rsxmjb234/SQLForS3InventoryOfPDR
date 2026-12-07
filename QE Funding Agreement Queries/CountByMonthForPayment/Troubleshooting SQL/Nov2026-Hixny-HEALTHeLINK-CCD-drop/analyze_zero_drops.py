"""Find bigger sources (QE + AA + data type) that went to zero or near zero in November 2026.
Baseline = October daily average (September is inflated by catch-up surges).
Excludes the known cases: Hixny HEC* and HEALTHeLINK UBMD/ECMCCL/UBORTH/UBNEUR."""
import os, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
d = pd.read_csv(os.path.join(HERE, 'all-qe-daily-by-source.csv'), parse_dates=['submission_date'])
known_hel = {'UBMD', 'ECMCCL', 'UBORTH', 'UBNEUR'}
d['known'] = ((d.qe == 'hixny') & d.aa.str.startswith('HEC')) | (d.qe.isin(['techbd', 'healthelink']) & d.aa.isin(known_hel))
k = ['qe', 'aa', 'data_type']
oct_ = d[(d.submission_date >= '2026-10-01') & (d.submission_date < '2026-11-01')].groupby(k).documents.sum().rename('oct')
nov = d[(d.submission_date >= '2026-11-01') & (d.submission_date < '2026-12-01')].groupby(k).documents.sum().rename('nov')
dec = d[d.submission_date >= '2026-12-01'].groupby(k).documents.sum().rename('dec_so_far')
last = d[d.documents > 0].groupby(k).submission_date.max().rename('last_day')
known = d.groupby(k).known.max()
s = pd.concat([oct_, nov, dec, last, known], axis=1).fillna({'oct': 0, 'nov': 0, 'dec_so_far': 0})
s['oct_per_week'] = (s.oct / 31 * 7).round()

# longest run of zero days in November, per source
days = pd.date_range('2026-11-01', '2026-11-30')
novd = d[(d.submission_date >= '2026-11-01') & (d.submission_date < '2026-12-01')].pivot_table(
    index=k, columns='submission_date', values='documents', aggfunc='sum').reindex(columns=days).fillna(0)
def longest_zero(row):
    best = cur = 0; start = beststart = None
    for day, v in row.items():
        if v == 0:
            cur += 1; start = start or day
            if cur > best: best, beststart = cur, start
        else:
            cur = 0; start = None
    return pd.Series({'max_zero_run': best, 'zero_run_start': beststart})
s = s.join(novd.apply(longest_zero, axis=1))
s['max_zero_run'] = s.max_zero_run.fillna(30)

big = s[s.oct >= 4000]  # about 1,000 or more a week in October
dropped = big[(big.nov < 0.1 * big.oct)].sort_values('oct', ascending=False)
gaps = big[(big.nov >= 0.1 * big.oct) & (big.max_zero_run >= 5)].sort_values('oct', ascending=False)
sharp = big[(big.nov >= 0.1 * big.oct) & (big.nov < 0.5 * big.oct) & (big.max_zero_run < 5)].sort_values('oct', ascending=False)
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 200)
cols = ['oct', 'oct_per_week', 'nov', 'dec_so_far', 'last_day', 'max_zero_run', 'zero_run_start', 'known']
print('sources checked (Oct >= 4,000 docs):', len(big), '| total rows', len(s))
print('\nA. NOVEMBER UNDER 10% OF OCTOBER (dropped to zero or near zero)'); print(dropped[cols].to_string())
print('\nB. STILL SENDING BUT 5+ CONSECUTIVE ZERO DAYS IN NOVEMBER'); print(gaps[cols].to_string())
print('\nC. NOVEMBER 10-50% OF OCTOBER, NO LONG ZERO RUN'); print(sharp[cols].to_string())
# new sources that might be replacements (little in Oct, big in Nov)
new = s[(s.oct < 1000) & (s.nov >= 4000)].sort_values('nov', ascending=False)
print('\nD. NEW OR STARTED IN NOVEMBER (Oct < 1,000, Nov >= 4,000)'); print(new[['oct', 'nov', 'dec_so_far']].to_string())
print('\nQE totals Oct vs Nov by type:')
print(pd.concat([oct_.groupby(['qe', 'data_type']).sum(), nov.groupby(['qe', 'data_type']).sum()], axis=1).assign(pct=lambda x: (x.nov / x.oct * 100).round()).to_string())
