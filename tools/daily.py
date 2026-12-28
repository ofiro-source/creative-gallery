"""Daily gallery update, in four steps (see RUNBOOK.md, "Daily run"). The Creative Requests Board decides which tasks
and how many files each month has; Asana comments give the Drive link; the Builder tab gives playables and vendor videos.

  python3 tools/daily.py start  board.html            align the open months with the board; prints what to fetch
  python3 tools/daily.py rows   <key> values.json     load Builder rows (saved get_values answer, open-ended range A<row>:S)
  python3 tools/daily.py covers <key> [stories.json…] Drive links from comments + cover images (saved get_task_stories answers)
  python3 tools/daily.py finish board.html            build, check against the board, stamp; prints RESULT
"""
import collections, concurrent.futures as cf, datetime as dt, html, json, os, re, shutil, subprocess, sys, urllib.request
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_month, list_summary, sync_board  # noqa: E402
from playables import games_for  # noqa: E402

ROOT = build_month.ROOT
SRC, WORK, load, save = build_month.SRC, build_month.WORK, build_month.load, build_month.save
TODAY = dt.datetime.now(ZoneInfo('Asia/Jerusalem')).date()
VENDORS = ('WiderExternal', 'MilkshakeExternal')
slug = lambda game: 'pl-' + re.sub(r'\W+', '-', game.lower()).strip('-')


def board_data(path):
    s = open(path, encoding='utf-8').read()
    b = lambda i: json.loads(re.search(r'<script type="application/json" id="%s">(.*?)</script>' % i, s, re.S).group(1))
    return b('dash-data'), b('sheet-data')


def open_months(dash, sheet):
    """[(key, YYYY-MM)] to update today: the current month, and on days 1-5 the previous one too. Adds a new month's files."""
    months = load('months.json', [])
    prev = (TODAY.replace(day=1) - dt.timedelta(days=1)).strftime('%Y-%m')
    now = TODAY.strftime('%Y-%m')
    has = any((t.get('fr') or t['m'])[:7] == now for t in dash['tasks']) or any(i['m'] == now for i in sheet['items'])
    if has and not any(m['month'] == now for m in months):
        last = load(months[-1]['key'] + '-list.json', {})
        key = TODAY.strftime('%b%y').lower()
        months.append({'key': key, 'month': now})
        save('months.json', months)
        save(f'{key}-tasks.json', [])
        save(f'{key}-list.json', {'tasks': last['tasks'], 'playables': [], 'externalVideos': [], 'lastRow': last['lastRow']})
        p = os.path.join(ROOT, 'index.html')
        s = open(p, encoding='utf-8').read()
        a = '<script src="data/board-totals.js'
        assert s.count(a) == 1
        open(p, 'w', encoding='utf-8').write(s.replace(a, f'<script src="data/{key}-data.js"></script>\n{a}'))
        print('NEW MONTH', key, now)
    return [(m['key'], m['month']) for m in months if m['month'] == now or (TODAY.day <= 5 and m['month'] == prev)]


def missing(key):
    return [t for t in load(f'{key}-tasks.json', []) if not t.get('hidden') and not (t.get('link') and t.get('thumb'))]


def start(board):
    dash, sheet = board_data(board)
    print('board: Asana', dash.get('gen') or dash.get('generated'), '| sheet read', sheet.get('read'))
    for key, month in open_months(dash, sheet):
        sync_board.main(key, month, board)
        lst = load(f'{key}-list.json', {})
        rows = [i['r'] for i in sheet['items'] if i['m'] == month and i.get('r')]
        print(f'READ {key} Builder!A{min(rows + [lst["lastRow"] + 1])}:S')
        need = missing(key)
        print(f'COMMENTS {key}', json.dumps([t['gid'] for t in need]))


