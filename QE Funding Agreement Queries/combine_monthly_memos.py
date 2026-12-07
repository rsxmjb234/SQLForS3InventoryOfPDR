"""
Combine the monthly 240-minute memo and the data-volume memo into ONE Word document
with all backup data (gap list, baseline table, monthly trend, full volume CSV).

Reads the files written by run_monthly_contract_memos.py; runs no queries.

USAGE
  python combine_monthly_memos.py --month 2026-11 --out-dir "C:\\...\\November 2026"
"""
import argparse, calendar, csv, os, re
from docx import Document
from docx.shared import Pt

HERE = os.path.dirname(os.path.abspath(__file__))


def memo_paths(month):
    y, m = (int(x) for x in month.split('-'))
    tag = f"{m:02d}-{y} {calendar.month_abbr[m]}"
    return (os.path.join(HERE, 'QEFundingAgreement240Goal', f'{tag} Review of 240 Minute Gaps in Data for PDR.txt'),
            os.path.join(HERE, 'CountByMonthForPayment', f'{tag} Review of Data Volume Gaps in Data for PDR.txt'),
            os.path.join(HERE, 'CountByMonthForPayment', f'Monthly_Volume_By_QE_{month}.csv'),
            tag)


def add_table(doc, header, rows):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = 'Light Grid Accent 1'
    for i, h in enumerate(header):
        t.rows[0].cells[i].text = h
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r[:len(header)]):
            cells[i].text = v
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(8)
    doc.add_paragraph()


def add_text_memo(doc, text, skip_first_title=False):
    """Plain-text memo -> paragraphs; '|' blocks -> tables; short title lines -> headings."""
    lines = text.splitlines()
    i = 0
    if skip_first_title and lines and not lines[0].startswith('='):
        pass
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip() or set(line.strip()) <= set('=-'):
            i += 1
            continue
        if ' | ' in line:
            header = [c.strip() for c in line.split('|')]
            rows, i = [], i + 1
            while i < len(lines) and (' | ' in lines[i] or set(lines[i].strip()) <= set('-')) and lines[i].strip():
                if ' | ' in lines[i]:
                    rows.append([c.strip() for c in lines[i].split('|')])
                i += 1
            add_table(doc, header, rows)
            continue
        if line.startswith('- '):
            # join wrapped bullet lines
            buf = line[2:]
            i += 1
            while i < len(lines) and lines[i].startswith('  ') and lines[i].strip():
                buf += ' ' + lines[i].strip(); i += 1
            doc.add_paragraph(buf, style='List Bullet')
            continue
        if re.match(r'^(Result in|Result for|Backup data|How it was measured|Monthly trend|Query used|15-minute)', line) or \
           re.match(r'^[A-Z][a-z]+ \d{4} Review of', line):
            doc.add_heading(line.rstrip(':'), level=3)
        else:
            doc.add_paragraph(line)
        i += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--month', required=True)
    ap.add_argument('--out-dir', required=True)
    a = ap.parse_args()
    p240, pvol, pcsv, tag = memo_paths(a.month)
    t240 = open(p240, encoding='utf-8').read()
    tvol = open(pvol, encoding='utf-8').read()
    y, m = (int(x) for x in a.month.split('-'))
    month_name = f"{calendar.month_name[m]} {y}"

    r240 = next((l for l in t240.splitlines() if 'SLA' in l and ('QE' in l)), '').strip()
    rvol = next((l for l in tvol.splitlines() if l.startswith('Conclusion:')), '').replace('Conclusion:', '').strip()

    doc = Document()
    doc.add_heading(f'{month_name} PDR Review: 240 Minute Gaps and Data Volume', level=1)
    doc.add_heading('Summary', level=2)
    doc.add_paragraph(f'240-minute outage SLA: {r240}', style='List Bullet')
    doc.add_paragraph(f'Data volume SLA (not more than 10% below baseline): {rvol}', style='List Bullet')

    doc.add_heading('1. 240 Minute Gaps in Data', level=2)
    add_text_memo(doc, t240)

    doc.add_heading('2. Data Volume (not more than 10% below baseline)', level=2)
    vol_body = tvol.split('\n', 1)[1] if tvol.lstrip().startswith(month_name) else tvol
    add_text_memo(doc, vol_body)

    doc.add_heading('Appendix: full volume backup (all QEs, data types and months)', level=2)
    with open(pcsv, newline='', encoding='utf-8') as f:
        rows = list(csv.reader(f))
    fmt = lambda v: f'{int(v):,}' if v.isdigit() and len(v) > 3 else v
    add_table(doc, rows[0], [[fmt(v) for v in r] for r in rows[1:]])
    doc.add_paragraph('Pass/fail uses CCD only (see section 2). LAB and TRN rows are shown for context.')

    os.makedirs(a.out_dir, exist_ok=True)
    out = os.path.join(a.out_dir, f'{tag} Review of 240 Minute Gaps and Data Volume for PDR.docx')
    doc.save(out)
    print('wrote', out)


if __name__ == '__main__':
    main()
