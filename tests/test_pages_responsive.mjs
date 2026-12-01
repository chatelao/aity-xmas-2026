import assert from "node:assert/strict";
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const pwPath = process.env.PW_CORE_PATH || "/tmp/pw-test/node_modules/playwright-core";
const { chromium } = require(pwPath);

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DOCS_DIR = path.resolve(__dirname, "..", "docs");

const MIME_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml",
  ".json": "application/json",
  ".png": "image/png",
  ".pdf": "application/pdf",
};

function startStaticServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const reqPath = (req.url || "/").split("?")[0];
      const relPath = reqPath === "/" ? "index.html" : reqPath.replace(/^\/+/, "");
      const filePath = path.join(DOCS_DIR, relPath);
      if (!filePath.startsWith(DOCS_DIR) || !fs.existsSync(filePath)) {
        res.writeHead(404);
        res.end("Not found");
        return;
      }
      const ext = path.extname(filePath);
      res.writeHead(200, { "Content-Type": MIME_TYPES[ext] || "application/octet-stream" });
      fs.createReadStream(filePath).pipe(res);
    });
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      resolve({ server, url: `http://127.0.0.1:${port}/`, simUrl: `http://127.0.0.1:${port}/simulator.html` });
    });
  });
}

async function openApp(browser, url, contextOptions, waitForSel = "#pcb-leds rect") {
  const context = await browser.newContext(contextOptions);
  const page = await context.newPage();

  // Block external CDN requests (Pyodide, CodeMirror, Google Fonts, GitHub API) so tests are fast & offline-safe
  await page.route("**/*", (route) => {
    const reqUrl = route.request().url();
    if (reqUrl.startsWith("http://127.0.0.1")) {
      return route.continue();
    }
    return route.abort();
  });

  const pageErrors = [];
  page.on("pageerror", (err) => pageErrors.push(err.message));

  await page.goto(url, { waitUntil: "domcontentloaded" });
  if (waitForSel) {
    await page.waitForSelector(waitForSel);
  }
  return { context, page, pageErrors };
}

async function assertNoHorizontalOverflow(page, label) {
  const metrics = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
  }));
  assert.ok(
    metrics.scrollWidth <= metrics.clientWidth + 1,
    `${label}: horizontal overflow detected (scrollWidth=${metrics.scrollWidth}, clientWidth=${metrics.clientWidth})`
  );
}