def rows(key, path):
    """Rebuild the month's playables and vendor videos from the rows read; count task rows only once (after lastRow)."""
    month = next(m['month'] for m in load('months.json', []) if m['key'] == key)
    mm = f'{month[5:]}/{month[:4]}'
    d = json.load(open(path, encoding='utf-8'))
    first, vals = int(re.search(r'!A(\d+)', d['range']).group(1)), d['values']
    vals = [list(map(str, r)) + [''] * (19 - len(r)) for r in vals]
    lst = load(f'{key}-list.json', {})
    fresh = {'tasks': {}, 'playables': [], 'externalVideos': []}
    list_summary.add_rows(fresh, vals, mm)
    skip = max(0, lst['lastRow'] + 1 - first)
    tail = {'tasks': lst['tasks'], 'playables': [], 'externalVideos': []}
    list_summary.add_rows(tail, vals[skip:], mm)
    filled = [i for i, r in enumerate(vals) if r[18].strip()]
    lst.update(playables=fresh['playables'], externalVideos=fresh['externalVideos'],
               lastRow=max(lst['lastRow'], first + filled[-1] if filled else 0))
    save(f'{key}-list.json', lst)
    manual = load(f'{key}-manual.json', [])
    groups = collections.OrderedDict()
    for product, sub, it, artist, date in lst['externalVideos']:
        if artist in VENDORS:
            groups.setdefault(('RP' if product == 'RP' else 'LS', artist), []).append((sub, date, it))
    for (brand, artist), v in groups.items():
        c = next((m for m in manual if m.get('vendor') == artist and m['brand'].startswith(brand)), None)
        if not c:
            d0 = min(dt.datetime.strptime(x[1][:10], '%d/%m/%Y') for x in v)
            c = {'gid': f'{artist[:-8].lower()}-{brand.lower()}-{key}', 'vendor': artist, 'name': f'{brand} - {artist[:-8]} Videos',
                 'dept': 'UA', 'brand': 'RP (RealPrize)' if brand == 'RP' else 'LS (LoneStar)', 'creativeType': 'New Video Design',
                 'sizes': None, 'firstReady': d0.strftime('%Y-%m-%dT12:00:00+02:00'), 'link': '', 'hidden': False, 'thumb': ''}
            manual.append(c)
        # one video = Sub Concept + Iteration: the video's name may sit in either column
        c['concepts'], c['totalFiles'] = len({(x[0], x[2]) for x in v}), len(v)
    manual = [m for m in manual if not m.get('vendor') or (m['brand'][:2], m['vendor']) in groups]
    save(f'{key}-manual.json', manual)
    print(f'{key}: {len(lst["playables"])} playable rows, {sum(len(v) for v in groups.values())} vendor video rows, lastRow {lst["lastRow"]}')
    old, oldt = {}, {}  # a game seen in an earlier month keeps its image
    s = open(os.path.join(ROOT, 'data', 'playables-data.js'), encoding='utf-8').read()
    for m in re.finditer(r'\[\s*\{', s):
        for g in json.JSONDecoder().raw_decode(s[m.start():])[0]:
            oldt[g['game'], g['brand']] = g.get('thumb')
    links, th = load(f'{key}-playables-links.json', {}), load(f'{key}-playables-thumbs.json', {})
    for g in games_for(lst['playables']):
        if not th.get(g['game']) and oldt.get((g['game'], g['brand'])):
            th[g['game']] = oldt[g['game'], g['brand']]
        if not links.get(g['game']):
            n = next(first + i for i, r in enumerate(vals) if r[8] == 'Playables' and games_for([[r[6], r[10], r[14], r[16], r[18]]])[0]['game'] == g['game'])
            print(f'PLAYABLE LINK {key} "{g["game"]}" ({g["studio"]}): Builder!Q{n}')
    save(f'{key}-playables-links.json', links)
    save(f'{key}-playables-thumbs.json', th)
    for m in manual:
        if not (m.get('link') and m.get('thumb')):
            print(f'VENDOR CARD {key} "{m["name"]}" needs link/cover ({m["gid"]})')


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20)


