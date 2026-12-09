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

// YouTube-style controls for course videos that carry a chapters track.
// Plain JS, no dependencies. Clips without <track kind="chapters"> are not touched,
// and the native controls stay in place until this script has built its own.
(() => {
  const ICON = {
    play: "M8 5v14l11-7z",
    pause: "M6 5h4v14H6zM14 5h4v14h-4z",
    full: "M5 5h5v2H7v3H5zM14 5h5v5h-2V7h-3zM5 14h2v3h3v2H5zM17 14h2v5h-5v-2h3z",
    exit: "M8 5h2v5H5V8h3zM14 5h2v3h3v2h-5zM5 14h5v5H8v-3H5zM14 14h5v2h-3v3h-2z",
  };
  const icon = (name) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICON[name]}"/></svg>`;
  const clamp = (n, lo, hi) => Math.min(hi, Math.max(lo, n));
  const fmt = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
  const toSeconds = (text) => text.trim().replace(",", ".").split(":").map(Number).reduce((a, p) => a * 60 + p, 0);

  // Minimal WebVTT reader: "start --> end" line followed by the cue title.
  const parseVtt = (source) => {
    const cues = [];
    source.replace(/\r/g, "").split(/\n{2,}/).forEach((block) => {
      const lines = block.split("\n").filter(Boolean);
      const at = lines.findIndex((line) => line.includes("-->"));
      if (at < 0) return;
      const [start, end] = lines[at].split("-->").map((part) => toSeconds(part.trim().split(/\s+/)[0]));
      const title = lines.slice(at + 1).join(" ").trim();
      if (title) cues.push({ start, end, title });
    });
    return cues;
  };

  const make = (tag, className, attrs = {}) => {
    const node = document.createElement(tag);
    node.className = className;
    Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
    return node;
  };

  const build = (video, cues) => {
    const total = cues[cues.length - 1].end;
    const player = make("span", "vc-player", { tabindex: "0", role: "group", "aria-label": "Video player with chapters" });
    video.parentNode.insertBefore(player, video);
    player.append(video); // moving a video pauses it, so restart autoplay clips below
    video.removeAttribute("controls");
    if (video.autoplay) video.play().catch(() => {});
    player.dataset.clip = (video.currentSrc || (video.querySelector("source") || {}).src || "").split("/").pop().replace(/\.[^.]+$/, "");

    const segs = cues.map((cue) => {
      const seg = make("button", "vc-seg", { type: "button", "aria-label": `${cue.title}, ${fmt(cue.start)}` });
      seg.style.flexGrow = cue.end - cue.start;
      seg.innerHTML = '<span class="vc-seg-bar"><span class="vc-seg-fill"></span></span>';
      return seg;
    });
    const progress = make("span", "vc-progress", { role: "group", "aria-label": "Chapters" });
    progress.append(...segs);
    const playBtn = make("button", "vc-btn", { type: "button" });
    const time = make("span", "vc-time");
    const title = make("span", "vc-title");
    const fullBtn = make("button", "vc-btn vc-full", { type: "button" });
    const row = make("span", "vc-row");
    row.append(playBtn, time, title, fullBtn);
    const controls = make("span", "vc-controls");
    controls.append(progress, row);
    const tip = make("span", "vc-tip");
    const tipTitle = make("span", "vc-tip-title");
    const tipTime = make("span", "vc-tip-time");
    tip.append(tipTitle, tipTime);
    player.append(controls, tip);

    const length = () => (isFinite(video.duration) && video.duration) || total;
    const seek = (time_) => { video.currentTime = clamp(time_, 0, length() - 0.05); update(); };
    const toggle = () => (video.paused ? video.play().catch(() => {}) : video.pause());

    let current = -1;
    function update() {
      const t = video.currentTime;
      let now = 0;
      cues.forEach((cue, i) => {
        if (t >= cue.start) now = i;
        segs[i].firstChild.firstChild.style.width = clamp((t - cue.start) / (cue.end - cue.start), 0, 1) * 100 + "%";
      });
      time.textContent = `${fmt(t)} / ${fmt(length())}`;
      if (now === current) return;
      current = now;
      title.textContent = cues[now].title;
      segs.forEach((seg, i) => (i === now ? seg.setAttribute("aria-current", "step") : seg.removeAttribute("aria-current")));
    }
    const sync = () => {
      playBtn.innerHTML = icon(video.paused ? "play" : "pause");
      playBtn.setAttribute("aria-label", video.paused ? "Play" : "Pause");
      player.classList.toggle("vc-paused", video.paused);
    };
    const frame = () => { update(); if (!video.paused) requestAnimationFrame(frame); };
    ["timeupdate", "seeked", "loadedmetadata", "durationchange"].forEach((name) => video.addEventListener(name, update));
    ["play", "pause"].forEach((name) => video.addEventListener(name, sync));
    video.addEventListener("play", () => requestAnimationFrame(frame));

    // Fullscreen goes on the wrapper, so the controls stay on top of the video.
    const fsElement = () => document.fullscreenElement || document.webkitFullscreenElement;
    const fullscreen = () => {
      if (fsElement() === player) (document.exitFullscreen || document.webkitExitFullscreen).call(document);
      else if (player.requestFullscreen) player.requestFullscreen();
      else if (player.webkitRequestFullscreen) player.webkitRequestFullscreen();
      else if (video.webkitEnterFullscreen) video.webkitEnterFullscreen(); // iPhone: native player, no overlay
    };
    const fsSync = () => {
      fullBtn.innerHTML = icon(fsElement() === player ? "exit" : "full");
      fullBtn.setAttribute("aria-label", fsElement() === player ? "Exit fullscreen" : "Fullscreen");
    };
    ["fullscreenchange", "webkitfullscreenchange"].forEach((name) => document.addEventListener(name, fsSync));
    fullBtn.addEventListener("click", fullscreen);
    playBtn.addEventListener("click", toggle);

    // Tap to show on touch screens; a tap while the controls are showing pauses.
    let pointerType = "mouse";
    let hideTimer;
    const reveal = () => {
      player.classList.add("vc-show");
      clearTimeout(hideTimer);
      hideTimer = setTimeout(() => player.classList.remove("vc-show"), 3000);
    };
    player.addEventListener("pointerdown", (event) => { pointerType = event.pointerType; }, true);
    video.addEventListener("click", () => {
      const touch = pointerType === "touch";
      if (touch && !video.paused && !player.classList.contains("vc-show")) return reveal();
      toggle();
      if (touch) reveal();
    });
    video.addEventListener("dblclick", fullscreen);

    // Scrubbing: the pointer position maps onto the segment under it, gaps included.
    const locate = (x) => {
      let i = segs.findIndex((seg) => x < seg.getBoundingClientRect().right + 1.5);
      if (i < 0) i = segs.length - 1;
      const box = segs[i].getBoundingClientRect();
      const cue = cues[i];
      return { i, t: cue.start + clamp((x - box.left) / box.width, 0, 1) * (cue.end - cue.start) };
    };
    const showTip = (spot, x) => {
      tipTitle.textContent = cues[spot.i].title;
      tipTime.textContent = fmt(spot.t);
      const box = player.getBoundingClientRect();
      const half = tip.offsetWidth / 2 + 6;
      tip.style.left = clamp(x - box.left, half, box.width - half) + "px";
      tip.classList.add("vc-tip-on");
    };
    const hideTip = () => tip.classList.remove("vc-tip-on");
    let dragging = false;
    const controlsShown = () => pointerType !== "touch" || video.paused || player.classList.contains("vc-show");
    progress.addEventListener("pointerdown", (event) => {
      if (!controlsShown()) return reveal();
      dragging = true;
      progress.setPointerCapture(event.pointerId);
      const spot = locate(event.clientX);
      seek(spot.t);
      showTip(spot, event.clientX);
    });
    progress.addEventListener("pointermove", (event) => {
      if (event.pointerType === "touch" && !dragging) return;
      const spot = locate(event.clientX);
      showTip(spot, event.clientX);
      if (dragging) seek(spot.t);
    });
    const release = (event) => { dragging = false; if (event.pointerType === "touch") hideTip(); };
    progress.addEventListener("pointerup", release);
    progress.addEventListener("pointercancel", release);
    progress.addEventListener("pointerleave", () => { if (!dragging) hideTip(); });
    segs.forEach((seg, i) => {
      // Keyboard activation (click with no pointer) jumps to the chapter start.
      seg.addEventListener("click", (event) => { if (event.detail === 0) seek(cues[i].start); });
      seg.addEventListener("focus", () => {
        if (!seg.matches(":focus-visible")) return;
        const box = seg.getBoundingClientRect();
        showTip({ i, t: cues[i].start }, box.left + Math.min(box.width / 2, 40));
      });
      seg.addEventListener("blur", hideTip);
    });

    // Keyboard: Space or K play/pause, arrows seek 5 s, F fullscreen. Buttons keep their own Space/Enter.
    player.addEventListener("keydown", (event) => {
      if (event.altKey || event.ctrlKey || event.metaKey) return;
      const key = event.key.toLowerCase();
      const onButton = event.target.closest("button");
      if (key === "k" || (key === " " && !onButton)) toggle();
      else if (key === "arrowleft" || key === "arrowright") seek(video.currentTime + (key === "arrowright" ? 5 : -5));
      else if (key === "f") fullscreen();
      else return;
      event.preventDefault();
    });

    if (!(player.requestFullscreen || player.webkitRequestFullscreen || video.webkitEnterFullscreen)) fullBtn.hidden = true;
    sync();
    fsSync();
    update();
  };

  const init = () => {
    document.querySelectorAll("video").forEach((video) => {
      const track = video.querySelector('track[kind="chapters"]');
      if (!track || video.dataset.chaptersReady) return;
      video.dataset.chaptersReady = "1";
      fetch(track.getAttribute("src") || track.src)
        .then((response) => (response.ok ? response.text() : Promise.reject(response.status)))
        .then((text) => { const cues = parseVtt(text); if (cues.length) build(video, cues); })
        .catch(() => {});
    });
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
