// AITY Weihnachtsbaum 2026 — Entry Portal Logic (Deep-link redirect, 60-LED Hero Preview, 2-Button Flasher & Wood Sizes)
(function () {
  // 1. Immediate Permalink / Deep-Link Compatibility Redirect to simulator.html
  function checkSimulatorRedirect(loc) {
    const locationObj = loc || (typeof window !== "undefined" ? window.location : null);
    if (!locationObj) return false;
    const hash = (locationObj.hash || "").replace(/^#/, "");
    const search = locationObj.search || "";
    const searchParams = new URLSearchParams(search);
    const queryMode = searchParams.get("mode");

    const isSimHash =
      /^(ex\d+|99|99-unified|code\.99-unified(?:\.py)?|unified)$/i.test(hash) ||
      hash === "default" ||
      hash === "single" ||
      hash === "show" ||
      hash.startsWith("show&") ||
      hash.startsWith("mode=show") ||
      hash.startsWith("mode=single");

    const isSimQuery = queryMode === "show" || queryMode === "single";

    if (isSimHash || isSimQuery) {
      const target = `simulator.html${search}${locationObj.hash || ""}`;
      locationObj.replace(target);
      return true;
    }
    return false;
  }

  if (typeof window !== "undefined") {
    if (checkSimulatorRedirect(window.location)) {
      return;
    }
    window.addEventListener("hashchange", () => {
      checkSimulatorRedirect(window.location);
    });
  }

  // Exact 60-LED coordinates (x_mm, y_mm, segment_id) matching tannenbaum_layout.py
  const PIXEL_COORDS = [
    // Seg 0: Zweig Unten (0..17)
    [38.862, 8.912, 0], [37.076, 6.998, 0], [35.100, 5.281, 0], [32.956, 3.781, 0], [30.667, 2.512, 0], [28.257, 1.491, 0], [25.754, 0.726, 0], [23.184, 0.227, 0], [20.577, 0.000, 0], [17.960, 0.046, 0], [15.362, 0.365, 0], [12.812, 0.955, 0], [10.337, 1.807, 0], [7.965, 2.914, 0], [5.722, 4.262, 0], [3.631, 5.838, 0], [1.717, 7.623, 0], [0.000, 9.599, 0],
    // Seg 1: Zweig Mitte (18..31)
    [36.328, 14.954, 1], [33.885, 14.017, 1], [31.357, 13.340, 1], [28.773, 12.932, 1], [26.159, 12.796, 1], [23.546, 12.934, 1], [20.961, 13.344, 1], [18.434, 14.022, 1], [15.991, 14.961, 1], [13.660, 16.149, 1], [11.465, 17.576, 1], [9.432, 19.223, 1], [7.582, 21.074, 1], [5.936, 23.109, 1],
    // Seg 2: Zweig Oben (32..44)
    [36.468, 25.383, 2], [33.855, 25.247, 2], [31.243, 25.385, 2], [28.658, 25.795, 2], [26.131, 26.473, 2], [23.688, 27.412, 2], [21.357, 28.601, 2], [19.163, 30.027, 2], [17.130, 31.674, 2], [15.280, 33.525, 2], [13.634, 35.559, 2], [12.209, 37.754, 2], [11.022, 40.087, 2],
    // Seg 3: Stiel / Verbindungsbogen (45..49)
    [19.869, 39.313, 3], [21.903, 40.961, 3], [23.754, 42.812, 3], [25.401, 44.846, 3], [27.009, 46.640, 3],
    // Seg 4: Stern (50..59)
    [18.349, 58.095, 4], [17.189, 56.466, 4], [14.681, 63.964, 4], [16.589, 63.365, 4], [21.247, 66.711, 4], [21.207, 68.551, 4], [27.692, 64.094, 4], [25.796, 63.456, 4], [23.828, 57.956, 4], [25.013, 56.345, 4],
  ];

  const SEGMENT_NAMES = [
    "Zweig Unten (0–17)",
    "Zweig Mitte (18–31)",
    "Zweig Oben (32–44)",
    "Stiel (45–49)",
    "Stern (50–59)",
  ];

  const HERO_PALETTES = [
    {
      name: "Retro C9",
      slug: "retro-c9",
      colors: [
        [248, 48, 16],
        [46, 190, 62],
        [245, 185, 36],
        [32, 130, 245],
        [255, 110, 24],
      ],
    },
    {
      name: "Holly & Gold",
      slug: "holly-gold",
      colors: [
        [34, 180, 58],
        [235, 45, 38],
        [245, 198, 78],
        [48, 200, 88],
      ],
    },
    {
      name: "Polarlicht",
      slug: "polarlicht",
      colors: [
        [36, 210, 145],
        [48, 165, 235],
        [110, 235, 180],
        [230, 200, 95],
      ],
    },
    {
      name: "Kerzenschein",
      slug: "kerzenschein",
      colors: [
        [255, 180, 62],
        [242, 128, 32],
        [255, 214, 118],
        [218, 92, 22],
      ],
    },
    {
      name: "BEKB",
      slug: "bekb",
      colors: [
        [228, 0, 58],
        [138, 23, 37],
        [244, 248, 233],
        [167, 201, 187],
        [245, 214, 153],
        [228, 151, 118],
        [178, 120, 149],
        [200, 182, 208],
      ],
    },
  ];

  const WOOD_EDITIONS = {
    "40cm": {
      height: "40.0 cm",
      width: "27.9 cm",
      mdf: "6–12 mm MDF",
      tiles: "4× A4 Kacheln (2×2)",
      pdfAsset: "assets/cutout/pdfs/tree_cutout_a4_40cm.pdf",
      svgAsset: "assets/cutout/laser_stencils/40cm/tree_40cm_1to1.svg",
      zipName: "aity-xmas-tree-2026_40cm.zip",
    },
    "85cm": {
      height: "85.0 cm",
      width: "59.2 cm",
      mdf: "10–16 mm MDF",
      tiles: "15× A4 Kacheln (5×3)",
      pdfAsset: "assets/cutout/pdfs/tree_cutout_a4_85cm.pdf",
      svgAsset: "assets/cutout/laser_stencils/85cm/tree_85cm_1to1.svg",
      zipName: "aity-xmas-tree-2026_85cm.zip",
    },
    "105cm": {
      height: "105.0 cm",
      width: "73.2 cm",
      mdf: "10–16 mm MDF",
      tiles: "24× A4 Kacheln (6×4)",
      pdfAsset: "assets/cutout/pdfs/tree_cutout_a4_105cm.pdf",
      svgAsset: "assets/cutout/laser_stencils/105cm/tree_105cm_1to1.svg",
      zipName: "aity-xmas-tree-2026_105cm.zip",
    },
  };

  const SVG_NS = "http://www.w3.org/2000/svg";
  function svgEl(tag, attrs = {}) {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      node.setAttribute(k, String(v));
    }
    return node;
  }

  // 2. Hero Live 60-LED SVG Preview
  function initHeroTree() {
    const svg = document.getElementById("hero-tree-svg");
    const inspector = document.getElementById("hero-led-inspector");
    const paletteBtn = document.getElementById("btn-hero-palette");
    const outline = typeof window !== "undefined" ? window.XMAS_PCB_OUTLINE : null;
    if (!svg || !outline) return;

    svg.setAttribute("viewBox", outline.viewBox);

    function toSvg(x, y) {
      return [x + (111.0262 - outline.xOrigin), (68.551 - y) + (27.5500 - outline.yOrigin)];
    }

    const defs = svgEl("defs");
    const glowFilter = svgEl("filter", { id: "hero-led-glow", x: "-220%", y: "-220%", width: "540%", height: "540%" });
    glowFilter.appendChild(svgEl("feGaussianBlur", { stdDeviation: "1.15", result: "blur" }));
    defs.appendChild(glowFilter);
    svg.appendChild(defs);

    const boardGroup = svgEl("g", { id: "hero-pcb-board" });
    boardGroup.appendChild(svgEl("path", {
      d: outline.edgePath,
      fill: "#111613",
      stroke: "#c49a45",
      "stroke-width": "0.35",
      "stroke-linejoin": "round",
    }));

    if (outline.goldPath) {
      boardGroup.appendChild(svgEl("path", {
        d: outline.goldPath,
        fill: "#cfa24e",
        "fill-rule": "evenodd",
        opacity: "0.82",
        "pointer-events": "none",
      }));
    }
    if (outline.silkPath) {
      boardGroup.appendChild(svgEl("path", {
        d: outline.silkPath,
        fill: "#d6dfd8",
        "fill-rule": "evenodd",
        opacity: "0.32",
        "pointer-events": "none",
      }));
    }
    svg.appendChild(boardGroup);

    const glowGroup = svgEl("g", { id: "hero-pcb-glows" });
    const ledsGroup = svgEl("g", { id: "hero-pcb-leds" });
    svg.appendChild(glowGroup);
    svg.appendChild(ledsGroup);

    const ledNodes = [];
    let hoveredIdx = -1;
    let paletteIdx = 0;
    let modeIdx = 0;
    let speedIdx = 2; // 1.0x

    const HERO_MODES = ["Funkeln", "Lauflicht", "Welle", "Polar-Wirbel", "Segmente", "Berner Kantonalbank"];
    const HERO_MODE_SLUGS = ["funkeln", "lauflicht", "welle", "polar-wirbel", "segmente", "bekb"];
    const SPEED_FACTORS = [0.4, 0.7, 1.0, 1.5, 2.2];

    function normalizeToken(val) {
      return String(val || "")
        .trim()
        .toLowerCase()
        .replace(/&/g, "-")
        .replace(/[\s_]+/g, "-")
        .replace(/-+/g, "-")
        .replace(/^-|-$/g, "");
    }

    const PALETTE_ALIASES = {
      "0": 0, retro: 0, "retro-c9": 0, retroc9: 0, c9: 0,
      "1": 1, holly: 1, "holly-gold": 1, hollygold: 1,
      "2": 2, polarlicht: 2, polar: 2, aurora: 2,
      "3": 3, kerzenschein: 3, kerzen: 3, candle: 3,
      "4": 4, bekb: 4, "berner-kantonalbank": 4, kantonalbank: 4, himbeer: 4,
    };

    const MODE_ALIASES = {
      "0": 0, funkeln: 0, twinkle: 0,
      "1": 1, lauflicht: 1, chase: 1,
      "2": 2, welle: 2, wave: 2,
      "3": 3, "polar-wirbel": 3, polarwirbel: 3, wirbel: 3, vortex: 3,
      "4": 4, segmente: 4, segments: 4, segment: 4,
      "5": 5, bekb: 5, "berner-kantonalbank": 5, kantonalbank: 5,
    };

    function resolvePaletteToken(raw) {
      const key = normalizeToken(raw);
      if (key in PALETTE_ALIASES) return PALETTE_ALIASES[key];
      const idx = HERO_PALETTES.findIndex((p) => p.slug === key || normalizeToken(p.name) === key);
      return idx >= 0 ? idx : null;
    }

    function resolveModeToken(raw) {
      const key = normalizeToken(raw);
      if (key in MODE_ALIASES) return MODE_ALIASES[key];
      const idx = HERO_MODE_SLUGS.findIndex((s, i) => s === key || normalizeToken(HERO_MODES[i]) === key);
      return idx >= 0 ? idx : null;
    }

    function resolveSpeedToken(raw) {
      if (raw == null || raw === "") return null;
      const str = String(raw).trim().toLowerCase().replace(/x|×/g, "");
      const num = Number(str);
      if (!Number.isFinite(num)) return null;
      if (Number.isInteger(num) && num >= 0 && num < SPEED_FACTORS.length && str.indexOf(".") === -1) {
        // Prefer exact factor match for "1" (1.0x -> idx 2) over index 1
        const exactFactor = SPEED_FACTORS.indexOf(num);
        return exactFactor >= 0 ? exactFactor : num;
      }
      let bestIdx = 0;
      let bestDiff = Infinity;
      for (let i = 0; i < SPEED_FACTORS.length; i++) {
        const diff = Math.abs(SPEED_FACTORS[i] - num);
        if (diff < bestDiff) {
          bestDiff = diff;
          bestIdx = i;
        }
      }
      return bestDiff <= 0.35 ? bestIdx : null;
    }

    function parseHeroHash(rawHash) {
      const raw = (rawHash || "").replace(/^#/, "").trim();
      if (!raw) return null;

      let nextPalette = null;
      let nextMode = null;
      let nextSpeed = null;

      if (raw.includes("=")) {
        const params = new URLSearchParams(raw);
        const pVal = params.get("palette") ?? params.get("pal") ?? params.get("p");
        const mVal = params.get("mode") ?? params.get("modus") ?? params.get("m");
        const sVal = params.get("speed") ?? params.get("tempo") ?? params.get("s");
        if (pVal !== null) nextPalette = resolvePaletteToken(pVal);
        if (mVal !== null) nextMode = resolveModeToken(mVal);
        if (sVal !== null) nextSpeed = resolveSpeedToken(sVal);
      } else {
        const tokens = raw.split(/[+,/]+/).map((t) => decodeURIComponent(t).trim()).filter(Boolean);
        for (const tok of tokens) {
          const pIdx = resolvePaletteToken(tok);
          if (pIdx !== null && nextPalette === null) {
            nextPalette = pIdx;
            continue;
          }
          const mIdx = resolveModeToken(tok);
          if (mIdx !== null && nextMode === null) {
            nextMode = mIdx;
          }
        }
      }

      if (nextPalette === null && nextMode === null && nextSpeed === null) {
        return null;
      }
      return { palette: nextPalette, mode: nextMode, speed: nextSpeed };
    }

    // Precompute tree center & polar coordinates for Welle / Polar-Wirbel modes
    const CX = 19.43;
    const CY = 34.28;
    const pixelGeom = PIXEL_COORDS.map(([x, y, seg]) => {
      const dx = x - CX;
      const dy = y - CY;
      return {
        seg,
        r: Math.hypot(dx, dy),
        theta: Math.atan2(dy, dx),
      };
    });

    const trail = new Float32Array(PIXEL_COORDS.length);
    let lastHead = -1;

    for (let i = 0; i < PIXEL_COORDS.length; i++) {
      const [x, y, seg] = PIXEL_COORDS[i];
      const [sx, sy] = toSvg(x, y);

      const glow = svgEl("circle", {
        cx: sx.toFixed(2),
        cy: sy.toFixed(2),
        r: "2.35",
        fill: "#000000",
        opacity: "0",
        filter: "url(#hero-led-glow)",
        "pointer-events": "none",
      });
      glowGroup.appendChild(glow);

      const chip = svgEl("rect", {
        x: (sx - 0.85).toFixed(2),
        y: (sy - 0.85).toFixed(2),
        width: "1.7",
        height: "1.7",
        rx: "0.25",
        fill: "#222925",
        stroke: "#46524b",
        "stroke-width": "0.14",
        "data-led": i,
        style: "cursor:pointer;",
      });

      const onInspect = () => {
        hoveredIdx = i;
        if (inspector) {
          inspector.textContent = `LED #${i} · ${SEGMENT_NAMES[seg]}`;
        }
      };
      chip.addEventListener("pointerenter", onInspect);
      chip.addEventListener("click", onInspect);

      ledsGroup.appendChild(chip);
      ledNodes.push({ chip, glow, seg });
    }

    function updatePaletteLabel() {
      if (paletteBtn) {
        paletteBtn.textContent = `Palette: ${HERO_PALETTES[paletteIdx].name}`;
      }
    }

    function showStatus(text) {
      hoveredIdx = -1;
      if (inspector) {
        inspector.textContent = text;
      }
    }

    function syncHeroHash() {
      if (typeof window === "undefined" || !window.history || !window.history.replaceState) return;
      const parts = [
        `palette=${HERO_PALETTES[paletteIdx].slug}`,
        `mode=${HERO_MODE_SLUGS[modeIdx]}`,
      ];
      if (speedIdx !== 2) {
        parts.push(`speed=${SPEED_FACTORS[speedIdx]}`);
      }
      const targetHash = `#${parts.join("&")}`;
      if (window.location.hash !== targetHash) {
        window.history.replaceState(null, "", targetHash);
      }
    }

    function applyHeroHash() {
      if (typeof window === "undefined") return;
      const parsed = parseHeroHash(window.location.hash);
      if (!parsed) return;
      if (parsed.palette !== null) paletteIdx = parsed.palette;
      if (parsed.mode !== null) {
        modeIdx = parsed.mode;
        trail.fill(0);
        lastHead = -1;
      }
      if (parsed.speed !== null) speedIdx = parsed.speed;
      updatePaletteLabel();
      showStatus(
        `Modus ${modeIdx + 1}/${HERO_MODES.length}: ${HERO_MODES[modeIdx]} · ${HERO_PALETTES[paletteIdx].name} (${SPEED_FACTORS[speedIdx]}×)`
      );
    }

    function stepMode(delta) {
      modeIdx = (modeIdx + delta + HERO_MODES.length) % HERO_MODES.length;
      trail.fill(0);
      lastHead = -1;
      syncHeroHash();
      showStatus(`Modus ${modeIdx + 1}/${HERO_MODES.length}: ${HERO_MODES[modeIdx]} · ${HERO_PALETTES[paletteIdx].name}`);
    }

    function stepPalette(delta) {
      paletteIdx = (paletteIdx + delta + HERO_PALETTES.length) % HERO_PALETTES.length;
      updatePaletteLabel();
      syncHeroHash();
      showStatus(`Palette: ${HERO_PALETTES[paletteIdx].name} · Modus: ${HERO_MODES[modeIdx]}`);
    }

    function stepSpeed(delta) {
      const next = Math.max(0, Math.min(SPEED_FACTORS.length - 1, speedIdx + delta));
      speedIdx = next;
      syncHeroHash();
      showStatus(`Tempo: ${SPEED_FACTORS[speedIdx]}× · Modus: ${HERO_MODES[modeIdx]}`);
    }

    applyHeroHash();
    if (typeof window !== "undefined") {
      window.addEventListener("hashchange", applyHeroHash);
    }

    if (paletteBtn) {
      paletteBtn.addEventListener("click", () => stepPalette(1));
    }

    // Bind Taster D5 & Taster D6 with Single Tap (mode), Long Hold (palette), Double Tap (speed)
    function bindHeroButton(btnEl, stateEl, { onSingleTap, onLongHold, onDoubleTap }) {
      if (!btnEl || !stateEl) return;
      const TAP_WINDOW_MS = 320;
      const LONG_HOLD_MS = 520;
      const HOLD_REPEAT_MS = 320;

      let pressed = false;
      let longActive = false;
      let tapCount = 0;
      let tapTimer = null;
      let holdTimer = null;
      let repeatTimer = null;

      function clearHoldTimers() {
        if (holdTimer) {
          clearTimeout(holdTimer);
          holdTimer = null;
        }
        if (repeatTimer) {
          clearInterval(repeatTimer);
          repeatTimer = null;
        }
      }

      function setVisual(isDown) {
        btnEl.classList.toggle("is-pressed", isDown);
        btnEl.setAttribute("aria-pressed", String(isDown));
        stateEl.textContent = isDown ? "LOW" : "HIGH";
      }

      function pressDown() {
        if (pressed) return;
        pressed = true;
        longActive = false;
        setVisual(true);
        if (tapTimer) {
          clearTimeout(tapTimer);
          tapTimer = null;
        }
        clearHoldTimers();
        holdTimer = setTimeout(() => {
          if (!pressed) return;
          longActive = true;
          tapCount = 0;
          onLongHold();
          repeatTimer = setInterval(() => {
            if (pressed) onLongHold();
          }, HOLD_REPEAT_MS);
        }, LONG_HOLD_MS);
      }

      function releaseUp() {
        if (!pressed) return;
        pressed = false;
        setVisual(false);
        clearHoldTimers();

        if (longActive) {
          longActive = false;
          tapCount = 0;
          return;
        }

        tapCount += 1;
        if (tapCount >= 2) {
          tapCount = 0;
          if (tapTimer) {
            clearTimeout(tapTimer);
            tapTimer = null;
          }
          onDoubleTap();
        } else {
          tapTimer = setTimeout(() => {
            tapTimer = null;
            if (tapCount === 1) {
              tapCount = 0;
              onSingleTap();
            }
          }, TAP_WINDOW_MS);
        }
      }

      btnEl.addEventListener("pointerdown", (e) => {
        e.preventDefault();
        if (e.pointerId !== undefined) {
          btnEl.setPointerCapture?.(e.pointerId);
        }
        pressDown();
      });
      btnEl.addEventListener("pointerup", releaseUp);
      btnEl.addEventListener("pointercancel", releaseUp);
      btnEl.addEventListener("lostpointercapture", releaseUp);
      btnEl.addEventListener("keydown", (e) => {
        if ((e.key === " " || e.key === "Enter") && !e.repeat) {
          e.preventDefault();
          pressDown();
        }
      });
      btnEl.addEventListener("keyup", (e) => {
        if (e.key === " " || e.key === "Enter") {
          e.preventDefault();
          releaseUp();
        }
      });
      btnEl.addEventListener("blur", releaseUp);
    }

    bindHeroButton(
      document.getElementById("btn-hero-d5"),
      document.getElementById("hero-state-d5"),
      {
        onSingleTap: () => stepMode(-1),
        onLongHold: () => stepPalette(-1),
        onDoubleTap: () => stepSpeed(-1),
      }
    );

    bindHeroButton(
      document.getElementById("btn-hero-d6"),
      document.getElementById("hero-state-d6"),
      {
        onSingleTap: () => stepMode(1),
        onLongHold: () => stepPalette(1),
        onDoubleTap: () => stepSpeed(1),
      }
    );

    let lastNow = null;
    let phaseT = 0;

    function animateHero(now) {
      if (lastNow === null) lastNow = now;
      const dt = Math.min(0.1, Math.max(0, (now - lastNow) * 0.001));
      lastNow = now;
      phaseT += dt * SPEED_FACTORS[speedIdx];

      const pal = HERO_PALETTES[paletteIdx].colors;

      if (modeIdx === 1) {
        // Mode 1: Lauflicht
        const head = Math.floor(phaseT * 22) % ledNodes.length;
        if (head !== lastHead) {
          for (let i = 0; i < trail.length; i++) {
            trail[i] *= 0.62;
          }
          trail[head] = 1.0;
          lastHead = head;
        }
        for (let i = 0; i < ledNodes.length; i++) {
          const node = ledNodes[i];
          const base = pal[(i + node.seg) % pal.length];
          const v = trail[i];
          const r = Math.round(base[0] * v);
          const g = Math.round(base[1] * v);
          const b = Math.round(base[2] * v);
          const hex = `rgb(${r},${g},${b})`;
          node.chip.setAttribute("fill", hex);
          node.glow.setAttribute("fill", hex);
          node.glow.setAttribute("opacity", hoveredIdx === i ? "0.9" : (v * 0.7).toFixed(2));
        }
      } else if (modeIdx === 2) {
        // Mode 2: Radial Welle
        const waveR = (phaseT * 38) % 52;
        const waveW = 10;
        for (let i = 0; i < ledNodes.length; i++) {
          const node = ledNodes[i];
          const d = Math.abs(pixelGeom[i].r - waveR);
          const intensity = d < waveW ? Math.pow(1 - d / waveW, 1.6) : 0.05;
          const base = pal[node.seg % pal.length];
          const r = Math.round(base[0] * intensity);
          const g = Math.round(base[1] * intensity);
          const b = Math.round(base[2] * intensity);
          const hex = `rgb(${r},${g},${b})`;
          node.chip.setAttribute("fill", hex);
          node.glow.setAttribute("fill", hex);
          node.glow.setAttribute("opacity", hoveredIdx === i ? "0.88" : (intensity * 0.68).toFixed(2));
        }
      } else if (modeIdx === 3) {
        // Mode 3: Polar-Wirbel
        const sweep = phaseT * 3.2;
        for (let i = 0; i < ledNodes.length; i++) {
          const node = ledNodes[i];
          const { r: rad, theta } = pixelGeom[i];
          const wave = 0.5 + 0.5 * Math.sin(theta * 2.0 - sweep + rad * 0.14);
          const base = pal[Math.floor(((theta + Math.PI) / (2 * Math.PI)) * pal.length + phaseT * 0.4) % pal.length];
          const r = Math.round(base[0] * wave);
          const g = Math.round(base[1] * wave);
          const b = Math.round(base[2] * wave);
          const hex = `rgb(${r},${g},${b})`;
          node.chip.setAttribute("fill", hex);
          node.glow.setAttribute("fill", hex);
          node.glow.setAttribute("opacity", hoveredIdx === i ? "0.85" : (wave * 0.62).toFixed(2));
        }
      } else if (modeIdx === 4) {
        // Mode 4: Segmente
        const activeSeg = Math.floor(phaseT * 1.4) % 5;
        for (let i = 0; i < ledNodes.length; i++) {
          const node = ledNodes[i];
          const isActive = node.seg === activeSeg;
          const level = isActive ? 0.95 : 0.08;
          const base = pal[(node.seg + i % 2) % pal.length];
          const r = Math.round(base[0] * level);
          const g = Math.round(base[1] * level);
          const b = Math.round(base[2] * level);
          const hex = `rgb(${r},${g},${b})`;
          node.chip.setAttribute("fill", hex);
          node.glow.setAttribute("fill", hex);
          node.glow.setAttribute("opacity", hoveredIdx === i ? "0.9" : (isActive ? "0.68" : "0.08"));
        }
      } else if (modeIdx === 5) {
        // Mode 5: Berner Kantonalbank (BEKB Himbeer & Icon_Dunkelrot + Refutura Sekundaerfarben)
        const bekbSec = [
          [244, 248, 233], [231, 238, 221], [207, 214, 194], [167, 201, 187],
          [181, 201, 213], [105, 119, 134], [179, 167, 131], [245, 214, 153],
          [228, 151, 118], [178, 120, 149], [200, 182, 208], [233, 233, 233],
          [231, 238, 221], [167, 201, 187], [245, 214, 153], [200, 182, 208],
        ];
        const starInner = new Set([50, 53, 54, 57, 58]);
        const breath = 0.62 + 0.38 * Math.sin(phaseT * 2.4);
        const glintPos = (phaseT * 1.8) % 5.0;
        const bandY = 68.551 - ((phaseT * 18.0) % (68.551 + 22.0)) + 8.0;

        for (let i = 0; i < ledNodes.length; i++) {
          const node = ledNodes[i];
          let r;
          let g;
          let b;
          let glowOp = 0.65;

          if (i >= 50) {
            if (starInner.has(i)) {
              r = Math.round(228 * breath);
              g = 0;
              b = Math.round(58 * breath);
            } else {
              const idxInStar = i - 50;
              const mix = 0.5 + 0.5 * Math.sin(phaseT * 2.4 + idxInStar * 0.6);
              const br = 138 + (228 - 138) * mix;
              const bg = 23 + (0 - 23) * mix;
              const bb = 37 + (58 - 37) * mix;
              const pt = Math.floor(idxInStar / 2);
              const d = Math.min(Math.abs(pt - glintPos), 5.0 - Math.abs(pt - glintPos));
              const glint = Math.pow(Math.max(0, 1 - d / 1.1), 2) * 0.55;
              r = Math.round(br + (233 - br) * glint);
              g = Math.round(bg + (233 - bg) * glint);
              b = Math.round(bb + (233 - bb) * glint);
            }
            glowOp = 0.78;
          } else {
            const [px, py] = PIXEL_COORDS[i];
            const nx = px / 38.862;
            const ny = py / 68.551;
            const palPos = ((nx * 0.35 + ny * 0.55 + phaseT * 0.14) * 16) % 16;
            const slot = ((Math.floor(palPos) % 16) + 16) % 16;
            const nextSlot = (slot + 1) % 16;
            const frac = palPos - Math.floor(palPos);
            const c1 = bekbSec[slot];
            const c2 = bekbSec[nextSlot];
            const sr = (c1[0] + (c2[0] - c1[0]) * frac) * 0.76;
            const sg = (c1[1] + (c2[1] - c1[1]) * frac) * 0.76;
            const sb = (c1[2] + (c2[2] - c1[2]) * frac) * 0.76;
            const dist = Math.abs(py - bandY);
            if (dist < 11.0) {
              const ribbon = Math.pow(1 - dist / 11.0, 1.5);
              const at = Math.min(1, ribbon * 1.25);
              const ar = 138 + (228 - 138) * at;
              const ag = 23 + (0 - 23) * at;
              const ab = 37 + (58 - 37) * at;
              r = Math.round(sr + (ar - sr) * ribbon);
              g = Math.round(sg + (ag - sg) * ribbon);
              b = Math.round(sb + (ab - sb) * ribbon);
              glowOp = 0.55 + 0.3 * ribbon;
            } else {
              r = Math.round(sr);
              g = Math.round(sg);
              b = Math.round(sb);
            }
          }

          const hex = `rgb(${r},${g},${b})`;
          node.chip.setAttribute("fill", hex);
          node.glow.setAttribute("fill", hex);
          node.glow.setAttribute("opacity", hoveredIdx === i ? "0.9" : glowOp.toFixed(2));
        }
      } else {
        // Mode 0: Funkeln (default)
        const t = phaseT * 1.6;
        for (let i = 0; i < ledNodes.length; i++) {
          const node = ledNodes[i];
          let r;
          let g;
          let b;
          if (node.seg === 4) {
            // Warm gold star shimmer
            const pulse = 0.72 + 0.28 * Math.sin(t * 2.1 + i * 0.9);
            r = Math.round(248 * pulse);
            g = Math.round(202 * pulse);
            b = Math.round(88 * pulse);
          } else {
            const base = pal[(i * 7 + node.seg) % pal.length];
            const wave = 0.55 + 0.45 * Math.sin(t * 1.4 + i * 1.37);
            r = Math.round(base[0] * wave);
            g = Math.round(base[1] * wave);
            b = Math.round(base[2] * wave);
          }
          const hex = `rgb(${r},${g},${b})`;
          node.chip.setAttribute("fill", hex);
          node.glow.setAttribute("fill", hex);
          node.glow.setAttribute("opacity", hoveredIdx === i ? "0.85" : "0.55");
        }
      }
      requestAnimationFrame(animateHero);
    }
    requestAnimationFrame(animateHero);
  }

  // 3. PCB 3D Render Front / Back Switcher
  function initPcbRenderTabs() {
    const btnTop = document.getElementById("btn-pcb-view-top");
    const btnBottom = document.getElementById("btn-pcb-view-bottom");
    const img = document.getElementById("pcb-render-img");
    const caption = document.getElementById("pcb-render-caption");
    if (!btnTop || !btnBottom || !img || !caption) return;

    const views = {
      top: {
        src: "assets/pcb/aity-xmas-tree-2026-3D_Top.png",
        alt: "AITY Weihnachtsbaum 2026 PCB — Vorderseite (F.Cu)",
        caption: "Vorderseite (F.Cu): 60× SK6812 Mini-RGB-LEDs, vergoldeter ENIG-Stern & 9 kapazitive Goldkugel-Testpunkte (TP101–TP109).",
      },
      bottom: {
        src: "assets/pcb/aity-xmas-tree-2026-3D_Bottom.png",
        alt: "AITY Weihnachtsbaum 2026 PCB — Rückseite (B.Cu)",
        caption: "Rückseite (B.Cu): Um 180° gedrehter Seeed Studio XIAO (USB-C nach oben) & Berner Workshop-Widmung.",
      },
    };

    function setView(which) {
      const v = views[which];
      if (!v) return;
      img.src = v.src;
      img.alt = v.alt;
      caption.textContent = v.caption;
      btnTop.classList.toggle("is-active", which === "top");
      btnBottom.classList.toggle("is-active", which === "bottom");
      btnTop.setAttribute("aria-selected", String(which === "top"));
      btnBottom.setAttribute("aria-selected", String(which === "bottom"));
    }

    btnTop.addEventListener("click", () => setView("top"));
    btnBottom.addEventListener("click", () => setView("bottom"));
  }

  // 4. Two-Button CircuitPython Flasher & Secondary Bundle Installer
  function initQuickstartFlasher() {
    const fw = typeof window !== "undefined" ? window.XmasFirmware : null;
    if (!fw) return;

    const btnRp2040 = document.getElementById("btn-entry-flash-rp2040");
    const statusRp2040 = document.getElementById("entry-rp2040-status");
    const linkRp2040Dl = document.getElementById("link-entry-rp2040-dl");

    const btnEsp32c6 = document.getElementById("btn-entry-flash-esp32c6");
    const checkEspErase = document.getElementById("entry-esp-erase");
    const progressWrapEsp = document.getElementById("entry-esp-progress-wrap");
    const progressEsp = document.getElementById("entry-esp-progress");
    const progressLabelEsp = document.getElementById("entry-esp-progress-label");
    const logEsp = document.getElementById("entry-esp-log");
    const linkEspDl = document.getElementById("link-entry-esp32c6-dl");

    const btnInstallPortal = document.getElementById("btn-entry-install-portal");
    const btnInstallLibs = document.getElementById("btn-entry-install-libs");
    const statusNext = document.getElementById("entry-next-status");
    const releaseTagLabel = document.getElementById("entry-release-tag");

    const mcuRp = fw.TARGET_MCUS.find((m) => m.id === "xiao_rp2040");
    const mcuEsp = fw.TARGET_MCUS.find((m) => m.id === "xiao_esp32c6");

    let rp2040FileName = "adafruit-circuitpython-seeeduino_xiao_rp2040-de_DE-10.3.1-patched.uf2";
    let rp2040Url = `https://github.com/${fw.DEFAULT_REPO}/releases/latest/download/${rp2040FileName}`;
    let esp32c6FileName = "adafruit-circuitpython-seeed_xiao_esp32c6-de_DE-10.3.1-patched.bin";
    let esp32c6Url = `https://github.com/${fw.DEFAULT_REPO}/releases/latest/download/${esp32c6FileName}`;
    let latestReleaseData = null;

    if (linkRp2040Dl) linkRp2040Dl.href = rp2040Url;
    if (linkEspDl) linkEspDl.href = esp32c6Url;

    // Fetch latest release metadata asynchronously to upgrade links if available
    const releasePromise = fw
      .fetchLatestRelease()
      .then((data) => {
        latestReleaseData = data;
        if (releaseTagLabel && data.tagName) {
          releaseTagLabel.textContent = `Release ${data.tagName}`;
        }
        if (data.baseFirmware?.xiao_rp2040?.downloadUrl) {
          rp2040Url = data.baseFirmware.xiao_rp2040.downloadUrl;
          rp2040FileName = data.baseFirmware.xiao_rp2040.fileName || rp2040FileName;
          if (linkRp2040Dl) {
            linkRp2040Dl.href = rp2040Url;
            linkRp2040Dl.download = rp2040FileName;
          }
        }
        if (data.baseFirmware?.xiao_esp32c6?.downloadUrl) {
          esp32c6Url = data.baseFirmware.xiao_esp32c6.downloadUrl;
          esp32c6FileName = data.baseFirmware.xiao_esp32c6.fileName || esp32c6FileName;
          if (linkEspDl) {
            linkEspDl.href = esp32c6Url;
            linkEspDl.download = esp32c6FileName;
          }
        }
        updateWoodReleaseZipLinks(data);
      })
      .catch(() => {
        // Fallback to staged same-origin manifest.json (avoids 404 on versioned -patched-<tag> files)
        return fetch("assets/firmware/manifest.json", { cache: "no-store" })
          .then((res) => (res.ok ? res.json() : null))
          .then((manifest) => {
            if (!manifest) return;
            if (releaseTagLabel && manifest.tagName) {
              releaseTagLabel.textContent = `Release ${manifest.tagName}`;
            }
            if (manifest.xiao_rp2040?.localPath && linkRp2040Dl) {
              rp2040Url = manifest.xiao_rp2040.localPath;
              rp2040FileName = manifest.xiao_rp2040.fileName || rp2040FileName;
              linkRp2040Dl.href = rp2040Url;
              linkRp2040Dl.download = rp2040FileName;
            }
            if (manifest.xiao_esp32c6?.localPath && linkEspDl) {
              esp32c6Url = manifest.xiao_esp32c6.localPath;
              esp32c6FileName = manifest.xiao_esp32c6.fileName || esp32c6FileName;
              linkEspDl.href = esp32c6Url;
              linkEspDl.download = esp32c6FileName;
            }
          })
          .catch(() => {});
      });

    // Button 1: XIAO RP2040 (.uf2 direct write to RPI-RP2 drive or browser download)
    if (btnRp2040) {
      btnRp2040.addEventListener("click", async () => {
        await releasePromise;
        if (typeof window.showDirectoryPicker === "function") {
          try {
            if (statusRp2040) {
              statusRp2040.hidden = false;
              statusRp2040.className = "flash-status-box";
              statusRp2040.textContent = "Bitte das USB-Laufwerk RPI-RP2 auswählen…";
            }
            const dirHandle = await window.showDirectoryPicker({ mode: "readwrite" });
            if (statusRp2040) {
              statusRp2040.textContent = `Lade ${rp2040FileName} und schreibe auf ${dirHandle.name}…`;
            }
            const fwResult = await fw.fetchBaseFirmwareBuffer("xiao_rp2040", latestReleaseData);
            const targetName = fwResult.fileName || rp2040FileName;
            const fileHandle = await dirHandle.getFileHandle(targetName, { create: true });
            const writable = await fileHandle.createWritable();
            await writable.write(fwResult.buffer);
            await writable.close();
            if (statusRp2040) {
              statusRp2040.className = "flash-status-box is-ok";
              statusRp2040.textContent = `✓ ${targetName} erfolgreich auf RPI-RP2 übertragen! Board startet als CIRCUITPY neu.`;
            }
            return;
          } catch (err) {
            if (err?.name === "AbortError") {
              if (statusRp2040) {
                statusRp2040.className = "flash-status-box";
                statusRp2040.textContent = "Ordnerauswahl abgebrochen — starte stattdessen direkten .uf2-Download.";
              }
            }
          }
        }

        // Universal fallback: trigger direct .uf2 download from latest release
        if (statusRp2040) {
          statusRp2040.hidden = false;
          statusRp2040.className = "flash-status-box is-ok";
          statusRp2040.textContent = "↓ .uf2-Download gestartet: Datei einfach auf das Laufwerk RPI-RP2 ziehen.";
        }
        const a = document.createElement("a");
        a.href = rp2040Url;
        a.download = rp2040FileName;
        document.body.appendChild(a);
        a.click();
        a.remove();
      });
    }

    // Button 2: XIAO ESP32-C6 (1-click WebSerial flash at 0x0)
    let isFlashingEsp = false;
    function appendEspLog(line) {
      if (!logEsp) return;
      logEsp.hidden = false;
      logEsp.textContent += (logEsp.textContent ? "\n" : "") + line;
      logEsp.scrollTop = logEsp.scrollHeight;
    }

    if (btnEsp32c6) {
      btnEsp32c6.addEventListener("click", async () => {
        if (isFlashingEsp) return;
        await releasePromise;
        if (typeof navigator === "undefined" || !navigator.serial) {
          appendEspLog("WebSerial wird von diesem Browser nicht unterstützt (bitte Chrome/Edge nutzen). Starte .bin-Download…");
          const a = document.createElement("a");
          a.href = esp32c6Url;
          a.download = esp32c6FileName;
          document.body.appendChild(a);
          a.click();
          a.remove();
          return;
        }

        isFlashingEsp = true;
        btnEsp32c6.disabled = true;
        if (logEsp) {
          logEsp.hidden = false;
          logEsp.textContent = "";
        }
        if (progressWrapEsp && progressEsp && progressLabelEsp) {
          progressWrapEsp.hidden = false;
          progressEsp.value = 0;
          progressLabelEsp.textContent = "0%";
        }

        try {
          appendEspLog(`Lade ${esp32c6FileName}…`);
          const fwResult = await fw.fetchBaseFirmwareBuffer("xiao_esp32c6", latestReleaseData);
          const segments = [{ address: 0x0, data: new Uint8Array(fwResult.buffer) }];

          await fw.flashEsp32WebSerial(segments, {
            eraseAll: Boolean(checkEspErase?.checked),
            onLog: appendEspLog,
            onProgress: (pct) => {
              if (progressEsp && progressLabelEsp) {
                progressEsp.value = pct;
                progressLabelEsp.textContent = `${pct}%`;
              }
            },
          });
        } catch (err) {
          if (err?.name === "NotFoundError") {
            appendEspLog("Auswahl der seriellen Schnittstelle abgebrochen.");
          } else {
            appendEspLog(`Fehler: ${err?.message || err}`);
          }
        } finally {
          isFlashingEsp = false;
          btnEsp32c6.disabled = false;
        }
      });
    }

    // Secondary step: 1-click CIRCUITPY /lib/ & Captive Portal installation
    async function runDirInstall(mode) {
      if (typeof window.showDirectoryPicker !== "function") {
        if (statusNext) {
          statusNext.hidden = false;
          statusNext.className = "flash-status-box is-error";
          statusNext.textContent = "Direkt-Installation benötigt Chrome/Edge (File System Access API). Alternativ ZIP-Paket herunterladen.";
        }
        return;
      }
      try {
        const dirHandle = await window.showDirectoryPicker({ mode: "readwrite" });
        if (statusNext) {
          statusNext.hidden = false;
          statusNext.className = "flash-status-box";
          statusNext.textContent = `Installiere auf ${dirHandle.name}…`;
        }
        const installed =
          mode === "portal"
            ? await fw.installCaptivePortalToDirectory(dirHandle)
            : (await fw.installLibsToDirectory(dirHandle)).map((f) => `lib/${f}`);
        if (statusNext) {
          statusNext.className = "flash-status-box is-ok";
          statusNext.textContent = `✓ Auf ${dirHandle.name} installiert: ${installed.join(", ")}`;
        }
      } catch (err) {
        if (err?.name === "AbortError") return;
        if (statusNext) {
          statusNext.hidden = false;
          statusNext.className = "flash-status-box is-error";
          statusNext.textContent = `Installation fehlgeschlagen: ${err?.message || err}`;
        }
      }
    }

    if (btnInstallPortal) {
      btnInstallPortal.addEventListener("click", () => runDirInstall("portal"));
    }
    if (btnInstallLibs) {
      btnInstallLibs.addEventListener("click", () => runDirInstall("libs"));
    }
  }

  // 5. Wood Edition Interactive Size Selector (40 cm / 85 cm / 105 cm)
  let selectedWoodSize = "85cm";
  let cachedReleaseAssets = null;

  function updateWoodReleaseZipLinks(releaseData) {
    cachedReleaseAssets = releaseData?.packages || null;
    renderWoodSizePanel(selectedWoodSize);
  }

  function renderWoodSizePanel(sizeKey) {
    const cfg = WOOD_EDITIONS[sizeKey];
    if (!cfg) return;
    selectedWoodSize = sizeKey;

    const elDims = document.getElementById("wood-stat-dims");
    const elMdf = document.getElementById("wood-stat-mdf");
    const elTiles = document.getElementById("wood-stat-tiles");
    const btnPdf = document.getElementById("btn-wood-pdf");
    const btnSvg = document.getElementById("btn-wood-svg");
    const btnZip = document.getElementById("btn-wood-zip");

    if (elDims) elDims.textContent = `${cfg.height} × ${cfg.width}`;
    if (elMdf) elMdf.textContent = cfg.mdf;
    if (elTiles) elTiles.textContent = cfg.tiles;
    if (btnPdf) {
      btnPdf.href = cfg.pdfAsset;
      const lbl = btnPdf.querySelector(".btn-label");
      if (lbl) lbl.textContent = `↓ A4-Schnittmuster (${sizeKey} PDF)`;
      else btnPdf.textContent = `↓ A4-Schnittmuster (${sizeKey} PDF)`;
      const thumb = document.getElementById("btn-wood-pdf-thumb");
      if (thumb) thumb.src = `thumbs/tree_cutout_a4_${sizeKey}.webp`;
    }
    if (btnSvg) {
      btnSvg.href = cfg.svgAsset;
      const lbl = btnSvg.querySelector(".btn-label");
      if (lbl) lbl.textContent = `↓ 1:1 Laser/CNC (${sizeKey} SVG)`;
      else btnSvg.textContent = `↓ 1:1 Laser/CNC (${sizeKey} SVG)`;
    }
    if (btnZip) {
      const match = Array.isArray(cachedReleaseAssets)
        ? cachedReleaseAssets.find((p) => p.fileName === cfg.zipName)
        : null;
      btnZip.href =
        match?.downloadUrl ||
        `https://github.com/chatelao/aity-xmas-2026/releases/latest/download/${cfg.zipName}`;
      const lbl = btnZip.querySelector(".btn-label");
      if (lbl) lbl.textContent = `↓ Komplett-ZIP (${cfg.zipName})`;
      else btnZip.textContent = `↓ Komplett-ZIP (${cfg.zipName})`;
    }

    const tabs = document.querySelectorAll("[data-wood-size]");
    for (const tab of tabs) {
      const active = tab.getAttribute("data-wood-size") === sizeKey;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", String(active));
    }
  }

  function initWoodSizeTabs() {
    const tabs = document.querySelectorAll("[data-wood-size]");
    for (const tab of tabs) {
      tab.addEventListener("click", () => {
        const sizeKey = tab.getAttribute("data-wood-size");
        if (sizeKey) renderWoodSizePanel(sizeKey);
      });
    }
    renderWoodSizePanel(selectedWoodSize);
  }

  function initBuildVersion() {
    const el = document.getElementById("site-build-version");
    if (!el || typeof fetch !== "function") return;
    fetch("assets/build_info.json", { cache: "no-store" })
      .then((res) => (res.ok ? res.json() : null))
      .then((info) => {
        if (!info) return;
        const codeVer = info.gitDescribe || info.gitSha || "";
        if (!codeVer) return;
        let text = ` · Code: ${codeVer}`;
        if (info.firmwareTag && info.firmwareTag !== codeVer) {
          text += ` (Firmware: ${info.firmwareTag})`;
        }
        el.textContent = text;
        if (info.gitSha || info.builtAt) {
          el.title = `Commit ${info.gitSha || ""} · Build ${info.builtAt || ""}`.trim();
        }
      })
      .catch(() => {});
  }

  function initLanding() {
    initHeroTree();
    initPcbRenderTabs();
    initQuickstartFlasher();
    initWoodSizeTabs();
    initBuildVersion();
  }

  if (typeof document !== "undefined") {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", initLanding);
    } else {
      initLanding();
    }
  }
})();
