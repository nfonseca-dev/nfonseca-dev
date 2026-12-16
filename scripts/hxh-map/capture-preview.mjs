// Record the README preview frames from the page in capture mode.
// Usage: node capture-preview.mjs <url-with-?capture> <frames-dir> <frame-count>
// Env: CHROME_PATH (default /usr/bin/google-chrome-stable)
import { chromium } from "playwright";

const [url, dir, n] = process.argv.slice(2);
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH || "/usr/bin/google-chrome-stable",
  args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
});
const page = await browser.newPage({ viewport: { width: 1000, height: 600 } });
page.on("pageerror", e => { console.error("pageerror:", e.message); process.exitCode = 1; });
await page.goto(url);
await page.waitForFunction(() => window.ready, null, { timeout: 60000 });
for (let i = 0; i < +n; i++) {
  // one planet turn per loop, clouds turn twice, so the animation loops seamlessly
  await page.evaluate(([a, b]) => window.renderAt(a, b), [-Math.PI / 2 + 0.3 + (2 * Math.PI * i) / +n, (4 * Math.PI * i) / +n]);
  await page.screenshot({ path: `${dir}/f${String(i).padStart(3, "0")}.png` });
}
await browser.close();
