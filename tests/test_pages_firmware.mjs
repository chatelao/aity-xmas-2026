import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const root = path.resolve(import.meta.dirname, "..");
const docsDir = path.join(root, "docs");

// 1. Load docs/firmware.js
const fw = require(path.join(docsDir, "firmware.js"));

// 2. Verify docs/app.js and docs/landing.js parse cleanly
new vm.Script(fs.readFileSync(path.join(docsDir, "app.js"), "utf8"), { filename: "docs/app.js" });
new vm.Script(fs.readFileSync(path.join(docsDir, "landing.js"), "utf8"), { filename: "docs/landing.js" });

// 3. Verify docs/simulator.html contains all required modal IDs and docs/index.html contains the two CircuitPython flash buttons
const simHtml = fs.readFileSync(path.join(docsDir, "simulator.html"), "utf8");
for (const id of [
  "btn-install-portal",
  "btn-install-libs",
  "firmware-packages-section",
  "firmware-packages-list",
  "btn-flash-cp-webserial",
  "btn-flash-file-webserial",
]) {
  assert.ok(simHtml.includes(`id="${id}"`), `Missing #${id} in docs/simulator.html`);
}

const entryHtml = fs.readFileSync(path.join(docsDir, "index.html"), "utf8");
for (const id of [
  "btn-entry-flash-rp2040",
  "btn-entry-flash-esp32c6",
  "btn-entry-install-libs",
  "btn-entry-install-portal",
]) {
  assert.ok(entryHtml.includes(`id="${id}"`), `Missing #${id} in docs/index.html`);
}

// 4. Verify parseReleaseAssets handles v1.2.1 + software_*.zip assets
const mockRelease = {
  tag_name: "v1.2.1",
  name: "v1.2.1",
  html_url: "https://github.com/chatelao/aity-xmas-2026/releases/tag/v1.2.1",
  published_at: "2026-11-21T15:26:00Z",
  assets: [
    { name: "circuitpython-captive-portal-bundle.zip", browser_download_url: "https://example.com/cp.zip", size: 1331653 },
    { name: "code.portal.py", browser_download_url: "https://example.com/code.portal.py", size: 27836 },
    { name: "web_ui.html.gz", browser_download_url: "https://example.com/web_ui.html.gz", size: 8523 },
    { name: "XmasTreePortal_xiao_esp32c6.bin", browser_download_url: "https://example.com/portal.bin", size: 991120 },
    { name: "XmasTreePortal_xiao_esp32c6.uf2", browser_download_url: "https://example.com/portal.uf2", size: 1982464 },
    { name: "software_xiao_esp32c6.zip", browser_download_url: "https://example.com/sw_c6.zip", size: 1500000 },
    { name: "software_xiao_rp2040.zip", browser_download_url: "https://example.com/sw_rp.zip", size: 1200000 },
  ],
};

const parsed = fw.parseReleaseAssets(mockRelease);
assert.equal(parsed.byMcu.xiao_esp32c6.length, 1);
assert.equal(parsed.byMcu.xiao_esp32c6[0].fileName, "XmasTreePortal_xiao_esp32c6.uf2");
assert.equal(parsed.packages.length, 6);
assert.ok(parsed.packages.some((p) => p.fileName === "circuitpython-captive-portal-bundle.zip"));
assert.ok(parsed.packages.some((p) => p.fileName === "XmasTreePortal_xiao_esp32c6.bin"));
assert.ok(parsed.packages.some((p) => p.fileName === "software_xiao_esp32c6.zip"));
assert.ok(parsed.packages.some((p) => p.fileName === "software_xiao_rp2040.zip"));

// 5. Verify installCaptivePortalToDirectory writes all 5 files from docs/lib and docs/portal
const writtenFiles = new Map();
function makeDirHandle(prefix = "") {
  return {
    name: prefix || "CIRCUITPY",
    async getDirectoryHandle(name) {
      return makeDirHandle(prefix ? `${prefix}/${name}` : name);
    },
    async getFileHandle(name) {
      const full = prefix ? `${prefix}/${name}` : name;
      return {
        async createWritable() {
          let buf = null;
          return {
            async write(data) { buf = data; },
            async close() { writtenFiles.set(full, buf); },
          };
        },
      };
    },
  };
}

const localFetch = async (relPath) => {
  const fullPath = path.join(docsDir, relPath);
  const data = fs.readFileSync(fullPath);
  return {
    ok: true,
    status: 200,
    async text() { return data.toString("utf8"); },
    async arrayBuffer() { return data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength); },
  };
};

// Load py_libs.js into a sandbox to get window.XMAS_PY_LIBS
const pyLibsCtx = { window: {} };
vm.runInNewContext(fs.readFileSync(path.join(docsDir, "py_libs.js"), "utf8"), pyLibsCtx);

const installed = await fw.installCaptivePortalToDirectory(makeDirHandle(), {
  fetchFn: localFetch,
  pyLibs: pyLibsCtx.window.XMAS_PY_LIBS,
});

