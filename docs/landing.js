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
      colors: [
        [34, 180, 58],
        [235, 45, 38],
        [245, 198, 78],
        [48, 200, 88],
      ],
    },
    {
      name: "Polarlicht",
      colors: [
        [36, 210, 145],
        [48, 165, 235],
        [110, 235, 180],
        [230, 200, 95],
      ],
    },
    {
      name: "Kerzenschein",
      colors: [
        [255, 180, 62],
        [242, 128, 32],
        [255, 214, 118],
        [218, 92, 22],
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

    if (paletteBtn) {
      paletteBtn.addEventListener("click", () => {
        paletteIdx = (paletteIdx + 1) % HERO_PALETTES.length;
        paletteBtn.textContent = `Palette: ${HERO_PALETTES[paletteIdx].name}`;
      });
    }

    function animateHero(now) {
      const t = now * 0.0016;
      const pal = HERO_PALETTES[paletteIdx].colors;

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
      btnPdf.textContent = `↓ A4-Schnittmuster (${sizeKey} PDF)`;
    }
    if (btnSvg) {
      btnSvg.href = cfg.svgAsset;
      btnSvg.textContent = `↓ 1:1 Laser/CNC (${sizeKey} SVG)`;
    }
    if (btnZip) {
      const match = Array.isArray(cachedReleaseAssets)
        ? cachedReleaseAssets.find((p) => p.fileName === cfg.zipName)
        : null;
      btnZip.href =
        match?.downloadUrl ||
        `https://github.com/chatelao/aity-xmas-2026/releases/latest/download/${cfg.zipName}`;
      btnZip.textContent = `↓ Komplett-ZIP (${cfg.zipName})`;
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
