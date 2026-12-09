/*
   SPDX-FileCopyrightText: Copyright (c) 2025-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
   SPDX-License-Identifier: Apache-2.0

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

   http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
*/

/* Code walk (docs/_ext/code_walk.py): keeps one row active.
   Ported from the NV-DLI Microduck-Workshop code walk (web/assets/presentation.js):
   pointing at, focusing or clicking a row's note or code selects the row and it
   stays selected after the cursor leaves; scrolling selects the row near the top
   of the viewport unless the reader is hovering or has focus inside the walk.
   Without JavaScript the CSS :hover / :focus-within rules still highlight the row. */
(() => {
  const init = () => {
    for (const walk of document.querySelectorAll(".code-walk")) {
      const rows = [...walk.querySelectorAll(":scope > .code-walk-row")];
      if (!rows.length) continue;
      walk.classList.add("cw-js");
      const activate = (row) => rows.forEach((r) => r.classList.toggle("is-active", r === row));
      activate(rows.find((r) => r.classList.contains("code-walk-hl")) || rows[0]);
      const cells = [];
      for (const row of rows) {
        for (const cell of row.querySelectorAll(":scope > .code-walk-note, :scope > .code-walk-code")) {
          cells.push([cell, row]);
          if (cell.classList.contains("code-walk-note")) cell.tabIndex = 0;
          for (const ev of ["pointerenter", "focusin", "click"]) cell.addEventListener(ev, () => activate(row));
        }
      }
      if (!("IntersectionObserver" in window)) continue;
      const rowOf = new Map(cells.map(([cell, row]) => [cell, row]));
      const observer = new IntersectionObserver((entries) => {
        // The reader's pointer or keyboard focus wins over scrolling.
        if (walk.matches(":hover, :focus-within")) return;
        const visible = entries.filter((e) => e.isIntersecting);
        if (visible.length) activate(rowOf.get(visible[visible.length - 1].target));
      }, { rootMargin: "-20% 0px -55% 0px" });
      for (const row of rows) observer.observe(row.querySelector(":scope > .code-walk-note"));
    }
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
