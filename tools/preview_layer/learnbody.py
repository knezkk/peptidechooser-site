# Learn body copy edits (local preview): plain, shorter sentences. Runs after learncopy.py, before learnpage.py.
import json, re, sys, os, html as H
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textkey import lookup  # release R1: old copy keys match with numbers and dates dropped, today's numbers carried
root = sys.argv[1]; here = os.path.dirname(os.path.abspath(__file__))
ED = json.load(open(os.path.join(here, 'learnbody.json'), encoding='utf-8'))
def enc(h):
    h = re.sub(r'\s*<a class="ref" href="#src-(\d+)"[^>]*>[^<]*</a>', r'[\1]', h)
    h = re.sub(r'<a href="([^"]+)">([^<]*)</a>', r'{\2|\1}', h)
    h = re.sub(r'<strong>([^<]*)</strong>', r'**\1**', h)
    return h
def dec(t):
    t = re.sub(r'\[(\d+)\]', r'<a class="ref" href="#src-\1" data-n="\1">Source</a>', t)
    t = re.sub(r'\{([^|{}]+)\|([^{}]+)\}', r'<a href="\2">\1</a>', t)
    t = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', t)
    return t
by = {}
for e in ED: by.setdefault(e['slug'], {})[e['old']] = e['new']
done = miss = 0; ld = [0]; MISSED = []
for slug, m in by.items():
    f = os.path.join(root, 'learn', slug, 'index.html')
    if not os.path.isfile(f): continue
    s = open(f, encoding='utf-8').read(); left = dict(m); used = set(); NOW = {}; NEW = {}
    def sub(mm):
        tag, attrs, inner = mm.group(1), mm.group(2) or '', mm.group(3)
        k = enc(inner)
        ok, new = lookup(left, k)
        if ok is None: return mm.group(0)
        used.add(ok); NOW[ok] = k; NEW[ok] = new
        if '\n- ' in new and tag == 'p':
            head, *items = new.split('\n- ')
            return f'<p{attrs}>{dec(head)}</p><ul>' + ''.join(f'<li>{dec(i)}</li>' for i in items) + '</ul>'
        return f'<{tag}{attrs}>{dec(new)}</{tag}>'
    s = re.sub(r'<(p|li)((?: [^>]*)?)>(.*?)</\1>', sub, s, flags=re.S)
    # the same paragraph can appear twice (body and FAQ); apply leftovers already used
    # keep the FAQ schema in step with the visible answers
    def plain(t): return H.unescape(re.sub(r'<[^>]+>', '', dec(t).replace('<a class="ref"', '<x').replace('>Source</a>', '></x>'))).replace('Source', '')
    for k in used:
        a = json.dumps(re.sub(r'\s+', ' ', re.sub(r'\[\d+\]', '', re.sub(r'\{([^|{}]+)\|[^{}]+\}', r'\1', NOW[k].replace('**', '')))).strip(), ensure_ascii=False)[1:-1]
        b = json.dumps(re.sub(r'\s+', ' ', re.sub(r'\[\d+\]', '', re.sub(r'\{([^|{}]+)\|[^{}]+\}', r'\1', NEW[k].replace('**', '').replace('\n- ', ' ')))).strip(), ensure_ascii=False)[1:-1]
        if a in s: s = s.replace(a, b); ld[0] += 1
    done += len(used); miss += len(m) - len(used)
    if slug != 'are-peptides-legal-in-the-us':
        for k in m:
            if k not in used: print('MISS', slug, k[:70]); MISSED.append((slug, k))
    open(f, 'w', encoding='utf-8').write(s)
print('learn body paragraphs rewritten:', done, 'missed:', miss, 'faq schema answers synced:', ld[0])
# CH47 (owner Q2 A, ODOBRENO PRAVILA - Karlo - 5. 12. 2026): when the data changes a paragraph so an approved rewrite no longer
# matches (a new clinic plan, a new count), the page keeps the build's own sentence from data; listed here and in the run log, no stop
if MISSED: print('learnbody: %d approved paragraphs no longer match the data; the build\'s own sentence stays (listed above as MISS)' % len(MISSED))
