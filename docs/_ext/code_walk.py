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

"""Annotated code walkthrough: notes on the left, matching code on the right.

MyST usage::

    ::::{code-walk} xml
    :source: files/microduck.urdf
    :label: microduck.urdf, lines 1017-1026

    :::{code-step} Name and type
    :lines: 1017
    The `<joint>` element names the joint and picks its type.
    :::

    :::{code-step} Limits
    :highlight:
    :lines: 1022
    Each limit comes from the file.
    :::
    ::::

Each ``code-step`` has a title (the argument), a short note (the body, inline
markup allowed) and a code chunk. The chunk is either read from ``:source:``
with ``:lines: N`` or ``:lines: N-M`` (verbatim, 1-based), or written as a
fenced code block inside the step (use it to trim with a ``...`` line).
Hovering a row (its note or its code) tints the whole row green, with a green
bar; keyboard focus inside a row does the same. A small
script (``code-walk.js``, ported from the NV-DLI Microduck-Workshop) keeps one
row active: it starts on the first row (or the ``:highlight:`` row), follows
hover, focus and click and stays put when the cursor leaves, and follows
scrolling when the reader is not pointing at the walk. Notes are tab stops.
Without JavaScript the CSS ``:hover`` / ``:focus-within`` rules still work.
Everything is real text rendered with Pygments and the theme's own colors:
no images, no CDN.
"""

from __future__ import annotations

from pathlib import Path

from docutils import nodes
from docutils.parsers.rst import Directive, directives
from sphinx import addnodes
from sphinx.util.docutils import SphinxDirective

__version__ = "0.1"


def _box(classes, *children):
    node = nodes.container(classes=["code-walk-" + c for c in classes])
    node.extend(children)
    return node


def _parse_lines(spec: str, total: int, where: str):
    spec = spec.strip()
    try:
        if "-" in spec:
            a, b = (int(p) for p in spec.split("-", 1))
        else:
            a = b = int(spec)
    except ValueError:
        raise ValueError(f"{where}: bad :lines: value {spec!r} (use N or N-M)")
    if not (1 <= a <= b <= total):
        raise ValueError(f"{where}: :lines: {spec} is outside the file (1-{total})")
    return a, b


class CodeStep(SphinxDirective):
    required_arguments = 1
    final_argument_whitespace = True
    has_content = True
    option_spec = {
        "lines": directives.unchanged,
        "highlight": directives.flag,
    }

    def run(self):
        title_nodes, _msgs = self.state.inline_text(self.arguments[0], self.lineno)
        body = nodes.container()
        self.state.nested_parse(self.content, self.content_offset, body)
        code = None
        note = []
        for child in body.children:
            if code is None and isinstance(child, nodes.literal_block):
                code = child
            else:
                note.append(child)

        # Title in bold, run into the first paragraph like a lead-in.
        strong = nodes.strong("", "", *title_nodes)
        if note and isinstance(note[0], nodes.paragraph):
            note[0].insert(0, nodes.Text(" "))
            note[0].insert(0, strong)
        else:
            note.insert(0, nodes.paragraph("", "", strong))

        row = _box(["row"])
        row["cw_lines"] = self.options.get("lines")
        row["cw_highlight"] = "highlight" in self.options
        row["cw_code"] = code
        row["cw_note"] = note
        row["cw_where"] = f"{self.env.docname}:{self.lineno}"
        return [row]


class CodeWalk(SphinxDirective):
    optional_arguments = 1
    has_content = True
    option_spec = {
        "source": directives.unchanged,
        "label": directives.unchanged,
        "link-text": directives.unchanged,
    }

    def run(self):
        language = self.arguments[0] if self.arguments else "xml"
        source = self.options.get("source")
        file_lines = None
        rel = None
        if source:
            rel, absolute = self.env.relfn2path(source)
            self.env.note_dependency(absolute)
            file_lines = Path(absolute).read_text(encoding="utf-8").split("\n")
            if file_lines and file_lines[-1] == "":
                file_lines.pop()

        holder = nodes.container()
        self.state.nested_parse(self.content, self.content_offset, holder)
        rows = [r for r in holder.children if "code-walk-row" in r.get("classes", [])]
        if not rows:
            return [self.state.document.reporter.warning(
                "code-walk needs at least one code-step", line=self.lineno)]

        out_rows = []
        for number, row in enumerate(rows, start=1):
            code = row["cw_code"]
            if row["cw_lines"]:
                if file_lines is None:
                    raise self.error("code-step :lines: needs :source: on the code-walk")
                a, b = _parse_lines(row["cw_lines"], len(file_lines), row["cw_where"])
                text = "\n".join(file_lines[a - 1:b])
                code = nodes.literal_block(text, text)
            if code is None:
                raise self.error(f"{row['cw_where']}: code-step has no code chunk")
            code["language"] = language
            code["force"] = True
            code["linenos"] = False
            code["classes"] = [c for c in code.get("classes", []) if c != "code-block"]

            note_cell = _box(["note"], *row["cw_note"])
            code_cell = _box(["code"], code)
            classes = ["code-walk-row"]
            if row["cw_highlight"]:
                classes.append("code-walk-hl")
            if number == 1:
                classes.append("code-walk-first")
            if number == len(rows):
                classes.append("code-walk-last")
            out = nodes.container(classes=classes)
            out.extend([note_cell, code_cell])
            out_rows.append(out)

        # Header over the code pane: label on the left, source link on the right.
        label = self.options.get("label") or (Path(rel).name if rel else language)
        head_items = [nodes.inline(label, label, classes=["code-walk-label"])]
        if rel:
            text = self.options.get("link-text", "Full source \u2197")
            ref = addnodes.download_reference(
                "", "", nodes.literal(text, text, classes=["xref", "download", "myst"]),
                refdoc=self.env.docname, reftarget=source, refexplicit=True,
                classes=["code-walk-link"])
            # Plain text link, not code-styled.
            ref.children[0].replace_self(nodes.inline(text, text))
            head_items.append(ref)
        header = _box(["header"], *head_items)

        walk = nodes.container(classes=["code-walk"])
        walk.append(header)
        walk.extend(out_rows)
        return [walk]


def setup(app):
    app.add_directive("code-walk", CodeWalk)
    app.add_directive("code-step", CodeStep)
    app.add_css_file("code-walk.css")
    app.add_js_file("code-walk.js", defer="defer")
    return {"version": __version__, "parallel_read_safe": True, "parallel_write_safe": True}
