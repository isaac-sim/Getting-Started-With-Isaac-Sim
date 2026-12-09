#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright (c) 2025-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Audit built HTML for broken rendering.

Usage: audit_html.py BUILD_HTML_DIR

Flags (exit 1 if any): pipe tables rendered as paragraphs, raw MyST/markdown
syntax left in the text, empty or nested code wrappers, HTML inside code, ragged
or one-row tables, and missing local img/video/source/link/script targets.
Pages are checked in parallel; only bs4 is needed (html.parser, no lxml).
"""
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from bs4 import BeautifulSoup

RAW_PATTERNS = [
    r'```', r':::', r'\{code-block\}', r'\{list-table\}', r'\{figure\}', r'\{raw\}',
    r'\{dropdown\}', r'\{include\}', r'^:alt:', r'\s:alt:', r':class:', r':width:',
    r':file:', r'\{literalinclude\}', r'\{code-step\}', r'\{code-walk\}', r'\{learning-objectives',
    r'\{toctree\}', r'\{grid', r'\{note\}', r'\{math\}', r'\{only\}', r'\{ref\}', r'\{doc\}',
    r'\{download\}', r'\[[^\]]+\]\([^)]+\.md[^)]*\)', r'\*\*[A-Za-z]', r'\{[a-z-]+\}`',
]
RAW_RE = [(p, re.compile(p, re.M)) for p in RAW_PATTERNS]
WRAP_SEL = 'div.copy-code,div.view-code,div.terminal-output'
LINK_ATTRS = (('img', 'src'), ('video', 'src'), ('source', 'src'), ('a', 'href'),
              ('link', 'href'), ('script', 'src'), ('object', 'data'))
EXTERNAL = re.compile(r'(https?:|mailto:|#|data:|//|javascript)')


def audit_page(args):
    root, path = args
    rel = os.path.relpath(path, root)
    flags = []

    def flag(kind, text=''):
        flags.append((rel, kind, text[:140].replace('\n', ' ')))

    soup = BeautifulSoup(Path(path).read_text(encoding='utf-8', errors='replace'), 'html.parser')
    art = soup.select_one('article.bd-article') or soup.body
    if art is None:
        flag('no-article')
        return flags

    for p in art.find_all(['p', 'li', 'td', 'dd', 'h1', 'h2', 'h3', 'h4', 'div']):
        if p.name == 'div' and p.find(['p', 'li', 'div', 'pre']):
            continue
        if p.find_parent(['pre', 'code']):
            continue
        t = p.get_text()
        if p.name == 'p' and (re.search(r'\|\s*:?-{3,}', t) or t.count('|') >= 3):
            flag('pipe-table-as-text', t)
        for pat, rx in RAW_RE:
            if rx.search(t):
                flag('raw-syntax ' + pat, t)
                break

    for pre in art.find_all('pre'):
        txt = pre.get_text()
        if not txt.strip():
            flag('empty-code')
        if '```' in txt and 'markdown' not in str(pre.parent.get('class')):
            flag('fence-in-code', txt)
        if re.search(r'</?(div|span class="copy)', txt):
            flag('html-in-code', txt)

    for d in art.select(WRAP_SEL):
        if d.select_one(WRAP_SEL):
            flag('nested-code-wrap')
        if not d.find('pre'):
            flag('code-wrapper-without-pre', str(d))
        if 'highlight' not in str(d):
            flag('code-wrapper-without-highlight', str(d))

    for tbl in art.find_all('table'):
        rows = tbl.find_all('tr')
        if len(rows) < 2:
            flag('table-lt-2-rows', tbl.get_text())
        if len({len(r.find_all(['td', 'th'])) for r in rows}) > 1:
            flag('ragged-table', tbl.get_text())

    base = os.path.dirname(path)
    for tag, att in LINK_ATTRS:
        for e in soup.find_all(tag):
            u = e.get(att)
            if not u or EXTERNAL.match(u):
                continue
            u = u.split('#')[0].split('?')[0]
            if not u:
                continue
            p = os.path.normpath(os.path.join(base, u)) if not u.startswith('/') else root + u
            if not os.path.exists(p) and not os.path.exists(p + '.html'):
                flag('broken-' + tag, u)
    for v in art.find_all('video'):
        if not (v.get('src') or v.find('source')):
            flag('video-no-src')
    return flags


def main():
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        sys.exit(__doc__)
    root = os.path.abspath(sys.argv[1])
    pages = []
    for dirpath, dirnames, files in os.walk(root):
        dirnames[:] = [d for d in dirnames if not d.startswith('_')]
        for f in files:
            if f.endswith('.html') and f not in ('genindex.html', 'search.html'):
                pages.append((root, os.path.join(dirpath, f)))
    pages.sort()
    if not pages:
        sys.exit(f'audit_html: no HTML pages found under {root}')
    with ProcessPoolExecutor() as ex:
        results = list(ex.map(audit_page, pages, chunksize=4))
    flags = [f for r in results for f in r]
    for f in flags:
        print('AUDIT FAIL | ' + ' | '.join(f))
    print(f'audit_html: {len(pages)} pages, {len(flags)} finding(s)')
    sys.exit(1 if flags else 0)


if __name__ == '__main__':
    main()
