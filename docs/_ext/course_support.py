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

"""Course-wide page features that the stock theme does not provide.

- ``{learning-objectives}`` directive: a styled admonition (HTML) and a plain
  heading plus content (Markdown twin).
- Video files referenced as images render as HTML5 ``<video>`` elements.
- The Markdown ``rel=alternate`` hint and the footer privacy links.
- The SPDX license comment at the top of each included HTML fragment is left
  out of the built pages.
- Sidebar "Resources" block and a "View as Markdown" button (templates in
  ``docs/_templates``).

Pages load no third-party tracking or consent-banner scripts.
"""

from __future__ import annotations

import posixpath
import re
import time
import urllib.parse

from docutils import nodes
from sphinx.util.docutils import SphinxDirective

__version__ = "0.1"

_SKIP_PAGES = {"search", "genindex", "py-modindex"}
_VIDEO_TYPES = {".mp4": "video/mp4", ".webm": "video/webm", ".ogg": "video/ogg"}


# -- Learning objectives block ------------------------------------------------

class course_block(nodes.Admonition, nodes.Element):
    """A titled, classed admonition."""


def _visit_block_html(self, node):
    self.visit_admonition(node)
    self.body.append(f'<p class="admonition-title">{self.encode(node["title"])}</p>\n')


def _depart_block_html(self, node):
    self.depart_admonition(node)


def _visit_block_markdown(self, node):
    self.add(f"#### {node['title']}", prefix_eol=2)


def _depart_block_markdown(self, node):
    self.add("", prefix_eol=1)


class LearningObjectives(SphinxDirective):
    has_content = True
    optional_arguments = 1
    final_argument_whitespace = True

    def run(self):
        title = self.arguments[0].strip() if self.arguments else "Learning Objectives"
        block = course_block()
        block["title"] = title
        block["classes"] = ["course-block", "course-objectives"]
        self.state.nested_parse(self.content, self.content_offset, block)
        return [block]


# -- Video files as <video> -----------------------------------------------------

class _VideoImageMixin:
    def visit_image(self, node):
        uri = node["uri"]
        ext = posixpath.splitext(uri.lower())[1]
        if ext in _VIDEO_TYPES and uri in self.builder.images:
            src = posixpath.join(
                self.builder.imgpath, urllib.parse.quote(self.builder.images[uri])
            )
            node["uri"] = src
            self.body.append('<video controls autoplay loop muted playsinline width="100%">')
            self.body.append(f'<source src="{src}" type="{_VIDEO_TYPES[ext]}">')
            self.body.append("Your browser does not support the video tag.")
            self.body.append("</video>")
            return
        super().visit_image(node)


def _install_video_translator(app):
    if app.builder.format != "html":
        return
    base = app.registry.translators.get(app.builder.name) or app.builder.default_translator_class
    app.set_translator(
        app.builder.name, type("CourseHTMLTranslator", (_VideoImageMixin, base), {}), override=True
    )


# -- Page context ---------------------------------------------------------------

def _page_context(app, pagename, templatename, context, doctree):
    if app.builder.format != "html":
        return

    # Machine-readable pointer to the page's Markdown twin.
    if doctree and pagename not in _SKIP_PAGES:
        href = f'{pagename.split("/")[-1]}.html.md'
        context["course_md_href"] = href
        context["metatags"] += (
            f'<link rel="alternate" type="text/markdown" href="{href}" '
            'title="Markdown version of this page" />'
        )

    context["course_copyright_year"] = time.strftime("%Y")

    # One privacy entry, labeled "Your Privacy Choices".
    links = context.get("theme_footer_links")
    if links:
        updated, seen = [], False
        for link in links:
            name = link.get("name")
            if name == "Do Not Sell or Share My Data":
                continue
            if name in ("Manage My Privacy", "Your Privacy Choices"):
                if seen:
                    continue
                seen = True
                link = {**link, "name": "Your Privacy Choices"}
            updated.append(link)
        context["theme_footer_links"] = updated


_SPDX_COMMENT = re.compile(r"\A\s*<!--\s*SPDX-FileCopyrightText:.*?-->\s*", re.S)


def _strip_raw_license_headers(app, doctree):
    """Drop the SPDX license comment that heads each included HTML fragment.

    The header stays in the source file; the built page and its Markdown twin
    don't need a copy per include.
    """
    for node in doctree.findall(nodes.raw):
        text = node.astext()
        stripped = _SPDX_COMMENT.sub("", text, count=1)
        if stripped != text:
            node.children = [nodes.Text(stripped)]


def setup(app):
    app.add_node(
        course_block,
        override=True,
        html=(_visit_block_html, _depart_block_html),
        markdown=(_visit_block_markdown, _depart_block_markdown),
    )
    app.add_directive("learning-objectives", LearningObjectives)
    app.connect("builder-inited", _install_video_translator)
    app.connect("html-page-context", _page_context)
    app.connect("doctree-read", _strip_raw_license_headers)
    return {"version": __version__, "parallel_read_safe": True, "parallel_write_safe": True}
