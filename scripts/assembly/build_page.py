#!/usr/bin/env python3
"""Inline data.json into page_template.html -> one self-contained index.html (the placement guide).
  python build_page.py data.json page_template.html index.html
Then publish index.html as a claude.ai artifact (private to the owner until he shares it)."""
import sys, json, html
for _s in (sys.stdout, sys.stderr): _s.reconfigure(errors='replace')   # Windows console (cp1252)
d = open(sys.argv[1], encoding='utf-8').read()
meta = json.loads(d)['meta']
page = open(sys.argv[2], encoding='utf-8').read()
page = page.replace('__TITLE__', html.escape(meta['title'])).replace('__DATA__', d.replace('<', '\\u003c'))
open(sys.argv[3], 'w', encoding='utf-8').write(page)
print('wrote', sys.argv[3], '%.0f kB' % (len(page.encode()) / 1024))
