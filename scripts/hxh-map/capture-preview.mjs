import { chromium } from "playwright";
const [url, dir, n] = process.argv.slice(2);
const b = await chromium.launch({ executablePath: "/usr/bin/google-chrome-stable", args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
const p = await b.newPage({ viewport: { width: 1000, height: 520 } });
p.on("pageerror", e => console.log("pageerror:", e.message));
await p.goto(url); await p.waitForFunction(() => window.ready, null, { timeout: 30000 });
for (let i = 0; i < +n; i++) {
  await p.evaluate(([a, b]) => window.renderAt(a, b), [-Math.PI / 2 + 0.3 + (2 * Math.PI * i) / +n, (4 * Math.PI * i) / +n]);
  await p.screenshot({ path: `${dir}/f${String(i).padStart(3, "0")}.png` });
}
await b.close();