async function runTests() {
  const { server, url, simUrl } = await startStaticServer();
  const executablePath = process.env.CHROMIUM_PATH || "/usr/bin/chromium";
  const browser = await chromium.launch({ headless: true, executablePath });

  try {
    // 1. Resolution & Layout Tests (Simulator & Entry Site)
    const viewports = [
      { name: "desktop-1440x900", width: 1440, height: 900, hasTouch: false, isMobile: false, stacked: false },
      { name: "tablet-768x1024", width: 768, height: 1024, hasTouch: true, isMobile: true, stacked: true },
      { name: "mobile-390x844", width: 390, height: 844, hasTouch: true, isMobile: true, stacked: true },
      { name: "small-mobile-320x568", width: 320, height: 568, hasTouch: true, isMobile: true, stacked: true },
      { name: "mobile-landscape-844x390", width: 844, height: 390, hasTouch: true, isMobile: true, stacked: true },
    ];

    for (const vp of viewports) {
      // 1a. Simulator responsive layout
      {
        const { context, page, pageErrors } = await openApp(browser, simUrl, {
          viewport: { width: vp.width, height: vp.height },
          hasTouch: vp.hasTouch,
          isMobile: vp.isMobile,
        });
        try {
          assert.deepEqual(pageErrors, [], `sim ${vp.name}: unexpected page errors`);
          await assertNoHorizontalOverflow(page, `sim ${vp.name}`);

          const layout = await page.evaluate(() => {
            const treeRect = document.querySelector(".pane-tree").getBoundingClientRect();
            const edRect = document.querySelector(".pane-editor").getBoundingClientRect();
            const btnD5Rect = document.getElementById("btn-d5").getBoundingClientRect();
            const btnRunRect = document.getElementById("btn-run").getBoundingClientRect();
            const ledCount = document.querySelectorAll("#pcb-leds rect").length;
            return { treeRect, edRect, btnD5Rect, btnRunRect, ledCount };
          });

          assert.equal(layout.ledCount, 60, `sim ${vp.name}: expected 60 LEDs`);
          if (vp.stacked) {
            assert.ok(layout.edRect.top >= layout.treeRect.bottom - 2, `sim ${vp.name}: panes should stack vertically`);
          } else {
            assert.ok(layout.edRect.left >= layout.treeRect.right - 2, `sim ${vp.name}: panes should be side-by-side`);
          }
          if (vp.width <= 600) {
            assert.ok(layout.btnD5Rect.height >= 44, `sim ${vp.name}: D5 touch target height >= 44px`);
            assert.ok(layout.btnRunRect.height >= 40, `sim ${vp.name}: Run touch target height >= 40px`);
          }
          console.log(`PASS simulator viewport: ${vp.name}`);
        } finally {
          await context.close();
        }
      }

      // 1b. Entry site responsive layout
      {
        const { context, page, pageErrors } = await openApp(
          browser,
          url,
          {
            viewport: { width: vp.width, height: vp.height },
            hasTouch: vp.hasTouch,
            isMobile: vp.isMobile,
          },
          "#hero-pcb-leds rect"
        );
        try {
          assert.deepEqual(pageErrors, [], `entry ${vp.name}: unexpected page errors`);
          await assertNoHorizontalOverflow(page, `entry ${vp.name}`);

          const entryInfo = await page.evaluate(() => {
            const heroLedCount = document.querySelectorAll("#hero-pcb-leds rect").length;
            const rpRect = document.getElementById("btn-entry-flash-rp2040").getBoundingClientRect();
            const espRect = document.getElementById("btn-entry-flash-esp32c6").getBoundingClientRect();
            const storyOrder = Array.from(document.querySelectorAll("[data-story-topic]")).map((el) =>
              el.getAttribute("data-story-topic")
            );
            return { heroLedCount, rpRect, espRect, storyOrder };
          });

          assert.equal(entryInfo.heroLedCount, 60, `entry ${vp.name}: expected 60 hero LEDs`);
          assert.deepEqual(entryInfo.storyOrder, ["1", "3", "4", "2"], `entry ${vp.name}: story order must be 1 -> 3 -> 4 -> 2`);
          if (vp.width <= 600) {
            assert.ok(entryInfo.rpRect.height >= 44, `entry ${vp.name}: RP2040 flash button height >= 44px`);
            assert.ok(entryInfo.espRect.height >= 44, `entry ${vp.name}: ESP32-C6 flash button height >= 44px`);
          }
          console.log(`PASS entry viewport: ${vp.name}`);
        } finally {
          await context.close();
        }
      }
    }

    // 2. Entry Site Interactive Controls & Deep-Link Forwarding Tests
    {
      const { context, page } = await openApp(
        browser,
        url,
        { viewport: { width: 1280, height: 800 }, hasTouch: false, isMobile: false },
        "#hero-pcb-leds rect"
      );
      try {
        // PCB 3D view toggle (Top -> Bottom)
        await page.click("#btn-pcb-view-bottom");
        const imgSrc = await page.getAttribute("#pcb-render-img", "src");
        assert.ok(imgSrc.includes("3D_Bottom.png"), "Expected 3D_Bottom.png after clicking Rückseite tab");

        // Wood edition size tab switch (85cm -> 105cm)
        await page.click('[data-wood-size="105cm"]');
        assert.equal(await page.textContent("#wood-stat-dims"), "105.0 cm × 73.2 cm");
        assert.ok((await page.getAttribute("#btn-wood-pdf", "href")).includes("105cm.pdf"));

        // Deep-link forwarding from /#ex3 -> /simulator.html#ex3
        await page.goto(`${url}#ex3`, { waitUntil: "domcontentloaded" });
        await page.waitForSelector("#pcb-leds rect");
        assert.ok(page.url().includes("/simulator.html#ex3"), `Expected redirect to simulator.html#ex3, got ${page.url()}`);
        assert.equal(await page.$eval("#example-select", (el) => el.value), "ex3");

        // Deep-link forwarding from /#show -> /simulator.html#show
        await page.goto(`${url}#show`, { waitUntil: "domcontentloaded" });
        await page.waitForSelector("#show-canvas");
        assert.ok(page.url().includes("/simulator.html#show"), `Expected redirect to simulator.html#show, got ${page.url()}`);

        console.log("PASS entry site interactions & deep-link forwarding");
      } finally {
        await context.close();
      }
    }

    // 3. Mobile Touch Interaction Tests (Simulator)
    {
      const { context, page } = await openApp(browser, simUrl, {
        viewport: { width: 390, height: 844 },
        hasTouch: true,
        isMobile: true,
      });
      try {
        // Touch hold & release on BTN D5
        await page.evaluate(() => {
          const btn = document.getElementById("btn-d5");
          btn.dispatchEvent(new TouchEvent("touchstart", { bubbles: true, cancelable: true }));
        });
        assert.equal(await page.textContent("#state-d5"), "LOW");
        assert.equal(await page.getAttribute("#btn-d5", "aria-pressed"), "true");

        await page.evaluate(() => {
          const btn = document.getElementById("btn-d5");
          btn.dispatchEvent(new TouchEvent("touchend", { bubbles: true, cancelable: true }));
        });
        assert.equal(await page.textContent("#state-d5"), "HIGH");
        assert.equal(await page.getAttribute("#btn-d5", "aria-pressed"), "false");

        // Tap latch-d6 to hold D6 LOW, then untap
        await page.tap("#latch-d6");
        assert.equal(await page.textContent("#state-d6"), "LOW");
        await page.tap("#latch-d6");
        assert.equal(await page.textContent("#state-d6"), "HIGH");

        // Tap an LED chip to inspect it on mobile
        const firstLed = page.locator("#pcb-leds rect").first();
        await firstLed.tap();
        const inspectorText = await page.textContent("#led-inspector");
        assert.match(inspectorText, /^LED #0 · .+ · RGB\(\d+, \d+, \d+\)$/);

        // Tap toggles for LED indices and PCB traces
        await page.tap("#toggle-indices");
        assert.equal(await page.evaluate(() => document.getElementById("pcb-indices").style.display), "block");
        await page.tap("#toggle-traces");
        assert.equal(await page.evaluate(() => document.getElementById("pcb-traces").style.display), "none");

        console.log("PASS mobile touch interactions");
      } finally {
        await context.close();
      }
    }

    // 4. Keyboard Interaction Tests (Simulator)
    {
      const { context, page } = await openApp(browser, simUrl, {
        viewport: { width: 1280, height: 800 },
        hasTouch: false,
        isMobile: false,
      });
      try {
        // Keys 5 and 6 when editor is unfocused
        await page.keyboard.down("5");
        assert.equal(await page.textContent("#state-d5"), "LOW");
        await page.keyboard.up("5");
        assert.equal(await page.textContent("#state-d5"), "HIGH");

        await page.keyboard.down("6");
        assert.equal(await page.textContent("#state-d6"), "LOW");
        await page.keyboard.up("6");
        assert.equal(await page.textContent("#state-d6"), "HIGH");

        // Key 5 should NOT trigger D5 when code textarea is focused
        await page.focus("#code-fallback");
        await page.keyboard.down("5");
        assert.equal(await page.textContent("#state-d5"), "HIGH");
        await page.keyboard.up("5");

        // Focused BTN D5 responds to Space and Enter
        await page.focus("#btn-d5");
        await page.keyboard.down(" ");
        assert.equal(await page.textContent("#state-d5"), "LOW");
        await page.keyboard.up(" ");
        assert.equal(await page.textContent("#state-d5"), "HIGH");

        await page.keyboard.down("Enter");
        assert.equal(await page.textContent("#state-d5"), "LOW");
        await page.keyboard.up("Enter");
        assert.equal(await page.textContent("#state-d5"), "HIGH");

        // Window blur releases held key 5
        await page.focus("body");
        await page.keyboard.down("5");
        assert.equal(await page.textContent("#state-d5"), "LOW");
        await page.evaluate(() => window.dispatchEvent(new Event("blur")));
        assert.equal(await page.textContent("#state-d5"), "HIGH");

        console.log("PASS keyboard interactions");
      } finally {
        await context.close();
      }
    }

    // 5. URL Anchor Example Persistence Tests (Simulator)
    {
      const { context, page } = await openApp(browser, `${simUrl}#ex3`, {
        viewport: { width: 1280, height: 800 },
        hasTouch: false,
        isMobile: false,
      });
      try {
        // Loads ex3 from initial URL anchor
        assert.equal(await page.$eval("#example-select", (el) => el.value), "ex3");
        assert.equal(await page.evaluate(() => window.location.hash), "#ex3");

        // Changing select updates URL anchor
        await page.selectOption("#example-select", "ex1");
        assert.equal(await page.evaluate(() => window.location.hash), "#ex1");

        // Reloading preserves ex1 from anchor
        await page.reload({ waitUntil: "domcontentloaded" });
        await page.waitForSelector("#pcb-leds rect");
        assert.equal(await page.$eval("#example-select", (el) => el.value), "ex1");

        // hashchange switches example
        await page.evaluate(() => {
          window.location.hash = "#ex4";
        });
        await page.waitForFunction(() => document.getElementById("example-select").value === "ex4");

        console.log("PASS URL anchor persistence");
      } finally {
        await context.close();
      }
    }

    console.log("ALL GH PAGES RESPONSIVE, TOUCH & KEYBOARD TESTS PASSED");
  } finally {
    await browser.close();
    server.close();
  }
}

runTests().catch((err) => {
  console.error(err);
  process.exit(1);
});
