"""Group Playables rows of the Builder list into one entry per game (month by Creation Date)."""
import collections, re

NETS = r'(Applovin|AppLovin|FB|Facebook|Moloco|Smadex|Liftoff|Mintegral|Google|Meta|Unity|Vungle|Ironsource|IronSource|Tiktok|TikTok)'
SUB = re.compile(r'^(?P<game>.+?)(?P<var>\d*click|End|V\d+|\d+)?' + NETS + r'$')


def nice(game):
    s = re.sub(r'(?<=[a-z])(?=[A-Z0-9])|(?<=[0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])', ' ', game)
    return re.sub(r'\s+', ' ', s).strip()


def games_for(prows):
    """prows: [product, sub concept, artist/studio, network, creation date] for one month's Playables rows."""
    out = collections.OrderedDict()
    for product, sub, studio, net, _date in prows:
        m = SUB.match(sub.strip())
        game, var = (m.group('game'), m.group('var') or '') if m else (sub.strip(), '')
        t = re.match(r'^(.+?)(30s|Full)$', game)  # Sett's 30s / Full cuts are versions of the same game
        if t:
            game, var = t.group(1), t.group(2)
        key = (product, nice(game))
        g = out.setdefault(key, {'game': key[1], 'brand': 'RP' if product == 'RP' else 'LS', 'vars': set(),
                                 'nets': set(), 'files': 0, 'studio': studio.replace('External', '')})
        g['vars'].add(var); g['nets'].add(net.strip().lower()); g['files'] += 1
    return [{'game': g['game'], 'brand': g['brand'], 'versions': len(g['vars']), 'files': g['files'],
             'networks': len(g['nets']), 'studio': g['studio']} for g in out.values()]
