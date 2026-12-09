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

"""Normalize Sphinx warnings and compare them to the committed baseline.

check_warnings.py compare WARNINGS_FILE BASELINE   exit 1 on any new warning
check_warnings.py write   WARNINGS_FILE BASELINE   regenerate the baseline

Normalization: absolute paths become docs-relative, ':<line>:' is dropped,
temp/home paths are collapsed, and lines are sorted. Duplicates are kept, so a
repeated warning counts as new.
"""
import collections
import re
import sys
from pathlib import Path

DOCS = str(Path(__file__).resolve().parents[1])


def normalize(path):
    out = []
    for line in Path(path).read_text(errors='replace').splitlines():
        line = line.rstrip()
        if not line:
            continue
        line = line.replace(DOCS + '/', '')
        line = re.sub(r'^([^\s:]+\.(?:md|rst|py|html)):\d+:', r'\1:', line)
        line = re.sub(r'(?<![\w.])/(?:home|tmp|Users)/\S*?/(?=[\w.-]+\.\w+\b)', '', line)
        out.append(line)
    return sorted(out)


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ('compare', 'write'):
        sys.exit(__doc__)
    mode, warn_file, base_file = sys.argv[1:]
    cur = normalize(warn_file)
    if mode == 'write':
        Path(base_file).write_text(''.join(l + '\n' for l in cur))
        print(f'wrote {len(cur)} warning line(s) to {base_file}')
        return
    base = normalize(base_file)
    new = collections.Counter(cur) - collections.Counter(base)
    gone = collections.Counter(base) - collections.Counter(cur)
    for line, n in new.items():
        print(f'NEW WARNING (x{n}): {line}')
    for line, n in gone.items():
        print(f'note: baseline warning no longer seen (x{n}): {line}'
              ' -- run `make check-baseline` to shrink the baseline')
    print(f'warnings: {len(cur)} now, {len(base)} in baseline, {sum(new.values())} new')
    sys.exit(1 if new else 0)


if __name__ == '__main__':
    main()
