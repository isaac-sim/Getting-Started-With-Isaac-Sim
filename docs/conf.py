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

# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information


import importlib.metadata
import sys
from pathlib import Path

from sphinx.application import Sphinx


# Local Sphinx extensions (code_walk, video_chapters, course_support) live in docs/_ext.
sys.path.insert(0, str(Path(__file__).resolve().parent / '_ext'))

project = 'Getting Started With Isaac Sim'
copyright = '2025 NVIDIA CORPORATION & AFFILIATES. All rights reserved'
author = 'NVIDIA'
release = importlib.metadata.version("learning_path")
print(release)

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = [
    'sphinx.ext.intersphinx',
    'myst_parser',
    'sphinx_design',
    'sphinx_copybutton',
    'sphinx_llm.txt',
    'sphinx_markdown_builder',
    'course_support',
    'code_walk',
    'video_chapters',
]

templates_path = ['_templates']
exclude_patterns = ['_build/**', '_includes/**', '_snippets/**', '_tools/**', 'building-and-importing-robots-in-isaac-sim/04a4-adding-servo-and-engine-settings.md', 'leveraging-ros-2-and-hil-in-isaac-sim/**']
myst_enable_extensions = ['colon_fence', 'html_image', 'attrs_inline', 'attrs_block']
myst_title_to_header = True
myst_number_code_blocks = ['python', 'py', 'usda', 'usd']
myst_links_external_new_tab = True
myst_heading_anchors = 3


# TODO: Remove the two following parameters when the theme is fixed
toc_object_entries_show_parents = 'hide'
maximum_signature_line_length = 70



# The published pages carry no raw source copies.
html_copy_source = False
html_show_sourcelink = False

# Static figures must not link to their image file (interactive diagrams are iframes).
html_scaled_image_link = False

html_theme = 'pydata_sphinx_theme'
html_static_path = ['_static']
html_css_files = ['course-blocks.css', 'module-types.css', 'learning-path.css', 'code-blocks.css', 'video-chapters.css', 'screenshots.css', 'tables.css']

# Reference examples and output have no copy shortcut (same setting as the Isaac Lab course).
copybutton_selector = "div:not(.view-code):not(.terminal-output) > div.highlight > pre"
html_js_files = [('interactive-diagram-embed.js', {'defer': 'defer'}), ('video-chapters.js', {'defer': 'defer'})]
html_theme_options = {
     "icon_links": [
        {
            "name": "YouTube",
            "url": "https://www.youtube.com/@NVIDIAOmniverse",
            "icon": "fab fa-youtube",
            "type": "fontawesome",
        },
        {
            "name": "Discord",
            "url": "https://discord.gg/nvidiaomniverse",
            "icon": "fa-brands fa-discord",
            "type": "fontawesome",
        },
        {
            "name": "Survey",
            "url": "https://surveys.hotjar.com/98510484-7ad7-4ddc-bfc4-1b7663827216?utm_source=getting-started-with-isaac-sim", 
            "icon": "fa-solid fa-comment",
            "type": "fontawesome",
        },
        {
            "name": "Home",
            "url": "https://docs.nvidia.com/learning/physical-ai/",
            "icon": "fa-solid fa-house",
            "type": "fontawesome",
        },
    ],
    "primary_sidebar_end": ["course-resources"],
    "content_footer_items": ["view-as-markdown"],
}



    

def _override_pager(app: Sphinx, pagename, templatename, context, doctree):
    """Let a page set its own Previous/Next targets.

    Front matter keys `pager-prev` and `pager-next` take a docname relative to
    the page (for example `02-preparing-the-simulation`). Used for parallel
    paths that shouldn't chain into each other.
    """
    import posixpath

    meta = context.get("meta") or {}
    for key in ("prev", "next"):
        target = meta.get(f"pager-{key}")
        if not target:
            continue
        docname = posixpath.normpath(posixpath.join(posixpath.dirname(pagename), target))
        if docname not in app.env.titles:
            raise ValueError(f"{pagename}: pager-{key} target '{target}' not found")
        context[key] = {
            "link": app.builder.get_relative_uri(pagename, docname),
            "title": app.env.titles[docname].astext(),
        }


def setup(app: Sphinx):
    app.connect("html-page-context", _override_pager)