def walk(folder, depth=0, path=''):
    """All files under a link-shared Drive folder: [(id, path)]."""
    try:
        s = fetch('https://drive.google.com/embeddedfolderview?id=' + folder).read().decode('utf8', 'replace')
    except Exception:
        return []
    out = []
    for m in re.finditer(r'<div class="flip-entry" id="entry-([\w-]+)".*?<a href="([^"]+)".*?flip-entry-title">(.*?)</div>', s, re.S):
        name = path + '/' + html.unescape(m[3])
        if '/folders/' in m[2]:
            out += walk(m[1], depth + 1, name) if depth < 3 else []
        else:
            out.append((m[1], name))
    return out


def score(name):
    n, s = name.lower(), 0
    if re.search(r'\.(psd|psb|ai|zip|rar|aep|prproj|ttf|otf|docx?|txt|mp3|wav|json|html?|svg|c4d|blend)$', n):
        return -99
    if re.search(r'proxy|/wf/|footage|/refs?/|reference|brief|assets?/|screenshot|work ?files?|/old|collect|/links?/|fonts?/', n):
        s -= 30
    s += 12 * ('thumb' in n) - 3 * ('nologo' in n)
    for k, v in (('1080x1920', 8), ('1080x1350', 7), ('1080x1080', 6), ('1200x1200', 6), ('1200x675', 4), ('1920x1080', 4)):
        if k in n.replace(' ', ''):
            s += v
            break
    s += 3 * bool(re.search(r'\.(png|jpe?g)$', n)) + 2 * bool(re.search(r'\.(mp4|mov|gif|webp)$', n))
    return s - n.count('/')


def cover(folder, dest):
    """Save a small preview of the folder's best final file (Drive renders a frame for videos). True when saved."""
    files = sorted(((score(n), n, i) for i, n in walk(folder)), key=lambda z: -z[0])
    for s, _n, i in [f for f in files if f[0] > -60][:6]:
        try:
            r = fetch(f'https://lh3.googleusercontent.com/d/{i}=w600')
            data = r.read()
        except Exception:
            continue
        if r.headers.get('Content-Type', '').startswith('image/') and len(data) > 1500:
            open(dest, 'wb').write(data)
            return True
    return False


def covers(key, *stories):
    folder = os.path.join(WORK, f'{key}-thumbs')
    os.makedirs(folder, exist_ok=True)
    said = {}
    for p in stories:
        for x in json.load(open(p, encoding='utf-8'))['data']:
            text = ' '.join(s.get('text') or '' for s in x.get('stories', []))
            said[x['task_id']] = list(dict.fromkeys(re.findall(r'drive\.google\.com/(?:drive/(?:u/\d+/)?folders/|open\?id=)([\w-]{15,})', text)))
    tasks = load(f'{key}-tasks.json', [])
    links = load(f'{key}-playables-links.json', {})
    th = load(f'{key}-playables-thumbs.json', {})
    manual = load(f'{key}-manual.json', [])
    fid = lambda u: (re.search(r'(?:folders/|id=)([\w-]{15,})', u or '') or [0, ''])[1]

    def task(t):
        own = fid(t.get('link'))
        options = [own] if own else said.get(t['gid'], [])[:3]
        for f in options:
            if t.get('thumb') or cover(f, os.path.join(folder, t['gid'] + '.jpg')):
                t['link'] = t.get('link') or 'https://drive.google.com/drive/folders/' + f
                return
        if options and not t.get('link'):
            t['link'] = 'https://drive.google.com/drive/folders/' + options[0]

    have = lambda n: os.path.isdir(folder) and any(f.rsplit('.', 1)[0] == n for f in os.listdir(folder))
    jobs = [t for t in tasks + manual if not t.get('hidden') and not (t.get('link') and t.get('thumb')) and not have(t['gid'])]
    games = [g for g in games_for(load(f'{key}-list.json', {})['playables']) if not th.get(g['game']) and fid(links.get(g['game'])) and not have(slug(g['game']))]
    with cf.ThreadPoolExecutor(8) as ex:
        list(ex.map(task, jobs))
        list(ex.map(lambda g: cover(fid(links[g['game']]), os.path.join(folder, slug(g['game']) + '.jpg')), games))
    save(f'{key}-tasks.json', tasks)
    save(f'{key}-manual.json', manual)
    for t in tasks + manual:
        if not t.get('hidden') and not t.get('link'):
            print(f'NO LINK {t["gid"]} {t["name"]}')
        if not t.get('hidden') and not t.get('thumb') and not have(t['gid']):
            print(f'NO COVER {t["gid"]} {t["name"]} -> work/{key}-thumbs/{t["gid"]}.jpg')
    for g in games_for(load(f'{key}-list.json', {})['playables']):
        if not th.get(g['game']) and not have(slug(g['game'])):
            print(f'NO COVER playable "{g["game"]}" ({g["studio"]}) -> work/{key}-thumbs/{slug(g["game"])}.jpg')


