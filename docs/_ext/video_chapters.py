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

"""Chapter tracks for course videos.

A clip ``videos/NAME.mp4`` with a sibling ``videos/NAME.chapters.vtt`` gets a
``<track kind="chapters" srclang="en" default>`` inside its ``<video>`` element,
and the .vtt is copied next to the clip in ``_images/``. ``video-chapters.js`` (registered in conf.py)
turns that track into a tick bar and a row of clickable step labels. Clips
without a chapters file render exactly as before; pages need no markup.
"""

from __future__ import annotations

import re
import shutil
import urllib.parse
from pathlib import Path

__version__ = "0.1"

_SUFFIX = ".chapters.vtt"
_VIDEO = re.compile(
    r'(<video\b[^>]*>\s*<source src="([^"]*/)?([^"/]+)\.mp4"[^>]*>)'
)


def _find_files(app):
    app._video_chapters = {}
    src = Path(app.srcdir)
    for path in sorted(src.glob("**/videos/*" + _SUFFIX)):
        if "_build" in path.relative_to(src).parts:
            continue
        app._video_chapters[path.name[: -len(_SUFFIX)]] = path


def _add_tracks(app, pagename, templatename, context, doctree):
    chapters = getattr(app, "_video_chapters", {})
    body = context.get("body")
    if not chapters or not body or "<video" not in body:
        return

    def add(match):
        name = urllib.parse.unquote(match.group(3))
        if name not in chapters:
            return match.group(0)
        prefix = match.group(2) or ""
        track = (
            f'<track kind="chapters" src="{prefix}{match.group(3)}{_SUFFIX}" '
            'srclang="en" label="Chapters" default>'
        )
        return match.group(1) + track

    context["body"] = _VIDEO.sub(add, body)


def _copy_files(app, exception):
    if exception or app.builder.format != "html":
        return
    target = Path(app.outdir) / "_images"
    target.mkdir(parents=True, exist_ok=True)
    for path in getattr(app, "_video_chapters", {}).values():
        shutil.copyfile(path, target / path.name)


def setup(app):
    app.connect("builder-inited", _find_files)
    app.connect("html-page-context", _add_tracks)
    app.connect("build-finished", _copy_files)
    return {"version": __version__, "parallel_read_safe": True, "parallel_write_safe": True}
