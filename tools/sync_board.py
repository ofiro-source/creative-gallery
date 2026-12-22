"""Align a month with the Creative Requests Board, so both dashboards show the same tasks and the same number of files.

Usage: python3 tools/sync_board.py <key> <YYYY-MM> board.html [extra.json ...]
  board.html  a saved copy of the live Requests Board page
  extra.json  optional lists with full details (name, department/dept, brand, creativeType, concepts, sizes, totalFiles,
              firstReady, link) for tasks not in src/<key>-tasks.json yet
Changes only src/<key>-tasks.json: adds tasks the board counts in the month, removes the ones it does not, and stores
the board's file number as "boardFiles" (build_month.py uses it first). Then run build_month.py.
Prints DIFF when playables or external videos differ. Exit code 1 if anything is open.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from playables import games_for  # noqa: E402
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src')
DEPT = {'SOCIAL': 'Social', 'INFLUENCERS': 'Influencers & Partnership', 'MARKETING': 'Marketing Creative', 'ASO_VIP_HR': 'ASO'}


def main(key, month, board, *extras):
    html = open(board, encoding='utf-8').read()
    block = lambda i: json.loads(re.search(r'<script type="application/json" id="%s">(.*?)</script>' % i, html, re.S).group(1))
    dash, sheet = block('dash-data'), block('sheet-data')
    files = lambda t: max(max(1, round(t.get('f') or 0)), round(t.get('tf') or 0))  # same formula as the board
    want = {t['g']: t for t in dash['tasks'] if (t.get('fr') or t['m'])[:7] == month}
    path = os.path.join(SRC, f'{key}-tasks.json')
    old = json.load(open(path, encoding='utf-8'))
    more = {t['gid']: t for e in extras for t in json.load(open(e, encoding='utf-8'))}
    have = {t['gid'] for t in old}
    out, bad = [], 0
    for t in old:
        if t['gid'] in want:
            out.append(t)
        else:
            print('REMOVED', t['gid'], t['name'].strip(), t['totalFiles'])
    for g, b in want.items():
        if g in have:
            continue
        t = more.get(g) or {  # the board has all the details except the Drive link and the image (tools/daily.py covers)
            'gid': g, 'name': b['n'], 'department': b['dp'], 'creativeType': b.get('ct') or 'Other', 'link': '', 'thumb': '',
            'brand': {'RP': 'RP (RealPrize)', 'LS': 'LS (LoneStar)'}.get(b['b'], b['b']), 'concepts': max(1, round(b.get('f') or 1)),
            'sizes': None, 'totalFiles': files(b), 'firstReady': (b.get('fr') or b['m'] + '-01') + 'T12:00:00+02:00'}
        n = {k: t.get(k) for k in ('gid', 'name', 'department', 'brand', 'creativeType', 'concepts', 'sizes', 'totalFiles', 'firstReady', 'link', 'thumb')}
        n['department'] = n['department'] or DEPT.get(t['dept'], t['dept'])
        n['thumb'] = n['thumb'] or ''
        out.append(n)
        print('ADDED', g, n['name'].strip(), files(b))
    for t in out:
        n = files(want[t['gid']])
        if t['gid'] in have and t.get('boardFiles', n) != n:
            print('FILES', t['gid'], t['name'].strip(), t['boardFiles'], '->', n)
        t['boardFiles'] = n
        if (want[t['gid']].get('fr') or t['firstReady'][:10]) != t['firstReady'][:10]:
            t['firstReady'] = want[t['gid']]['fr'] + 'T12:00:00+02:00'  # first approval day, as on the board
    out.sort(key=lambda t: t['firstReady'])
    json.dump(out, open(path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

    vend = {'play': 0, 'other': 0}
    for i in sheet['items']:
        if i['m'] == month:
            vend['play' if i['k'] == 'play' else 'other'] += i['f']
    lst = json.load(open(os.path.join(SRC, f'{key}-list.json'), encoding='utf-8'))
    mp = os.path.join(SRC, f'{key}-manual.json')
    manual = json.load(open(mp, encoding='utf-8')) if os.path.exists(mp) else []
    mine = {'play': sum(g['files'] for g in games_for(lst['playables'])), 'other': sum(m['totalFiles'] for m in manual)}
    for k, label in (('play', 'playables'), ('other', 'external videos')):
        if mine[k] != vend[k]:
            print(f'DIFF {label}: board {vend[k]}, gallery {mine[k]}'); bad = 1
    tasks = sum(files(t) for t in want.values())
    print(f'board {month}: {len(want)} tasks, {tasks} files + {vend["other"]} external + {vend["play"]} playables = {tasks + sum(vend.values())}')
    # hero number of every month = the board's total (gallery key -> months it covers)
    covers = {'sep-oct': ['2026-09', '2026-10'], 'nov': ['2026-11'], 'dec': ['2026-12'], key: [month]}
    p = os.path.join(os.path.dirname(SRC), 'data', 'board-totals.js')
    if os.path.exists(p):
        for k, ms in json.loads(re.search(r'BOARD_MONTHS = (.*?);\n', open(p, encoding='utf-8').read()).group(1)).items():
            covers.setdefault(k, ms)
    totals = {k: sum(files(t) for t in dash['tasks'] if (t.get('fr') or t['m'])[:7] in ms)
              + sum(i['f'] for i in sheet['items'] if i['m'] in ms) for k, ms in covers.items()}
    open(p, 'w', encoding='utf-8').write(
        '// Files Delivered per month, exactly as on the Creative Requests Board. Generated by tools/sync_board.py.\n'
        f'window.BOARD_MONTHS = {json.dumps(covers)};\nwindow.BOARD_TOTALS = {json.dumps(totals)};\n')
    print('totals', totals)
    return bad


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:]))
