"""Delete images in thumbs/ that no data file or page references any more."""
import glob, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
used = set()
for f in glob.glob(os.path.join(ROOT, 'data', '*.js')) + [os.path.join(ROOT, 'index.html'), os.path.join(ROOT, 'styles.css')]:
    used |= set(re.findall(r'thumbs/[\w.-]+', open(f, encoding='utf-8').read()))
gone = [p for p in glob.glob(os.path.join(ROOT, 'thumbs', '*')) if 'thumbs/' + os.path.basename(p) not in used]
for p in gone:
    os.remove(p)
print(f'removed {len(gone)} unused images, {len(used)} in use')
