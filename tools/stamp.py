"""Add ?v=<content hash> to the css/js links in index.html so browsers load fresh files after each update."""
import hashlib, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, 'index.html')
html = open(p, encoding='utf-8').read()

def stamp(m):
    attr, path = m.group(1), m.group(2)
    v = hashlib.sha1(open(os.path.join(ROOT, path), 'rb').read()).hexdigest()[:8]
    return f'{attr}="{path}?v={v}"'

html = re.sub(r'(src|href)="((?:js|data)/[\w.-]+\.js|styles\.css)(?:\?v=\w+)?"', stamp, html)
open(p, 'w', encoding='utf-8').write(html)
print('stamped')
