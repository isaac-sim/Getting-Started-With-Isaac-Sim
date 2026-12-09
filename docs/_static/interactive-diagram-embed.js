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

// Share the page's actual Sphinx palette and theme with this isolated graphic.
(() => {
  const frames = () => document.querySelectorAll("iframe.interactive-learning-diagram");
  const tokenNames = [
    "--pst-color-background", "--pst-color-text-base", "--pst-color-text-muted",
    "--pst-color-surface", "--pst-color-primary", "--pst-font-family-base",
    "--nv-color-green",
  ];
  const syncTheme = (frame) => {
    const styles = getComputedStyle(document.documentElement);
    const tokens = Object.fromEntries(tokenNames.map(name => [name, styles.getPropertyValue(name).trim()])
      .filter(([, value]) => value));
    const theme = document.documentElement.dataset.theme ||
      (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    frame.contentWindow?.postMessage({ type: "interactive-learning-diagram:theme", theme, tokens }, window.location.origin);
  };

  // Accept resize/readiness messages only from the known diagram frames.
  window.addEventListener("message", (event) => {
    if (event.origin !== window.location.origin) return;
    frames().forEach((frame) => {
      if (event.source !== frame.contentWindow) return;
      if (event.data?.type === "interactive-learning-diagram:ready") syncTheme(frame);
      if (event.data?.type === "interactive-learning-diagram:resize" && Number.isFinite(event.data.height)) {
        frame.style.height = `${Math.max(120, Math.min(4000, event.data.height + 2))}px`;
      }
    });
  });

  new MutationObserver(() => frames().forEach(syncTheme)).observe(document.documentElement, {
    attributes: true, attributeFilter: ["data-theme", "data-mode", "style"],
  });
  document.addEventListener("DOMContentLoaded", () => frames().forEach(frame => {
    frame.addEventListener("load", () => syncTheme(frame));
    syncTheme(frame);
  }));
})();
