"""Summarise Builder rows into src/<key>-list.json: file rows per Asana task + the month's Playables rows.

From a full CSV export:  python3 tools/list_summary.py dec 12/2026 work/builder.csv
From new rows only (daily run): python3 tools/list_summary.py dec 12/2026 new-rows.json --append
  new-rows.json = the Sheets get_values "values" array for rows after lastRow (columns A:S), with
  "firstRow" = the sheet row number of the first one: {"firstRow": 9401, "values": [[...], ...]}
"""
import csv, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def add_rows(summary, rows, mm_yyyy):
    for r in rows:
        r = list(r) + [''] * (19 - len(r))
        m = re.search(r'/task/(\d+)', r[17])
        if m:
            t = summary['tasks'].setdefault(m.group(1), {'rows': 0, 'types': []})
            t['rows'] += 1
            if r[8] and r[8] not in t['types']:
                t['types'].append(r[8])
        elif r[8] == 'Playables' and r[18][3:10] == mm_yyyy:
            summary['playables'].append([r[6], r[10], r[14], r[16], r[18]])
        elif r[14].endswith('External') and r[8] == 'Video' and r[18][3:10] == mm_yyyy and r[1].strip() != "Don't use":
            summary['externalVideos'].append([r[6], r[10], r[11], r[14], r[18]])


def main(key, mm_yyyy, path, append=False):
    out = os.path.join(ROOT, 'src', f'{key}-list.json')
    if append:
        summary = json.load(open(out))
        new = json.load(open(path))
        add_rows(summary, new['values'], mm_yyyy)
        summary['lastRow'] = new['firstRow'] + len(new['values']) - 1
    else:
        rows = list(csv.reader(open(path, encoding='utf-8')))
        last = max(i for i, r in enumerate(rows, 1) if len(r) > 18 and r[18].strip())  # rows with a Creation Date
        summary = {'tasks': {}, 'playables': [], 'externalVideos': [], 'lastRow': last}
        add_rows(summary, rows[1:], mm_yyyy)
    json.dump(summary, open(out, 'w'), ensure_ascii=False, indent=0)
    print(f"{key}: {len(summary['tasks'])} tasks in list, {len(summary['playables'])} playable rows, "
          f"{len(summary['externalVideos'])} external video rows, lastRow {summary['lastRow']}")


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], '--append' in sys.argv)