assert.deepEqual(installed, [
  "lib/neopixel.mpy",
  "lib/tannenbaum_layout.py",
  "lib/tannenbaum_palettes.py",
  "code.py",
  "web_ui.html.gz",
]);
assert.equal(writtenFiles.size, 5);
assert.ok(writtenFiles.get("code.py").includes("AP_SSID"));
assert.equal(new Uint8Array(writtenFiles.get("web_ui.html.gz"))[0], 0x1f);
assert.equal(new Uint8Array(writtenFiles.get("web_ui.html.gz"))[1], 0x8b);

// 6. Verify parseReleaseAssets prefers -patched.uf2 / -patched.bin over unpatched base firmware
const mixedRelease = fw.parseReleaseAssets({
  tag_name: "v2.0.1",
  assets: [
    { name: "adafruit-circuitpython-seeeduino_xiao_rp2040-de_DE-10.3.1.uf2", browser_download_url: "https://example.com/unpatched.uf2", size: 1900000 },
    { name: "adafruit-circuitpython-seeeduino_xiao_rp2040-de_DE-10.3.1-patched.uf2", browser_download_url: "https://example.com/patched.uf2", size: 1950000 },
    { name: "adafruit-circuitpython-seeed_xiao_esp32c6-de_DE-10.3.1-patched.bin", browser_download_url: "https://example.com/patched.bin", size: 2100000 },
    { name: "adafruit-circuitpython-seeed_xiao_esp32c6-de_DE-10.3.1.bin", browser_download_url: "https://example.com/unpatched.bin", size: 2045000 },
  ],
});
assert.equal(mixedRelease.baseFirmware.xiao_rp2040.fileName, "adafruit-circuitpython-seeeduino_xiao_rp2040-de_DE-10.3.1-patched.uf2");
assert.equal(mixedRelease.baseFirmware.xiao_rp2040.isPatched, true);
assert.equal(mixedRelease.baseFirmware.xiao_esp32c6.fileName, "adafruit-circuitpython-seeed_xiao_esp32c6-de_DE-10.3.1-patched.bin");
assert.equal(mixedRelease.baseFirmware.xiao_esp32c6.isPatched, true);

const versionedRelease = fw.parseReleaseAssets({
  tag_name: "v2.0.5",
  assets: [
    { name: "adafruit-circuitpython-seeeduino_xiao_rp2040-de_DE-10.3.1.uf2", browser_download_url: "https://example.com/unpatched.uf2", size: 1900000 },
    { name: "adafruit-circuitpython-seeeduino_xiao_rp2040-de_DE-10.3.1-patched-v2.0.5.uf2", browser_download_url: "https://example.com/patched-v2.0.5.uf2", size: 1950000 },
    { name: "adafruit-circuitpython-seeed_xiao_esp32c6-de_DE-10.3.1-patched-v2.0.5.bin", browser_download_url: "https://example.com/patched-v2.0.5.bin", size: 2100000 },
  ],
});
assert.equal(versionedRelease.baseFirmware.xiao_rp2040.fileName, "adafruit-circuitpython-seeeduino_xiao_rp2040-de_DE-10.3.1-patched-v2.0.5.uf2");
assert.equal(versionedRelease.baseFirmware.xiao_rp2040.isPatched, true);
assert.equal(versionedRelease.baseFirmware.xiao_esp32c6.fileName, "adafruit-circuitpython-seeed_xiao_esp32c6-de_DE-10.3.1-patched-v2.0.5.bin");
assert.equal(versionedRelease.baseFirmware.xiao_esp32c6.isPatched, true);

// 7. Verify fetchBaseFirmwareBuffer uses staged manifest when tag matches, and never silently downgrades to unpatched raw repo
const manifestRes = await fw.fetchBaseFirmwareBuffer("xiao_rp2040", mixedRelease, {
  fetchFn: async (url) => {
    if (url === "assets/firmware/manifest.json") {
      return {
        ok: true,
        json: async () => ({
          tagName: "v2.0.1",
          xiao_rp2040: {
            fileName: "adafruit-circuitpython-seeeduino_xiao_rp2040-de_DE-10.3.1-patched.uf2",
            localPath: "assets/firmware/adafruit-circuitpython-seeeduino_xiao_rp2040-de_DE-10.3.1-patched.uf2",
          },
        }),
      };
    }
    if (url === "assets/firmware/adafruit-circuitpython-seeeduino_xiao_rp2040-de_DE-10.3.1-patched.uf2") {
      return { ok: true, arrayBuffer: async () => new Uint8Array([9, 8, 7]).buffer };
    }
    throw new Error(`Unexpected fetch URL: ${url}`);
  },
});
assert.equal(manifestRes.source, "pages-release");
assert.equal(manifestRes.fileName, "adafruit-circuitpython-seeeduino_xiao_rp2040-de_DE-10.3.1-patched.uf2");
assert.equal(manifestRes.buffer.byteLength, 3);

await assert.rejects(
  () =>
    fw.fetchBaseFirmwareBuffer("xiao_esp32c6", mixedRelease, {
      fetchFn: async () => {
        throw new Error("CORS blocked");
      },
    }),
  (err) => err.code === "RELEASE_FETCH_FAILED"
);

console.log("[PASS] GitHub Pages Web UI firmware/package installer verified!");
