# Learn copy edits (local preview): plain-language quick answers. Runs before learnpage.py.
import json, re, sys, os, html as H
root = sys.argv[1]; here = os.path.dirname(os.path.abspath(__file__))
QA = json.load(open(os.path.join(here, 'learncopy.json'), encoding='utf-8'))
def refs(t):
    t = H.escape(t, quote=False)
    return re.sub(r'\[(\d+)\]', lambda m: f'<a class="ref" href="#src-{m.group(1)}" data-n="{m.group(1)}">[{m.group(1)}]</a>', t)
n = 0
for slug, txt in QA.items():
    f = os.path.join(root, 'learn', slug, 'index.html')
    if not os.path.isfile(f): continue
    s = open(f, encoding='utf-8').read()
    s2 = re.sub(r'(<section class="short-answer"[^>]*><h2[^>]*>.*?</h2>)\s*<p>.*?</p>', lambda m: m.group(1) + '<p>' + refs(txt) + '</p>', s, count=1, flags=re.S)
    if s2 != s: open(f, 'w', encoding='utf-8').write(s2); n += 1
print('learn quick answers rewritten:', n)