def finish(board):
    dash, sheet = board_data(board)
    tp = os.path.join(ROOT, 'data', 'board-totals.js')
    git = lambda *a: subprocess.run(['git', '-C', ROOT, *a], capture_output=True, text=True).stdout
    totals = lambda s: json.loads(re.search(r'BOARD_TOTALS = (.*?);', s).group(1))
    before = totals(git('show', 'HEAD:data/board-totals.js'))
    ok = True
    todo = open_months(dash, sheet)
    for key, month in todo:
        ok &= not sync_board.main(key, month, board)
        build_month.main(key, dt.date(int(month[:4]), int(month[5:]), 1).strftime('%B %Y'))
    now = totals(open(tp, encoding='utf-8').read())
    for key, _m in todo:
        s = open(os.path.join(ROOT, 'data', f'{key}-data.js'), encoding='utf-8').read()
        cards = sum(t['totalFiles'] for t in json.JSONDecoder().raw_decode(s[s.index('] = ') + 4:])[0])
        cards += sum(g['files'] for g in games_for(load(f'{key}-list.json', {})['playables']))
        if cards != now[key]:
            ok = False
            print(f'MISMATCH {key}: cards add up to {cards}, board says {now[key]}')
    for k, v in before.items():
        if now.get(k, 0) < v * 0.9:
            ok = False
            print(f'STOP {k}: the total fell from {v} to {now.get(k, 0)}; do not push')
    cur = TODAY.strftime('%Y-%m')
    out = []
    for m in load('months.json', []):
        d = dt.date(int(m['month'][:4]), int(m['month'][5:]), 1)
        live = m['month'] == cur
        out.append({'key': m['key'], 'label': d.strftime('%b %Y') + (' – so far' if live else ''),
                    'sub': f'Our work through {d.strftime("%B")}' + (' (so far)' if live else '')})
    open(os.path.join(ROOT, 'data', 'months.js'), 'w', encoding='utf-8').write(
        '// Month buttons after Nov 2026. Generated by tools/daily.py from src/months.json.\n'
        f'window.MONTH_LIST = {json.dumps(out, ensure_ascii=False)};\n')
    for tool in ('prune_thumbs.py', 'stamp.py'):
        subprocess.run([sys.executable, os.path.join(ROOT, 'tools', tool)], check=True)
    changed = bool(git('status', '--porcelain', '--', 'data', 'index.html', 'thumbs', 'src').strip())
    print('BEFORE', before, '\nNOW   ', now)
    print('RESULT', 'ok' if ok else 'PROBLEM', '|', 'changed' if changed else 'no changes')
    return 0 if ok else 1


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    sys.exit({'start': start, 'rows': rows, 'covers': covers, 'finish': finish}[cmd](*args) or 0)
